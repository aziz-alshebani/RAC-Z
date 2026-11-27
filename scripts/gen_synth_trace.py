"""Generate small synthetic ChampSim traces for smoke-testing (not for results).

Trace record = struct input_instr (64 bytes):
  u64 ip; u8 is_branch; u8 branch_taken; u8 dst_reg[2]; u8 src_reg[4];
  u64 dst_mem[2]; u64 src_mem[4]
"""
import lzma
import random
import struct
import sys

REC = struct.Struct("<QBB2B4B2Q4Q")
LINE = 64
SETS = 2048
SET_STRIDE = SETS * LINE  # addresses this far apart map to the same LLC set


def rec(ip, load_addr):
    return REC.pack(ip, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, load_addr, 0, 0, 0)


def hotset(n_instr, hot_lines=24, hot_sets=64, bg_bytes=8 << 20, seed=1):
    """Non-uniform set pressure: `hot_sets` sets each get `hot_lines` (> 16) lines
    reused in a loop, mixed with a large streaming background that fills the
    rest of the cache. This is the pattern RAC is designed for."""
    rnd = random.Random(seed)
    base_hot = 0x10000000
    base_bg = 0x40000000
    hot = [base_hot + s * LINE + k * SET_STRIDE for s in range(hot_sets) for k in range(hot_lines)]
    bg_i = 0
    for i in range(n_instr):
        if rnd.random() < 0.5:
            addr = hot[i % len(hot)]
        else:
            addr = base_bg + (bg_i * LINE) % bg_bytes
            bg_i += 1
        yield rec(0x400000 + (i % 64) * 4, addr)


def loop(n_instr, ws_lines=39322):
    """Read-only cyclic loop: every instruction loads the next line of a contiguous region of `ws_lines` lines
    (default 39,322 = 1.2 x the 2 MB LLC = 1.2 x 32,768 lines; ~19.2 lines per LLC set, spread uniformly).
    Used to check the V-Way global-FIFO behaviour (manager, 2026-11-18)."""
    base = 0x10000000
    for i in range(n_instr):
        yield rec(0x400000 + (i % 64) * 4, base + (i % ws_lines) * LINE)


def main():
    # usage: gen_synth_trace.py <out> [n_instr] [hotset|loop]
    out = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 2_000_000
    kind = sys.argv[3] if len(sys.argv) > 3 else "hotset"
    gen = {"hotset": hotset, "loop": loop}[kind]
    with lzma.open(out, "wb", preset=1) as f:
        for r in gen(n):
            f.write(r)


if __name__ == "__main__":
    main()
