"""CLI: python -m rcl.cli {generate,analyze,all,validate} [--seed ...] [--out ...] [--legacy | --extended | --portfolio-v4]

Default = v2: the pipeline reads the REAL AI Class Log CSV format (docs/00b). `--legacy` runs the v1
pipeline on the original synthetic schema (kept so the original results remain reproducible).
SYNTHETIC research prototype.
"""
from __future__ import annotations

import argparse
import os

from .schema import DISCLAIMER

LEGACY_SEEDS = [11, 22, 33, 44, 55]
FRESH_SEEDS = [3101, 3102, 3103, 3104, 3105]     # v2 evaluation seeds (never used before; see 05c)
FRESH_NULL = 3199


def _gen_ext(a):
    from .synth_ext import generate_all, GRID, PRIMARY
    grid = GRID if a.grid == "all" else [PRIMARY]
    generate_all(a.out, seeds=a.seed, null_seed=a.null_seed if a.null_seed >= 0 else None, grid=grid,
                 n_classrooms=a.n_classrooms, weeks=a.weeks)
    print(f"generated EXTENDED (v3) data: {len(a.seed)} structured + {int(a.null_seed >= 0)} null, {len(grid)} reporting cell(s), in {a.out}")
    print(DISCLAIMER)


def _analyze_ext(a):
    from .pipeline_ext import analyze_extended
    from .synth_ext import GRID, PRIMARY, cell_tag
    if a.grid == "all":
        grid = GRID
    elif a.grid == "primary":
        grid = [PRIMARY]
    else:
        by = {cell_tag(*g): g for g in GRID}
        grid = [by[t] for t in a.grid.split(",")]
    only = [str(s) for s in a.seed] + ([str(a.null_seed)] if a.null_seed >= 0 else []) if a.only_seeds else None
    _, summ = analyze_extended(a.data, a.results, grid=grid, only=only, n_draws=a.draws, sens_draws=a.sens_draws,
                               make_figs=not a.no_figs, with_context=a.with_context)
    for tag, c in summ["cells"].items():
        print(f"== {tag} ==  {c['verdict']}")
        for k, v in c["paired"].items():
            if v["passed"] is not None:
                print(f"  paired {k}: mean diff {v['mean_diff']:+.3f}  CI {v['ci95'][0]:+.3f}..{v['ci95'][1]:+.3f}  {'PASS' if v['passed'] else 'FAIL'}")
        print("  components:", c["component_status"])
    print("robustness:", summ["robustness"], "| lowest rate with P1 passing:", summ["min_rate_P1_by_wrong"])
    print(DISCLAIMER)


def _gen_v4(a):
    from .pipeline_v4 import generate_v4
    generate_v4(a.out, a.seed, a.null_seed if a.null_seed >= 0 else None, n_classrooms=a.n_classrooms, weeks=a.weeks)
    print(f"generated v4 portfolio data: {len(a.seed)} structured + {int(a.null_seed >= 0)} null in {a.out}")
    print(DISCLAIMER)


def _analyze_v4(a):
    from .pipeline_v4 import analyze_v4
    only = [str(s) for s in a.seed] + ([str(a.null_seed)] if a.null_seed >= 0 else [])
    _, summ = analyze_v4(a.out, a.results, only=only, final=a.final, n_random=min(a.draws, 200))
    if "verdict" in summ:
        for r in summ["paired"]:
            print(f"  {r['id']} {r['metric']}: v4 {r['mean_v4']:.3f} vs v3 {r['mean_v3']:.3f}, mean diff {r['mean_diff']:+.3f} "
                  f"CI {r['ci95_lo']:+.3f}..{r['ci95_hi']:+.3f}  {'PASS' if r['passed'] else 'FAIL'}")
        v = summ["verdict"]
        print("checks:", v["checks"], "| verdict:", v["verdict"], "| mean oracle Jaccard v4/v3:",
              round(v["mean_oracle_jaccard_v4"], 3), round(v["mean_oracle_jaccard_v3"], 3))
    if "null" in summ:
        print("null false-select rate:", summ["null"]["v4_selected_frac"], "split-half:", summ["null"]["blocked"]["v4"]["stability"])
    print(DISCLAIMER)


def _gen(a):
    if a.legacy:
        from .generate import write_dataset
        for s in a.seed:
            write_dataset(os.path.join(a.out, f"seed_{s}"), s, null=False, n_classrooms=a.n_classrooms, weeks=a.weeks)
        if a.null_seed >= 0:
            write_dataset(os.path.join(a.out, f"null_seed_{a.null_seed}"), a.null_seed, null=True,
                          n_classrooms=a.n_classrooms, weeks=a.weeks)
    else:
        from .synth import write_dataset
        kw = dict(n_classrooms=a.n_classrooms, weeks=a.weeks, n_k5=a.k5_extension)
        for s in a.seed:
            write_dataset(os.path.join(a.out, f"seed_{s}"), s, null=False, **kw)
        if a.null_seed >= 0:
            write_dataset(os.path.join(a.out, f"null_seed_{a.null_seed}"), a.null_seed, null=True, **kw)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "DISCLAIMER.txt"), "w") as f:
        f.write(DISCLAIMER + "\n")
    print(f"generated {len(a.seed)} structured + {int(a.null_seed >= 0)} null dataset(s) in {a.out}")
    print(DISCLAIMER)


