// RAC_GHOST — DIAGNOSTIC ONLY. THIS IS NOT OUR RAC. (ISSUE-1, docs/issue_ghost_hits.md)
// Frozen copy of the pre-fix src/rac/rac.cc (commit 37e8e38) plus two counters.
// It keeps the OLD behaviour: a randomly evicted block gets valid=false but keeps
// its address, so ChampSim 2bba2bd4 (lookup ignores `valid`) still hits it
// ("ghost hit"). Used only to test hypothesis H1 in T6.
// Counters: ghost_hits = hits on an invalid block; all_hits = all hits (incl. warmup).
// RAC: Random Adaptive Cache (Ahire et al., HiPC 2024 / arXiv:2502.02349)
// Literal Phase-A implementation for ChampSim (release 2023-08).
//
// Modelling approach (see docs/assumptions.md, AS1-AS9):
//   * The LLC is configured with NUM_WAY = 32 ways  -> this is the TAG store
//     (2048 sets x 32 ways). Each valid block = one valid tag + its data line.
//   * The DATA store (2048 x 16 = 32768 lines) is modelled as a GLOBAL cap on
//     the number of valid blocks. Where a data line physically sits does not
//     affect hits/misses, only WHICH lines are resident does.
//   * Tag-store replacement: LRU within the 32-way set.
//   * Data-store replacement: uniform random over all valid lines (global).
//
// The four fill cases of the paper (Section II-B):
//   1. tag set has space, data has space  -> insert
//   2. tag set full, data has space       -> LRU-evict tag (frees its data) -> insert
//   3. tag set has space, data full       -> random data eviction (+ its tag) -> insert
//   4. tag set full, data full            -> LRU-evict tag AND random data eviction -> insert
//      (literal reading: two lines leave the cache for one miss; see AS5)

#include <algorithm>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <map>
#include <random>
#include <vector>

#include "cache.h"

namespace
{
constexpr uint32_t DATA_WAYS = 16; // data store = NUM_SET x 16
constexpr uint64_t RAC_SEED_DEFAULT = 1;

struct rac_state {
  std::vector<uint64_t> last_used;   // per tag entry, LRU timestamp
  uint64_t valid_lines = 0;          // number of valid data lines
  uint64_t capacity = 0;             // NUM_SET * DATA_WAYS
  std::mt19937_64 rng;
  bool pending_tag_victim = false;   // find_victim() was called for this fill
  bool pending_data_full = false;    // data store was full at find_victim()
  // statistics
  uint64_t case_count[5] = {0, 0, 0, 0, 0};
  uint64_t random_evictions = 0;
  uint64_t random_dirty_evictions = 0;
  uint64_t dropped_writebacks = 0;
  uint64_t ghost_hits = 0;           // DIAG: hits on invalid blocks
  uint64_t hits = 0;                 // DIAG: all hits
};

std::map<CACHE*, rac_state> st;

uint64_t read_seed()
{
  if (const char* s = std::getenv("RAC_SEED"))
    return std::strtoull(s, nullptr, 10);
  return RAC_SEED_DEFAULT;
}
} // namespace

void CACHE::initialize_replacement()
{
  auto& s = ::st[this];
  s.last_used.assign(NUM_SET * NUM_WAY, 0);
  s.capacity = static_cast<uint64_t>(NUM_SET) * DATA_WAYS;
  s.rng.seed(read_seed());
  std::cout << NAME << " RAC_GHOST (diagnostic, NOT our RAC): tag store " << NUM_SET << "x" << NUM_WAY << ", data store " << NUM_SET << "x" << DATA_WAYS
            << " (" << s.capacity << " lines), seed " << read_seed() << std::endl;
  assert(NUM_WAY >= DATA_WAYS);
}

// Called only when the tag set has no invalid entry (cases 2 and 4).
uint32_t CACHE::find_victim(uint32_t triggering_cpu, uint64_t instr_id, uint32_t set, const BLOCK* current_set, uint64_t ip, uint64_t full_addr, uint32_t type)
{
  auto& s = ::st[this];
  auto begin = std::next(std::begin(s.last_used), set * NUM_WAY);
  auto end = std::next(begin, NUM_WAY);
  auto victim = std::min_element(begin, end);
  s.pending_tag_victim = true;
  s.pending_data_full = (s.valid_lines >= s.capacity);
  return static_cast<uint32_t>(std::distance(begin, victim));
}

void CACHE::update_replacement_state(uint32_t triggering_cpu, uint32_t set, uint32_t way, uint64_t full_addr, uint64_t ip, uint64_t victim_addr, uint32_t type,
                                     uint8_t hit)
{
  auto& s = ::st[this];
  const auto idx = set * NUM_WAY + way;

  if (hit) {
    ++s.hits;                                   // DIAG
    if (!block.at(idx).valid) ++s.ghost_hits;   // DIAG
    if (access_type{type} != access_type::WRITE) // same rule as ChampSim LRU
      s.last_used.at(idx) = current_cycle;
    return;
  }

  // ---- a fill: the new block is already written into (set, way) ----
  s.last_used.at(idx) = current_cycle;

  bool need_random_eviction = false;
  if (s.pending_tag_victim) {
    // A valid tag was LRU-evicted; its data line is reused -> count unchanged.
    if (s.pending_data_full) {
      ++s.case_count[4];
      need_random_eviction = true; // literal case 4 (AS5)
    } else {
      ++s.case_count[2];
    }
  } else {
    // Filled an invalid tag entry -> one more valid data line.
    ++s.valid_lines;
    if (s.valid_lines > s.capacity) {
      ++s.case_count[3];
      need_random_eviction = true;
    } else {
      ++s.case_count[1];
    }
  }
  s.pending_tag_victim = false;
  s.pending_data_full = false;

  if (need_random_eviction) {
    // Uniform random over all valid lines except the one just inserted.
    std::uniform_int_distribution<uint64_t> dist(0, block.size() - 1);
    uint64_t v;
    do {
      v = dist(s.rng);
    } while (!block[v].valid || v == idx);

    auto& b = block[v];
    if (b.dirty) {
      ++s.random_dirty_evictions;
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
        ++s.dropped_writebacks; // AS8
    }
    b.valid = false;
    b.dirty = false;
    s.last_used.at(v) = 0;
    --s.valid_lines;
    ++s.random_evictions;
  }
}

void CACHE::replacement_final_stats()
{
  auto& s = ::st[this];
  std::cout << NAME << " RAC_GHOST_STATS case1 " << s.case_count[1] << " case2 " << s.case_count[2] << " case3 " << s.case_count[3] << " case4 "
            << s.case_count[4] << " random_evictions " << s.random_evictions << " random_dirty " << s.random_dirty_evictions
            << " dropped_wb " << s.dropped_writebacks << " valid_lines " << s.valid_lines << " ghost_hits " << s.ghost_hits << " all_hits " << s.hits << std::endl;
}
