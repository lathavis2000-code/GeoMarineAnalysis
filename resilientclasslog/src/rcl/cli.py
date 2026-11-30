"""CLI: python -m rcl.cli {generate,analyze,all} [--seed ...] [--out ...]"""
from __future__ import annotations

import argparse
import os

from .generate import write_dataset
from .pipeline import analyze_all
from .schema import DISCLAIMER

DEFAULT_SEEDS = [11, 22, 33, 44, 55]


def _gen(a):
    for s in a.seed:
        write_dataset(os.path.join(a.out, f"seed_{s}"), s, null=False,
                      n_classrooms=a.n_classrooms, weeks=a.weeks)
    if a.null_seed >= 0:
        write_dataset(os.path.join(a.out, f"null_seed_{a.null_seed}"), a.null_seed, null=True,
                      n_classrooms=a.n_classrooms, weeks=a.weeks)
    with open(os.path.join(a.out, "DISCLAIMER.txt"), "w") as f:
        f.write(DISCLAIMER + "\n")
    print(f"generated {len(a.seed)} structured + {int(a.null_seed >= 0)} null dataset(s) in {a.out}")
    print(DISCLAIMER)


def _analyze(a):
    results, rows = analyze_all(a.data, a.results, only=[str(s) for s in a.seed] if a.only_seeds else None,
                                n_draws=a.draws, sens_draws=a.sens_draws, make_figs=not a.no_figs)
    for r in rows:
        print(("PASS " if r["passed"] else "FAIL ") + f'{r["criterion"]} {r["name"]}: {r["value"]} (need {r["threshold"]})')
    print(DISCLAIMER)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="rcl", description=DISCLAIMER)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("generate", "analyze", "all"):
        p = sub.add_parser(name)
        p.add_argument("--seed", type=int, nargs="+", default=DEFAULT_SEEDS)
        p.add_argument("--out", default="data", help="dataset directory (generate output / analyze input)")
        p.add_argument("--n-classrooms", type=int, default=140)
        p.add_argument("--weeks", type=int, default=36)
        p.add_argument("--null-seed", type=int, default=99, help="-1 to skip the null dataset")
        p.add_argument("--results", default="results")
        p.add_argument("--draws", type=int, default=1000)
        p.add_argument("--sens-draws", type=int, default=1000)
        p.add_argument("--no-figs", action="store_true")
        p.add_argument("--only-seeds", action="store_true", help="analyze only the datasets for --seed (plus none)")
    a = ap.parse_args(argv)
    a.data = a.out
    if a.cmd in ("generate", "all"):
        _gen(a)
    if a.cmd in ("analyze", "all"):
        _analyze(a)


if __name__ == "__main__":
    main()
