// RAC-AD: adaptive choice between RAC (K=1, uniform random data-store victim) and RAC-RG rank K=4 by set
// dueling (DIP-style, Qureshi et al. ISCA 2007). Phase B, task P4c. Copy of src/rac_rg/rac_rg.cc; the ONLY change
// is how K is chosen for each data-store (global) eviction. See docs/assumptions.md AD1-AD7.
//   * Leader sets (AD1): 2048 sets = 32 constituencies of 64 sets; c = set >> 6, o = set & 63.
//       o == c       -> K=1 leader (always pure RAC)            (32 sets)
//       o == 63 - c  -> K=4 leader (always RAC-RG rank K=4)    (32 sets)
//       otherwise    -> follower.
//   * The set that decides K is the tag set whose fill triggers the eviction (AD2).
//   * PSEL: 10-bit saturating counter, initial 512 (AD3). A demand miss (LOAD, RFO, TRANSLATION; not WRITE or
//     PREFETCH) in a K=1 leader: PSEL++; in a K=4 leader: PSEL--. Misses are counted at their fill (AD4).
//   * Followers use K=4 if PSEL > 511, else K=1 (AD5).
//   * Victim choice for a given K is exactly that of rac_rg (mode rank, RNG draw sequence identical), so
//     RAC_AD_FORCE=1 reproduces RAC and RAC_AD_FORCE=4 reproduces RAC-RG rank K=4 exactly (AD6).
//   * Env: RAC_SEED (as rac); RAC_AD_FORCE=1|4 (testing: all sets use that K). RAC_NOCAP is not supported.
//   * RAC_AD_MODE=set (default; set dueling, above) | epoch (temporal dueling, AD8-AD13): all sets use one K at a
//     time. Demand accesses (LOAD, RFO, TRANSLATION) at the LLC are counted (hits when they hit, misses at their
//     fill). Epoch = sample K=1 for W, sample K=4 for W, exploit the better K for 8W; W = 262,144. In each sample
//     window the first W/4 accesses are ignored and demand misses are counted in the remaining 3W/4. Fewer counted
//     misses wins; a tie chooses K=1. RAC_AD_FORCE overrides the mode. RAC_AD_W=<W> overrides W (AD14, P5b).
//   * RAC_AD_MODE=epoch2 (P5b, AD15-AD18): as epoch, but K=4 is chosen only if its counted misses are >= 2% lower
//     than K=1's (m4 * 100 <= m1 * 98 and m4 < m1), else K=1; the exploit phase lasts 8W, doubles each time the
//     decision repeats (max 64W) and is reset to 8W when the decision changes.
//   * RAC_AD_MODE=epoch2noh (POST-HOC, AD19): epoch2 without the 2% threshold: K=4 iff m4 < m1 (tie -> K=1);
//     exploit doubling as epoch2.
//
// RAC-RG header (unchanged code below except the K choice):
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
constexpr uint64_t EP_W_DEFAULT = 262144;  // AD8: window, demand accesses (P5b: RAC_AD_W overrides, AD14)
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
  // RAC-RG (mode fixed to rank; K chosen per eviction)
  rg_mode mode = rg_mode::rank;
  std::string mode_name = "rank";
  uint64_t victim_rank_sum = 0;
  std::vector<uint64_t> victim_rank_hist;
  // RAC-AD
  uint32_t force = 0;                // 0 = adaptive, 1 or 4 = all sets use that K
  uint32_t psel = 512;               // 10-bit saturating
  uint64_t leader_miss_k1 = 0, leader_miss_k4 = 0;
  uint64_t evict_k1_leader = 0, evict_k4_leader = 0, evict_follower = 0, evict_follower_k4 = 0;
  uint64_t evict_k[5] = {0, 0, 0, 0, 0}; // evictions by K used (index 1 and 4)
  // RAC-AD epoch mode (temporal dueling)
  bool epoch_mode = false;
  uint64_t pos = 0;                  // demand accesses since the start of the current epoch
  uint64_t win_miss[2] = {0, 0};     // counted demand misses in the K=1 and K=4 sample windows
  uint32_t exploit_k = 1;            // K chosen for the current exploit phase
  uint64_t epochs = 0, chose_k1 = 0, chose_k4 = 0;
  uint64_t ep_w = EP_W_DEFAULT;      // W (AD8, AD14)
  // epoch2 (AD15-AD18)
  bool epoch2 = false;
  bool noh = false;                  // AD19 (POST-HOC): no 2% threshold
  uint64_t exploit_len = 0;          // current exploit length (demand accesses)
  uint64_t doublings = 0, resets = 0, max_exploit = 0;
};

