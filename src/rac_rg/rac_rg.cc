// RAC-RG: RAC with recency-guided data-store eviction (Phase B, task P1).
// Copy of src/rac/rac.cc. The ONLY change is the choice of the data-store victim:
// instead of one uniform random valid line, K distinct valid lines are sampled
// uniformly (excluding the line just inserted) and one of them is evicted:
//   RAC_MODE=rank (B2a): highest LRU rank in its own tag set (0 = MRU .. 31 = LRU),
//                        rank = number of valid tags in the set used more recently.
//   RAC_MODE=ts   (B2b): oldest absolute last-use timestamp (idealised upper bound).
//   RAC_MODE=norm      : rank / (valid tags in its set - 1); 0 if it is the only tag (RG2).
// Ties: the first sampled candidate wins. RAC_K (default 2), RAC_SEED as in rac.
// With RAC_K=1 the RNG draws are exactly those of rac.cc, so results are identical (U1).
// Everything else (tag-store LRU, fill cases 1-4, writebacks, AS10) is unchanged.
// Control flag RAC_NOCAP=1 (F9 control C1, default off): the data-store cap is disabled, so no random eviction
// ever happens and the module behaves as a plain 32-way LRU cache (2048 x 32 = 4 MB).
//
// Original RAC header:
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
//
// Invalidation (AS10, ISSUE-1): ChampSim 2bba2bd4 matches LLC hits on the
// address only and ignores BLOCK::valid. To really invalidate the tag of a
// randomly evicted data line (paper: "via the reverse pointer"), its address
// and v_address are overwritten with GHOST_ADDR, and every hit asserts that the
// block is valid. The pre-fix behaviour is kept only in src/rac_ghost/ (diagnostic).

#include <algorithm>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <limits>
#include <map>
#include <random>
#include <string>
#include <vector>

#include "cache.h"

namespace
{
constexpr uint32_t DATA_WAYS = 16; // data store = NUM_SET x 16
constexpr uint64_t RAC_SEED_DEFAULT = 1;
constexpr uint64_t GHOST_ADDR = ~0ull; // never a real physical/virtual address (AS10)
enum class rg_mode { rank, ts, norm };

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
  // RAC-RG
  uint32_t k = 2;
  rg_mode mode = rg_mode::rank;
  std::string mode_name = "rank";
  uint64_t victim_rank_sum = 0;
  std::vector<uint64_t> victim_rank_hist;
};

std::map<CACHE*, rac_state> st;

uint64_t read_seed()
{
  if (const char* s = std::getenv("RAC_SEED"))
    return std::strtoull(s, nullptr, 10);
  return RAC_SEED_DEFAULT;
}

// LRU rank of tag entry v in its own set: number of valid tags used more recently (0 = MRU).
template <typename B>
uint32_t lru_rank(const std::vector<B>& block, const std::vector<uint64_t>& last_used, uint64_t v, uint32_t ways, uint32_t* n_valid)
{
  const uint64_t base = (v / ways) * ways;
  uint32_t rank = 0, n = 0;
  for (uint64_t w = base; w < base + ways; ++w) {
    if (!block[w].valid)
      continue;
    ++n;
    if (last_used[w] > last_used[v])
      ++rank;
  }
  if (n_valid)
    *n_valid = n;
  return rank;
}
} // namespace