def _analyze(a):
    only = [str(s) for s in a.seed] if a.only_seeds else None
    kw = dict(n_draws=a.draws, sens_draws=a.sens_draws, make_figs=not a.no_figs)
    if a.legacy:
        from .pipeline import analyze_all
        _, rows = analyze_all(a.data, a.results, only=only, **kw)
        rows_by = {"legacy": rows}
    else:
        from .pipeline_real import analyze_all
        _, rows_by = analyze_all(a.data, a.results, only=only, with_context_run=not a.no_context_run, **kw)
    for mode, rows in rows_by.items():
        print(f"== {mode} ==")
        for r in rows:
            print(("PASS " if r["passed"] else "FAIL ") + f'{r["criterion"]} {r["name"]}: {r["value"]} (need {r["threshold"]})')
    print(DISCLAIMER)


def _validate(a):
    from .ingest import read_ai_class_log
    df, rep = read_ai_class_log(a.file, allow_k5=a.allow_k5)
    print(rep.summary())
    if len(rep.issues):
        print(rep.issues.head(a.max_issues).to_string(index=False))
    print(DISCLAIMER)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="rcl", description=DISCLAIMER)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("generate", "analyze", "all"):
        p = sub.add_parser(name)
        p.add_argument("--seed", type=int, nargs="+", default=None)
        p.add_argument("--out", default=None, help="dataset directory (default data_v2; data with --legacy)")
        p.add_argument("--n-classrooms", type=int, default=None)
        p.add_argument("--weeks", type=int, default=36)
        p.add_argument("--null-seed", type=int, default=None, help="-1 to skip the null dataset")
        p.add_argument("--results", default=None, help="default results_v2 (results with --legacy)")
        p.add_argument("--draws", type=int, default=1000)
        p.add_argument("--sens-draws", type=int, default=1000)
        p.add_argument("--no-figs", action="store_true")
        p.add_argument("--only-seeds", action="store_true", help="analyze only the datasets for --seed")
        p.add_argument("--legacy", action="store_true", help="v1 pipeline on the original synthetic schema")
        p.add_argument("--no-context-run", action="store_true", help="skip the with-context secondary run")
        p.add_argument("--k5-extension", type=int, default=0, help="synthetic K-5 classes, written to a separate file")
        p.add_argument("--extended", action="store_true",
                       help="v3: extended-field generator / rules (data_v3, results_v3; docs/10_PREREGISTRATION_V3.md)")
        p.add_argument("--grid", default="primary",
                       help="--extended: reporting-grid cells: primary | all | comma list such as ext_r50_w10,ext_r00_w00")
        p.add_argument("--with-context", action="store_true", help="--extended: also use the optional context file")
        p.add_argument("--portfolio-v4", action="store_true",
                       help="v4 practice portfolio (docs/11_PREREGISTRATION_V4.md); defaults to the DEV seeds 9201-9203 / 9299, data_v4/dev, results_v4/dev")
        p.add_argument("--final", action="store_true", help="--portfolio-v4: allow the registered evaluation seeds 5101-5105 / 5199")
    v = sub.add_parser("validate", help="validate an AI Class Log CSV and print the load report")
    v.add_argument("file")
    v.add_argument("--allow-k5", action="store_true")
    v.add_argument("--max-issues", type=int, default=50)
    a = ap.parse_args(argv)
    if a.cmd == "validate":
        return _validate(a)
    if getattr(a, "portfolio_v4", False):
        from .pipeline_v4 import DEV_SEEDS, DEV_NULL
        a.seed = a.seed or DEV_SEEDS
        a.out = a.out or "data_v4/dev"
        a.results = a.results or "results_v4/dev"
        a.n_classrooms = a.n_classrooms or 144
        a.null_seed = DEV_NULL if a.null_seed is None else a.null_seed
        if a.cmd in ("generate", "all"):
            _gen_v4(a)
        if a.cmd in ("analyze", "all"):
            _analyze_v4(a)
        return
    if getattr(a, "extended", False):
        from .synth_ext import EVAL_SEEDS, EVAL_NULL
        a.seed = a.seed or EVAL_SEEDS
        a.out = a.out or "data_v3"
        a.results = a.results or "results_v3"
        a.n_classrooms = a.n_classrooms or 144
        a.null_seed = EVAL_NULL if a.null_seed is None else a.null_seed
        a.data = a.out
        if a.cmd in ("generate", "all"):
            _gen_ext(a)
        if a.cmd in ("analyze", "all"):
            _analyze_ext(a)
        return
    leg = a.legacy
    a.seed = a.seed or (LEGACY_SEEDS if leg else FRESH_SEEDS)
    a.out = a.out or ("data" if leg else "data_v2")
    a.results = a.results or ("results" if leg else "results_v2")
    a.n_classrooms = a.n_classrooms or (140 if leg else 144)
    a.null_seed = (99 if leg else FRESH_NULL) if a.null_seed is None else a.null_seed
    a.data = a.out
    if a.cmd in ("generate", "all"):
        _gen(a)
    if a.cmd in ("analyze", "all"):
        _analyze(a)


if __name__ == "__main__":
    main()
