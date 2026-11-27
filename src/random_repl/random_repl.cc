// Random replacement baseline (T4): uniform random victim within the set.
// LLC 2048 sets x 16 ways (same capacity as RAC's data store). Seed via env RAC_SEED.
// ChampSim fills an invalid way first (cache.cc handle_fill); find_victim is
// only called when the set is full.

#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <map>
#include <random>

#include "cache.h"

namespace
{
constexpr uint64_t SEED_DEFAULT = 1;

struct rnd_state {
  std::mt19937_64 rng;
  uint64_t seed = SEED_DEFAULT;
  uint64_t fills = 0;          // every fill (= every LLC miss that allocates)
  uint64_t victim_calls = 0;   // fills into a full set (random victim chosen)
};

std::map<CACHE*, rnd_state> st;

uint64_t read_seed()
{
  if (const char* s = std::getenv("RAC_SEED"))
    return std::strtoull(s, nullptr, 10);
  return SEED_DEFAULT;
}
} // namespace

void CACHE::initialize_replacement()
{
  auto& s = ::st[this];
  s.seed = read_seed();
  s.rng.seed(s.seed);
  std::cout << NAME << " RANDOM: " << NUM_SET << "x" << NUM_WAY << ", seed " << s.seed << std::endl;
}

uint32_t CACHE::find_victim(uint32_t triggering_cpu, uint64_t instr_id, uint32_t set, const BLOCK* current_set, uint64_t ip, uint64_t full_addr, uint32_t type)
{
  auto& s = ::st[this];
  ++s.victim_calls;
  std::uniform_int_distribution<uint32_t> dist(0, NUM_WAY - 1);
  return dist(s.rng);
}

void CACHE::update_replacement_state(uint32_t triggering_cpu, uint32_t set, uint32_t way, uint64_t full_addr, uint64_t ip, uint64_t victim_addr, uint32_t type,
                                     uint8_t hit)
{
  if (hit)
    assert(block.at(set * NUM_WAY + way).valid); // AS10 check: no hit on an invalid block
  else
    ++::st[this].fills;
}

void CACHE::replacement_final_stats()
{
  auto& s = ::st[this];
  uint64_t valid = 0;
  for (auto& b : block)
    valid += b.valid;
  std::cout << NAME << " RANDOM_STATS fills " << s.fills << " victim_calls " << s.victim_calls << " valid_lines " << valid << " seed " << s.seed
            << std::endl;
}