// AD9: the first W/4 of each sample window is ignored; AD10: exploit length 8W; epoch = 10W.

constexpr uint32_t PSEL_MAX = 1023, PSEL_INIT = 512, PSEL_THRESHOLD = 511;
enum class role { k1_leader, k4_leader, follower };

role set_role(uint32_t set)
{
  const uint32_t c = set >> 6, o = set & 63; // AD1
  if (o == c)
    return role::k1_leader;
  if (o == 63 - c)
    return role::k4_leader;
  return role::follower;
}

bool is_demand(uint32_t type)
{
  const auto t = access_type{type};
  return t == access_type::LOAD || t == access_type::RFO || t == access_type::TRANSLATION;
}

// Epoch mode: K in force at position pos of the epoch.
uint32_t epoch_k(const rac_state& s)
{
  if (s.pos < s.ep_w)
    return 1;
  if (s.pos < 2 * s.ep_w)
    return 4;
  return s.exploit_k;
}

// Epoch mode: one demand access (AD11: a miss is counted at its fill, before the eviction it triggers).
void epoch_access(rac_state& s, bool miss)
{
  if (miss && s.pos < 2 * s.ep_w && (s.pos % s.ep_w) >= s.ep_w / 4)
    ++s.win_miss[s.pos < s.ep_w ? 0 : 1];
  ++s.pos;
  if (s.pos == 2 * s.ep_w) { // end of sampling: decide (AD12: tie -> K=1)
    const uint32_t prev = s.exploit_k;
    if (s.epoch2) {
      // AD15: K=4 only if its counted misses are at least 2% lower
      if (s.noh) // AD19 (POST-HOC): fewer counted misses wins, tie -> K=1
        s.exploit_k = (s.win_miss[1] < s.win_miss[0]) ? 4 : 1;
      else
        s.exploit_k = (s.win_miss[1] * 100 <= s.win_miss[0] * 98 && s.win_miss[1] < s.win_miss[0]) ? 4 : 1;
      // AD16: exploit 8W; doubled when the decision repeats (max 64W); reset to 8W on change
      if (s.epochs > 0 && s.exploit_k == prev) {
        if (s.exploit_len < 64 * s.ep_w) {
          s.exploit_len = std::min(2 * s.exploit_len, 64 * s.ep_w);
          ++s.doublings;
        }
      } else {
        if (s.epochs > 0)
          ++s.resets;
        s.exploit_len = 8 * s.ep_w;
      }
      s.max_exploit = std::max(s.max_exploit, s.exploit_len);
    } else {
      s.exploit_k = (s.win_miss[1] < s.win_miss[0]) ? 4 : 1;
    }
    ++s.epochs;
    if (s.exploit_k == 1)
      ++s.chose_k1;
    else
      ++s.chose_k4;
  } else if (s.pos == 2 * s.ep_w + (s.epoch2 ? s.exploit_len : 8 * s.ep_w)) { // next epoch
    s.pos = 0;
    s.win_miss[0] = s.win_miss[1] = 0;
  }
}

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
  if (const char* e = std::getenv("RAC_AD_FORCE")) {
    s.force = static_cast<uint32_t>(std::strtoul(e, nullptr, 10));
    if (s.force != 1 && s.force != 4) {
      std::cerr << "RAC_AD_FORCE must be 1 or 4, got " << e << std::endl;
      std::abort();
    }
  }
  if (const char* e = std::getenv("RAC_AD_MODE")) {
    const std::string m = e;
    if (m == "epoch")
      s.epoch_mode = true;
    else if (m == "epoch2")
      s.epoch_mode = s.epoch2 = true;
    else if (m == "epoch2noh")
      s.epoch_mode = s.epoch2 = s.noh = true;
    else if (m != "set") {
      std::cerr << "RAC_AD_MODE must be set, epoch, epoch2 or epoch2noh, got " << m << std::endl;
      std::abort();
    }
  }
  if (const char* e = std::getenv("RAC_AD_W")) { // AD14 (P5b, post-hoc): W override, multiple of 4
    s.ep_w = std::strtoull(e, nullptr, 10);
    if (s.ep_w < 4 || s.ep_w % 4) {
      std::cerr << "RAC_AD_W must be a positive multiple of 4, got " << e << std::endl;
      std::abort();
    }
  }
  if (std::getenv("RAC_NOCAP")) {
    std::cerr << "RAC_NOCAP is not supported by rac_ad" << std::endl;
    std::abort();
  }
  assert(NUM_SET == 2048); // AD1 leader rule assumes 32 constituencies of 64 sets
  s.psel = PSEL_INIT;
  s.victim_rank_hist.assign(NUM_WAY, 0);
  std::cout << NAME << " RAC: tag store " << NUM_SET << "x" << NUM_WAY << ", data store " << NUM_SET << "x" << DATA_WAYS
            << " (" << s.capacity << " lines), seed " << read_seed() << std::endl;
  std::cout << NAME << " RAC_AD: leaders 32 K1 + 32 K4, psel 10 bit init " << PSEL_INIT << ", mode rank, force " << s.force
            << ", ad_mode " << (s.noh ? "epoch2noh" : s.epoch2 ? "epoch2" : s.epoch_mode ? "epoch" : "set") << (s.epoch_mode ? ", W " + std::to_string(s.ep_w) : std::string()) << std::endl;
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
    if (s.epoch_mode && is_demand(type))
      epoch_access(s, false);
    return;
  }

  // ---- a fill: the new block is already written into (set, way) ----
  s.last_used.at(idx) = current_cycle;

  const role r_set = set_role(set);
  const auto t = access_type{type};
  if (t == access_type::LOAD || t == access_type::RFO || t == access_type::TRANSLATION) { // AD4: demand miss
    if (r_set == role::k1_leader) {
      ++s.leader_miss_k1;
      if (s.psel < PSEL_MAX)
        ++s.psel;
    } else if (r_set == role::k4_leader) {
      ++s.leader_miss_k4;
      if (s.psel > 0)
        --s.psel;
    }
  }

  if (s.epoch_mode && is_demand(type))
    epoch_access(s, true);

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
    // RAC-AD: K for this eviction (AD2, AD5); PSEL already includes the current fill's miss (AD7)
    uint32_t k = 1;
    if (s.force) {
      k = s.force;
    } else if (s.epoch_mode) {
      k = epoch_k(s); // AD13: all sets use the K of the current phase
    } else if (r_set == role::k1_leader) {
      k = 1;
      ++s.evict_k1_leader;
    } else if (r_set == role::k4_leader) {
      k = 4;
      ++s.evict_k4_leader;
    } else {
      k = (s.psel > PSEL_THRESHOLD) ? 4 : 1;
      ++s.evict_follower;
      if (k == 4)
        ++s.evict_follower_k4;
    }
    ++s.evict_k[k];
    // K distinct candidates, each uniform over all valid lines except the one just inserted
    // (for K = 1 this is exactly the draw sequence of rac.cc).
    std::uniform_int_distribution<uint64_t> dist(0, block.size() - 1);
    std::vector<uint64_t> cand;
    cand.reserve(k);
    for (uint32_t i = 0; i < k; ++i) {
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
  const double ev = static_cast<double>(s.evict_k[1] + s.evict_k[4]);
  std::cout << NAME << " RAC_AD_STATS force " << s.force << " ad_mode " << (s.noh ? "epoch2noh" : s.epoch2 ? "epoch2" : s.epoch_mode ? "epoch" : "set") << " epochs " << s.epochs
            << " chose_k1 " << s.chose_k1 << " chose_k4 " << s.chose_k4 << " evict_k1_fraction " << (ev ? s.evict_k[1] / ev : 0.0)
            << " evict_k4_fraction " << (ev ? s.evict_k[4] / ev : 0.0) << " psel_final " << s.psel << " leader_miss_k1 " << s.leader_miss_k1
            << " leader_miss_k4 " << s.leader_miss_k4 << " evict_k1_leader " << s.evict_k1_leader << " evict_k4_leader " << s.evict_k4_leader
            << " evict_follower " << s.evict_follower << " evict_follower_k4 " << s.evict_follower_k4 << " follower_k4_fraction "
            << (s.evict_follower ? static_cast<double>(s.evict_follower_k4) / s.evict_follower : 0.0) << " evict_k1 " << s.evict_k[1]
            << " evict_k4 " << s.evict_k[4] << " mode " << s.mode_name << " mean_victim_rank "
            << (s.random_evictions ? static_cast<double>(s.victim_rank_sum) / s.random_evictions : 0.0) << " hist";
  for (auto h : s.victim_rank_hist)
    std::cout << " " << h;
  std::cout << " case1 " << s.case_count[1] << " case2 " << s.case_count[2] << " case3 " << s.case_count[3] << " case4 " << s.case_count[4]
            << " random_evictions " << s.random_evictions << " random_dirty " << s.random_dirty_evictions << " dropped_wb "
            << s.dropped_writebacks << " valid_lines " << s.valid_lines << std::endl;
  if (s.epoch2)
    std::cout << NAME << " RAC_AD_EPOCH2_STATS W " << s.ep_w << " doublings " << s.doublings << " resets " << s.resets << " max_exploit "
              << s.max_exploit << " last_exploit " << s.exploit_len << std::endl;
}
