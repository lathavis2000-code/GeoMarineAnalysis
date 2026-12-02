"""Thin v6 wrapper around the FROZEN v5 generator (docs/20b section 2). ALL DATA IS FAKE (SYNTHETIC).

`synth_v5.generate_world(seed, null, n_teachers)` is used unchanged (byte-for-byte; sha256 recorded in the tests).
v6 only chooses the seeds and the number of teachers per world:
  dev         structured 7001-7003 with 60 teachers, null 7099 with 150 teachers
  registered  structured 7101-7105 with 100 teachers, null 7199 with 450 teachers (generate with --final only)
"""
from __future__ import annotations

import os

from .schema import DISCLAIMER
from .synth_v5 import generate_world, write_world, world_name   # noqa: F401  (re-exported)

DEV_SEEDS = [7001, 7002, 7003]
DEV_NULL = 7099
REG_SEEDS = [7101, 7102, 7103, 7104, 7105]
REG_NULL = 7199
REGISTERED = set(REG_SEEDS + [REG_NULL])
N_DEV, N_DEV_NULL = 60, 150
N_REG, N_REG_NULL = 100, 450


def check_registered(seeds, final):
    """Refuse the registered seeds unless --final (same behaviour as v5's check)."""
    bad = sorted(set(int(s) for s in seeds) & REGISTERED)
    if bad and not final:
        raise SystemExit(f"refusing registered seeds {bad}: pre-registered confirmatory worlds of v6; pass --final "
                         f"(docs/20b_V6_PREREGISTRATION.md; allowed only after Amendment M)")
    return bad


def generate_all_v6(root, seeds, null_seed, n_teachers, n_null_teachers, log=print):
    os.makedirs(root, exist_ok=True)
    for s in seeds:
        write_world(root, generate_world(s, False, n_teachers))
        log(f"  wrote {world_name(s, False)} ({n_teachers} teachers)")
    if null_seed is not None and null_seed >= 0:
        write_world(root, generate_world(null_seed, True, n_null_teachers))
        log(f"  wrote {world_name(null_seed, True)} ({n_null_teachers} teachers)")
    with open(os.path.join(root, "DISCLAIMER.txt"), "w") as f:
        f.write(DISCLAIMER + "\n")
