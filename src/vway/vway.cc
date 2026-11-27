// V-Way cache baseline (Qureshi, Thompson, Patt, ISCA 2005), T4.
// Same modelling style as src/rac/rac.cc:
//   * The LLC is configured with NUM_WAY = 32 -> TAG store 2048 x 32 (TDR = 2).
//     Each tag entry has a forward pointer (fwd) to a data line.
//   * The DATA store is explicit here: 32768 lines, each with a valid bit, a
//     reverse pointer (rev) to its tag entry and a 2-bit saturating reuse counter.
//     (Unlike RAC, the physical position of a data line matters, because the
//     global reuse replacement pointer walks the data store in order.)
//
// Fill of a new block into tag entry (set, way):
//   (a) tag set full: ChampSim calls find_victim -> LRU tag in the set. Its data
//       line is reused for the new block ("local" replacement, as in V-Way).
//   (b) tag set has an invalid tag and a free data line exists -> take it ("free").
//       Free lines only exist before the data store first fills (VW4).
//   (c) tag set has an invalid tag, no free data line -> global reuse
//       replacement ("global"): PTR walks the data store; counter > 0 ->
//       decrement and move on; counter == 0 -> victim. The victim's tag is
//       invalidated via the reverse pointer, the data line is given to the new tag.
// Hit: reuse counter of the hit line += 1 (saturating at 3), LRU stamp updated.
// See docs/assumptions.md VW1-VW8.
//
// IMPORTANT (ChampSim 2023-08): the tag lookup in cache.cc (try_hit) matches on
// the ADDRESS ONLY and ignores BLOCK::valid. An invalidated block that keeps its
// address would still hit ("ghost hit"). So when V-Way invalidates a tag it also
// sets the address to an impossible value (GHOST_ADDR).

#include <algorithm>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <map>
#include <vector>

#include "cache.h"

namespace
{
constexpr uint32_t DATA_WAYS = 16; // data store = NUM_SET x 16
constexpr uint8_t CTR_MAX = 3;     // 2-bit saturating reuse counter
constexpr int64_t NONE = -1;
constexpr uint64_t GHOST_ADDR = ~0ull; // never a real physical/virtual address

struct vway_state {
  std::vector<uint64_t> last_used; // per tag entry, LRU timestamp
  std::vector<int64_t> fwd;        // per tag entry: data line index or NONE
  std::vector<int64_t> rev;        // per data line: tag entry index or NONE
  std::vector<uint8_t> ctr;        // per data line: reuse counter
  uint64_t capacity = 0;
  uint64_t next_free = 0;          // free lines are handed out in order (VW4)
  uint64_t ptr = 0;                // global reuse-replacement pointer
  uint64_t valid_lines = 0;
  // statistics
  uint64_t fill_free = 0, fill_local = 0, fill_global = 0;
  uint64_t scan_steps = 0, max_scan = 0;
  uint64_t global_dirty = 0, dropped_wb = 0;
  uint64_t sat_hits = 0;           // hits on a line whose counter was already CTR_MAX
};

std::map<CACHE*, vway_state> st;
} // namespace

void CACHE::initialize_replacement()
{
  auto& s = ::st[this];
  s.capacity = static_cast<uint64_t>(NUM_SET) * DATA_WAYS;
  s.last_used.assign(NUM_SET * NUM_WAY, 0);
  s.fwd.assign(NUM_SET * NUM_WAY, NONE);
  s.rev.assign(s.capacity, NONE);
  s.ctr.assign(s.capacity, 0);
  std::cout << NAME << " VWAY: tag store " << NUM_SET << "x" << NUM_WAY << ", data store " << s.capacity << " lines, reuse counter 2 bits"
            << std::endl;
  assert(NUM_WAY >= DATA_WAYS);
}

// Called only when the tag set has no invalid entry -> case (a).
uint32_t CACHE::find_victim(uint32_t triggering_cpu, uint64_t instr_id, uint32_t set, const BLOCK* current_set, uint64_t ip, uint64_t full_addr, uint32_t type)
{
  auto& s = ::st[this];
  auto begin = std::next(std::begin(s.last_used), set * NUM_WAY);
  auto victim = std::min_element(begin, std::next(begin, NUM_WAY));
  return static_cast<uint32_t>(std::distance(begin, victim));
}

