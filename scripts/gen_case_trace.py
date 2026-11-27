"""T3: tiny directed traces that force each of the four RAC fill cases.

Address mapping facts used (ChampSim 2023-08, see docs/unit_test_rac.md):
  * LLC set index = physical address bits [6..16] (64 B lines, 2048 sets).
  * Page size 4 KiB: bits [6..11] come from the page offset, bits [12..16]
    from the physical page number.
  * vmem.cc hands out physical pages sequentially on first touch
    (next_ppage += PAGE_SIZE), with a few page-table pages interleaved.
  => Touching many NEW pages, always at the same page offset, puts the lines
     into only 32 LLC sets (ppage mod 32), i.e. ~N/32 lines per set.
  => Touching consecutive lines spreads them evenly over all 2048 sets.
Every access is a first-touch load, so it misses L1D/L2C/LLC (no prefetchers).
Each trace ends with PAD non-memory instructions. ChampSim RESTARTS a trace at
EOF, so the run must stop inside the first pass: run_case_tests.sh uses
simulation_instructions = loads + PAD/2 (read from rac_<case>.nloads). Since
instructions retire in order, every load and its LLC fill has completed by then.

Tests:
  case1: 4,096 consecutive lines (cold, ~2 per set)       -> only case 1
  case2: 1,536 new pages, offset 0 (~48 lines in 32 sets) -> case 1 + case 2
  case3: 40,960 consecutive lines (~20 per set < 32 tags) -> case 1 + case 3
  case4: case3 pattern, then 2,048 new pages at offset 0
         (data store full, 32 sets get +64 lines each)    -> case 4 appears
  reuse (T4, V-Way reuse replacement): A = 32,256 consecutive lines (512 fewer
         than the data store, so the ~100 page-walk/instruction fills do not
         overflow it before B), B = re-touch the first 1,024 lines of A (LLC hits, reuse
         counter -> 1), C = 8,192 new consecutive lines (global replacement: the
         pointer must skip the 1,024 reused lines once), D = re-touch the same
         1,024 lines again. V-Way expectation: B and D hit all 1,024 -> ~2,048 LLC
         hits in total; Random loses ~20% of them in C (~7,700 random evictions
         out of 32,768 lines) -> ~1,850. (L2 = 8,192 lines, so B and D miss in L1/L2.)
  sat (T4, V-Way 2-bit counter saturation): 256 new pages, one line each at
         offset 0, touched in order 6 times. All 256 lines share one L1D set
         (12 ways) and ~16 L2 sets (~16 lines per 8-way set, cyclic -> mostly miss),
         but fit easily in the LLC (32 sets x 8 lines). So rounds 2..6 are mostly LLC
         hits (at most 256 x 5 = 1,280; page-table pages shift the L2 mapping, so a
         few are served by L1/L2). Each counter would reach up to 5 without saturation.
         V-Way checks: all 256 lines end at counter 3 (ctr3 == 256), sat_hits > 0,
         no counter > 3, and (LLC hits - sat_hits) == sum of counter values
         (no decrement or reset happens in this test).

Usage: python3 scripts/gen_case_trace.py <outdir>
"""
import lzma
import os
import struct
import sys

REC = struct.Struct("<QBB2B4B2Q4Q")  # input_instr, 64 bytes
LINE, PAGE = 64, 4096
PAD = 20000


def load(i, addr):
    return REC.pack(0x400000 + (i % 64) * 4, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, addr, 0, 0, 0)


def nop(i):
    return REC.pack(0x400000 + (i % 64) * 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)


def seq_lines(base, n):
    return [base + k * LINE for k in range(n)]


def new_pages_offset0(base, n):
    return [base + k * PAGE for k in range(n)]


TESTS = {
    "case1": lambda: seq_lines(0x10000000, 4096),
    "case2": lambda: new_pages_offset0(0x20000000, 1536),
    "case3": lambda: seq_lines(0x30000000, 40960),
    "case4": lambda: seq_lines(0x30000000, 40960) + new_pages_offset0(0x50000000, 2048),
    "reuse": None,  # built below (re-touches lines, so not all distinct)
    "sat": None,    # built below
}


def reuse_test():
    a = seq_lines(0x60000000, 32768 - 512)
    c = seq_lines(0x70000000, 8192)
    return a + a[:1024] + c + a[:1024]


def sat_test():
    return new_pages_offset0(0x80000000, 256) * 6


SPECIAL = {"reuse": reuse_test, "sat": sat_test}


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name, gen in TESTS.items():
        addrs = SPECIAL[name]() if gen is None else gen()
        if gen is not None:
            assert len(set(addrs)) == len(addrs)  # every line distinct
        path = os.path.join(out, f"rac_{name}.champsimtrace.xz")
        with lzma.open(path, "wb", preset=1) as f:
            for i, a in enumerate(addrs):
                f.write(load(i, a))
            for j in range(PAD):
                f.write(nop(len(addrs) + j))
        with open(os.path.join(out, f"rac_{name}.nloads"), "w") as f:
            f.write(f"{len(addrs)}\n")
        print(f"{path} loads={len(addrs)} instrs={len(addrs) + PAD}")


if __name__ == "__main__":
    main()