void CACHE::initialize_replacement()
{
  auto& s = ::st[this];
  s.last_used.assign(NUM_SET * NUM_WAY, 0);
  s.capacity = static_cast<uint64_t>(NUM_SET) * DATA_WAYS;
  s.rng.seed(read_seed());
  if (const char* e = std::getenv("RAC_K"))
    s.k = static_cast<uint32_t>(std::strtoul(e, nullptr, 10));
  if (const char* e = std::getenv("RAC_MODE"))
    s.mode_name = e;
  if (s.mode_name == "rank")
    s.mode = rg_mode::rank;
  else if (s.mode_name == "ts")
    s.mode = rg_mode::ts;
  else if (s.mode_name == "norm")
    s.mode = rg_mode::norm;
  else {
    std::cerr << "RAC_MODE must be rank, ts or norm, got " << s.mode_name << std::endl;
    std::abort();
  }
  if (s.k < 1) {
    std::cerr << "RAC_K must be >= 1" << std::endl;
    std::abort();
  }
  s.victim_rank_hist.assign(NUM_WAY, 0);
  const char* nocap = std::getenv("RAC_NOCAP");
  const bool no_cap = nocap && std::string(nocap) == "1";
  if (no_cap)
    s.capacity = std::numeric_limits<uint64_t>::max(); // never reached: valid_lines <= NUM_SET * NUM_WAY
  std::cout << NAME << " RAC: tag store " << NUM_SET << "x" << NUM_WAY << ", data store " << NUM_SET << "x" << DATA_WAYS
            << " (" << s.capacity << " lines), seed " << read_seed() << std::endl;
  std::cout << NAME << " RAC_RG: K " << s.k << " mode " << s.mode_name << " nocap " << (no_cap ? 1 : 0) << std::endl;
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
    assert(block.at(idx).valid); // AS10: no hit on an invalidated block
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
    // K distinct candidates, each uniform over all valid lines except the one just inserted
    // (for K = 1 this is exactly the draw sequence of rac.cc).
    std::uniform_int_distribution<uint64_t> dist(0, block.size() - 1);
    std::vector<uint64_t> cand;
    cand.reserve(s.k);
    for (uint32_t i = 0; i < s.k; ++i) {
      uint64_t c;
      do {
        c = dist(s.rng);
      } while (!block[c].valid || c == idx || std::find(cand.begin(), cand.end(), c) != cand.end());
      cand.push_back(c);
    }
    uint64_t v = cand[0];
    uint32_t v_rank = 0;
    double best = 0.0;
    for (std::size_t i = 0; i < cand.size(); ++i) {
      const uint64_t c = cand[i];
      uint32_t n = 0;
      const uint32_t r = lru_rank(block, s.last_used, c, NUM_WAY, &n);
      double score = 0.0; // higher = better victim
      switch (s.mode) {
      case rg_mode::rank:
        score = r;
        break;
      case rg_mode::ts:
        score = -static_cast<double>(s.last_used[c]);
        break;
      case rg_mode::norm:
        score = (n > 1) ? static_cast<double>(r) / (n - 1) : 0.0; // RG2
        break;
      }
      if (i == 0 || score > best) { // strict: ties keep the first sampled
        best = score;
        v = c;
        v_rank = r;
      }
    }
    s.victim_rank_sum += v_rank;
    ++s.victim_rank_hist.at(v_rank);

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
    b.address = GHOST_ADDR; // AS10: the lookup ignores `valid`
    b.v_address = GHOST_ADDR;
    s.last_used.at(v) = 0;
    --s.valid_lines;
    ++s.random_evictions;
  }
}

void CACHE::replacement_final_stats()
{
  auto& s = ::st[this];
  std::cout << NAME << " RAC_STATS case1 " << s.case_count[1] << " case2 " << s.case_count[2] << " case3 " << s.case_count[3] << " case4 "
            << s.case_count[4] << " random_evictions " << s.random_evictions << " random_dirty " << s.random_dirty_evictions
            << " dropped_wb " << s.dropped_writebacks << " valid_lines " << s.valid_lines << std::endl;
  std::cout << NAME << " RAC_RG_STATS K " << s.k << " mode " << s.mode_name << " mean_victim_rank "
            << (s.random_evictions ? static_cast<double>(s.victim_rank_sum) / s.random_evictions : 0.0) << " hist";
  for (auto h : s.victim_rank_hist)
    std::cout << " " << h;
  std::cout << " case1 " << s.case_count[1] << " case2 " << s.case_count[2] << " case3 " << s.case_count[3] << " case4 " << s.case_count[4]
            << " random_evictions " << s.random_evictions << " random_dirty " << s.random_dirty_evictions << " dropped_wb "
            << s.dropped_writebacks << " valid_lines " << s.valid_lines << std::endl;
}