void CACHE::update_replacement_state(uint32_t triggering_cpu, uint32_t set, uint32_t way, uint64_t full_addr, uint64_t ip, uint64_t victim_addr, uint32_t type,
                                     uint8_t hit)
{
  auto& s = ::st[this];
  const auto idx = set * NUM_WAY + way;

  if (hit) {
    assert(block.at(idx).valid && s.fwd.at(idx) != NONE); // AS10 check: no hit on an invalid block (all hit types)
    if (access_type{type} != access_type::WRITE) { // same rule as ChampSim LRU (VW2)
      s.last_used.at(idx) = current_cycle;
      auto d = s.fwd.at(idx);
      if (s.ctr.at(d) < CTR_MAX)
        ++s.ctr.at(d);
      else
        ++s.sat_hits;
    }
    return;
  }

  // ---- a fill: the new block is already written into (set, way) ----
  s.last_used.at(idx) = current_cycle;
  int64_t d = s.fwd.at(idx);

  if (d != NONE) {
    // (a) the tag entry held a valid block (LRU tag victim): reuse its data line.
    ++s.fill_local;
  } else if (s.next_free < s.capacity) {
    // (b) free data line
    d = static_cast<int64_t>(s.next_free++);
    ++s.valid_lines;
    ++s.fill_free;
  } else {
    // (c) global reuse replacement
    uint64_t steps = 0;
    while (s.ctr.at(s.ptr) > 0) {
      --s.ctr.at(s.ptr);
      s.ptr = (s.ptr + 1) % s.capacity;
      ++steps;
    }
    d = static_cast<int64_t>(s.ptr);
    s.ptr = (s.ptr + 1) % s.capacity; // VW3: move past the victim
    s.scan_steps += steps;
    s.max_scan = std::max(s.max_scan, steps);

    auto t = s.rev.at(d);
    assert(t != NONE && t != static_cast<int64_t>(idx));
    auto& b = block.at(t);
    assert(b.valid);
    if (b.dirty) { // VW7 (= AS8)
      ++s.global_dirty;
      request_type wb;
      wb.cpu = triggering_cpu;
      wb.address = b.address;
      wb.v_address = b.v_address;
      wb.data = b.data;
      wb.ip = 0;
      wb.type = access_type::WRITE;
      wb.pf_metadata = b.pf_metadata;
      wb.response_requested = false;
      if (!lower_level->add_wq(wb))
        ++s.dropped_wb;
    }
    b.valid = false;
    b.dirty = false;
    b.address = GHOST_ADDR; // see header: lookup ignores valid
    b.v_address = GHOST_ADDR;
    s.fwd.at(t) = NONE;
    s.last_used.at(t) = 0;
    ++s.fill_global;
  }

  s.fwd.at(idx) = d;
  s.rev.at(d) = static_cast<int64_t>(idx);
  s.ctr.at(d) = 0; // VW1
}

void CACHE::replacement_final_stats()
{
  auto& s = ::st[this];
  // Consistency: every valid tag has a data line pointing back to it, and vice versa.
  uint64_t valid_tags = 0, bad = 0;
  for (std::size_t t = 0; t < block.size(); ++t) {
    if (block[t].valid) {
      ++valid_tags;
      auto d = s.fwd[t];
      if (d == NONE || s.rev[d] != static_cast<int64_t>(t))
        ++bad;
    } else if (s.fwd[t] != NONE) {
      ++bad;
    }
  }
  const auto fills = s.fill_free + s.fill_local + s.fill_global;
  uint64_t hist[CTR_MAX + 1] = {}; // counter values of valid data lines at the end
  bool ctr_overflow = false;
  for (uint64_t d = 0; d < s.capacity; ++d)
    if (s.rev[d] != NONE) {
      if (s.ctr[d] > CTR_MAX)
        ctr_overflow = true;
      else
        ++hist[s.ctr[d]];
    }
  std::cout << NAME << " VWAY_STATS fills " << fills << " fill_free " << s.fill_free << " fill_local " << s.fill_local << " fill_global " << s.fill_global
            << " avg_scan " << (s.fill_global ? static_cast<double>(s.scan_steps) / s.fill_global : 0.0) << " max_scan " << s.max_scan
            << " global_dirty " << s.global_dirty << " dropped_wb " << s.dropped_wb << " valid_lines " << s.valid_lines << " valid_tags " << valid_tags
            << " ptr_errors " << bad << " ctr0 " << hist[0] << " ctr1 " << hist[1] << " ctr2 " << hist[2] << " ctr3 " << hist[3]
            << " sat_hits " << s.sat_hits << " ctr_overflow " << ctr_overflow << std::endl;
}
