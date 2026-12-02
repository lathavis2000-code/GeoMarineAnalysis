"""CLI: python -m rcl.cli {generate,analyze,all,validate} [--seed ...] [--out ...] [--legacy | --extended | --portfolio-v4 | --v5]

Default = v2: the pipeline reads the REAL AI Class Log CSV format (docs/00b). `--legacy` runs the v1
pipeline on the original synthetic schema (kept so the original results remain reproducible).
SYNTHETIC research prototype.
"""
from __future__ import annotations

import argparse
import json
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


def _gen_v5(a):
    from .synth_v5 import generate_all
    from .evaluate_v5 import check_registered
    check_registered(list(a.seed) + ([a.null_seed] if a.null_seed >= 0 else []), a.final)
    generate_all(a.out, seeds=a.seed, null_seed=a.null_seed if a.null_seed >= 0 else None, n_teachers=a.n_teachers or 60)
    print(f"generated v5 longitudinal data: {len(a.seed)} structured + {int(a.null_seed >= 0)} null in {a.out}")
    print(DISCLAIMER)


def _analyze_v5(a):
    from .evaluate_v5 import analyze
    mode = "select" if a.select else "all"
    res = analyze(a.out, a.results, a.seed, a.null_seed if a.null_seed >= 0 else None, mode=mode, final=a.final,
                  B=a.boot_draws, workers=a.workers, max_teachers=a.max_teachers)
    if "confirmation" in res:
        print("verdicts:", res["confirmation"]["verdict"])
    print(DISCLAIMER)


def _root():
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


# ---------------------------------------------------------------------------------------------------------------------------------
# v6 integrity freeze (docs/25 fix 23-13; docs/20b section 15.7, Amendment F). INTEGRITY ONLY: no statistic, model, seed or threshold changes.
# `--final` (generate and analyze) refuses unless every pin in results_v6/dev/freeze.json still matches.
# ---------------------------------------------------------------------------------------------------------------------------------
FREEZE_REL = os.path.join("results_v6", "dev", "freeze.json")
FREEZE_APP = os.path.join("starter", "ai_class_log_v6_proposed.html")
FREEZE_APP_SCRIPTS = ("rcl6-constants", "rclfore6-src", "rclviz")        # every script of the page except rcl6-registered (the only block edited after the run)


def _sha_bytes(b):
    import hashlib
    return hashlib.sha256(b).hexdigest()


def _sha_path(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _app_script_hashes(root):
    import re
    html = open(os.path.join(root, FREEZE_APP), encoding="utf8").read()
    out = {}
    for sid in FREEZE_APP_SCRIPTS:
        m = re.search(r'<script id="%s">(.*?)</script>' % re.escape(sid), html, re.S)
        if not m:
            raise SystemExit(f"refusing --final: script {sid} not found in {FREEZE_APP}")
        out[sid] = _sha_bytes(m.group(1).encode("utf8"))
    return out


def _eval_listing(root):
    """Sorted relative paths and sizes of data_v6/eval, from the directory listing only (file contents are NOT read here)."""
    base = os.path.join(root, "data_v6", "eval")
    rows = []
    for dp, _dn, fns in os.walk(base):
        for fn in fns:
            full = os.path.join(dp, fn)
            rows.append((os.path.relpath(full, base).replace(os.sep, "/"), os.path.getsize(full)))
    rows.sort()
    return len(rows), _sha_bytes("".join(f"{r}\t{n}\n" for r, n in rows).encode("utf8"))


def freeze_pins(root, with_eval=True):
    pins = {"purpose": "integrity freeze (docs/20b 15.7, Amendment F); no statistical change",
            "src_sha256": {f: _sha_path(os.path.join(root, "src", "rcl", f)) for f in sorted(os.listdir(os.path.join(root, "src", "rcl"))) if f.endswith(".py")},
            "doc_20b_sha256": _sha_path(os.path.join(root, "docs", "20b_V6_PREREGISTRATION.md")),
            "golden_v6_sha256": _sha_path(os.path.join(root, "tests", "golden_v6", "golden_v6.json")),
            "app_scripts_sha256": _app_script_hashes(root)}
    if with_eval:
        n, h = _eval_listing(root)
        pins["eval_listing"] = {"files": n, "sha256_paths_and_sizes": h}
    return pins


def write_freeze(root, registered_manifest=None):
    pins = freeze_pins(root)
    pins["eval_registered_manifest_sha256_recorded_in_20b"] = registered_manifest
    with open(os.path.join(root, FREEZE_REL), "w") as f:
        json.dump(pins, f, indent=1, sort_keys=True)
        f.write("\n")
    return pins


def check_freeze(root, data=False):
    """Raise SystemExit when any frozen pin differs. data=True (analysis) also pins the directory listing of data_v6/eval and refuses a second final run."""
    path = os.path.join(root, FREEZE_REL)
    if not os.path.exists(path):
        raise SystemExit(f"refusing --final: {FREEZE_REL} (the integrity freeze, docs/20b 15.7) does not exist")
    want = json.load(open(path))
    got = freeze_pins(root, with_eval=data)
    for f, h in want["src_sha256"].items():
        if got["src_sha256"].get(f) != h:
            raise SystemExit(f"refusing --final: src/rcl/{f} changed since the integrity freeze")
    extra = sorted(set(got["src_sha256"]) - set(want["src_sha256"]))
    if extra:
        raise SystemExit(f"refusing --final: new src/rcl files since the integrity freeze: {extra}")
    for key, what in (("doc_20b_sha256", "docs/20b_V6_PREREGISTRATION.md"), ("golden_v6_sha256", "tests/golden_v6/golden_v6.json")):
        if got[key] != want[key]:
            raise SystemExit(f"refusing --final: {what} changed since the integrity freeze")
    for sid, h in want["app_scripts_sha256"].items():
        if got["app_scripts_sha256"].get(sid) != h:
            raise SystemExit(f"refusing --final: page script {sid} changed since the integrity freeze (only rcl6-registered may change)")
    if data:
        if got["eval_listing"] != want["eval_listing"]:
            raise SystemExit("refusing --final: the file listing (paths, sizes) of data_v6/eval differs from the freeze")
        fin = os.path.join(root, "results_v6", "final")
        if os.path.isdir(fin) and os.listdir(fin):
            raise SystemExit("refusing --final: results_v6/final already exists (a registered run was already made; a disclosed re-run needs a new amendment)")
    return want


def _gen_v6(a):
    from . import synth_v6 as S6
    S6.check_registered(list(a.seed) + ([a.null_seed] if a.null_seed >= 0 else []), a.final)
    if a.final:
        from .devstudy_v6 import check_amendment_m
        check_amendment_m(_root())
        check_freeze(_root())
    nt = a.n_teachers if a.n_teachers is not None else (S6.N_REG if a.final else S6.N_DEV)
    nn = a.n_null_teachers if a.n_null_teachers is not None else (S6.N_REG_NULL if a.final else S6.N_DEV_NULL)
    S6.generate_all_v6(a.out, a.seed, a.null_seed if a.null_seed >= 0 else None, nt, nn)
    print(f"generated v6 longitudinal data: {len(a.seed)} structured ({nt} teachers) + {int(a.null_seed >= 0)} null ({nn}) in {a.out}")
    print(DISCLAIMER)


def _analyze_v6(a):
    from . import devstudy_v6 as D
    from . import evaluate_v6 as E
    from . import forecast_v6 as F6
    from .synth_v6 import check_registered
    check_registered(list(a.seed) + ([a.null_seed] if a.null_seed >= 0 else []), a.final)
    root = _root()
    res = a.results
    os.makedirs(res, exist_ok=True)
    if a.amend_m:
        D.append_amendment_m(root)
        print("Amendment M appended to docs/20b_V6_PREREGISTRATION.md")
        return
    if a.amend_a4:
        D.append_amendment_a4(root, open(a.amend_a4).read())
        print("Amendment A4 frozen numbers (15.4) appended to docs/20b_V6_PREREGISTRATION.md")
        return
    if a.amend_a5_text:
        D.append_amendment_a5_text(root, open(a.amend_a5_text).read())
        print("Amendment A5 text (15.5) appended to docs/20b_V6_PREREGISTRATION.md")
        return
    if a.amend_a5:
        D.append_amendment_a5(root, open(a.amend_a5).read())
        print("Amendment A5 frozen numbers (15.6) appended to docs/20b_V6_PREREGISTRATION.md")
        return
    nm = lambda s, nl: E.world_name(s, nl)
    load = lambda s, nl: E.load_world(os.path.join(a.out, nm(s, nl)))
    if a.final:
        D.check_amendment_m(root)
        fr = check_freeze(root, data=True)
        print("integrity freeze verified:", len(fr["src_sha256"]), "src files, 20b, golden, page scripts, eval listing")
        F6.load_frozen(os.path.join(root, "results_v6", "dev"))
        from .evaluate_v6 import analyze_final
        analyze_final(a.out, res, a.seed, a.null_seed, workers=a.workers, max_teachers=a.max_teachers)
        print(DISCLAIMER)
        return
    ws = [load(s, False) for s in a.seed]
    nws = [load(a.null_seed, True)] if a.null_seed >= 0 else []
    if a.calibrate:
        D.calibrate(ws, res, workers=a.workers, max_teachers=a.max_teachers)
    if a.learning:
        sel = json.load(open(os.path.join(res, "selection.json")))
        D.learning(ws, nws, sel, res, workers=a.workers, thin_teachers=a.max_teachers)
    if a.rehearse:
        F6.load_frozen(res)
        from .evaluate_v6 import analyze_worlds
        analyze_worlds(ws, nws, F6.FC6["FROZEN"], os.path.join(res, "rehearsal"), workers=a.workers)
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
        p.add_argument("--final", action="store_true",
                       help="--portfolio-v4: allow the registered evaluation seeds 5101-5105 / 5199; --v5: allow 6101-6105 / 6199")
        p.add_argument("--v5", action="store_true",
                       help="v5 longitudinal forecasting (docs/13-14b); DEV seeds 6001-6003 / 6099, data_v5/dev, results_v5/dev; "
                            "the registered seeds 6101-6105 / 6199 are refused unless --final")
        p.add_argument("--select", action="store_true", help="--v5 analyze: selection window only (calibration step)")
        p.add_argument("--workers", type=int, default=1, help="--v5 analyze: worker processes")
        p.add_argument("--boot-draws", type=int, default=None, help="--v5 analyze: bootstrap draws B (default 200)")
        p.add_argument("--max-teachers", type=int, default=None, help="--v5 analyze: only the first N teachers per world (smoke)")
        p.add_argument("--n-teachers", type=int, default=None, help="--v5 / --v6 generate: teachers per structured world (v5 default 60; v6 dev 60, final 100)")
        p.add_argument("--n-null-teachers", type=int, default=None, help="--v6 generate: teachers in the null world (dev 150, final 450)")
        p.add_argument("--v6", action="store_true",
                       help="v6 pooled forecasting (docs/20-20b); DEV seeds 7001-7003 / 7099, data_v6/dev, results_v6/dev; "
                            "registered seeds 7101-7105 / 7199 are refused unless --final (which also needs Amendment M)")
        p.add_argument("--dev", action="store_true", help="--v6: development phase (the default without --final)")
        p.add_argument("--calibrate", action="store_true", help="--v6 --dev analyze: calibration + model selection -> selection.json")
        p.add_argument("--learning", action="store_true", help="--v6 --dev analyze: learning-curve study + minimum-data rule")
        p.add_argument("--rehearse", action="store_true", help="--v6 --dev analyze: run the registered procedure on DEV worlds (smoke)")
        p.add_argument("--amend-a4", default=None, metavar="RESULTS_MD",
                       help="--v6: append the frozen numbers of Amendment A4 (15.4) to docs/20b once, with this results text file")
        p.add_argument("--amend-a5-text", default=None, metavar="TEXT_MD",
                       help="--v6: append the Amendment A5 text (15.5) to docs/20b once, BEFORE the dev selection is re-run")
        p.add_argument("--amend-a5", default=None, metavar="RESULTS_MD",
                       help="--v6: append the frozen numbers of Amendment A5 (15.6) to docs/20b once, with this results text file")
        p.add_argument("--amend-m", action="store_true", help="--v6: append Amendment M to docs/20b (once, after the dev study)")
    v = sub.add_parser("validate", help="validate an AI Class Log CSV and print the load report")
    v.add_argument("file")
    v.add_argument("--allow-k5", action="store_true")
    v.add_argument("--max-issues", type=int, default=50)
    a = ap.parse_args(argv)
    if a.cmd == "validate":
        return _validate(a)
    if getattr(a, "v6", False):
        from .synth_v6 import DEV_SEEDS, DEV_NULL, REG_SEEDS, REG_NULL
        a.seed = a.seed or (REG_SEEDS if a.final else DEV_SEEDS)
        a.out = a.out or ("data_v6/eval" if a.final else "data_v6/dev")
        a.results = a.results or ("results_v6/final" if a.final else "results_v6/dev")
        a.null_seed = (REG_NULL if a.final else DEV_NULL) if a.null_seed is None else a.null_seed
        if a.cmd in ("generate", "all"):
            _gen_v6(a)
        if a.cmd in ("analyze", "all"):
            _analyze_v6(a)
        return
    if getattr(a, "v5", False):
        from .synth_v5 import DEV_SEEDS, DEV_NULL, REG_SEEDS, REG_NULL
        a.seed = a.seed or (REG_SEEDS if a.final else DEV_SEEDS)
        a.out = a.out or ("data_v5/eval" if a.final else "data_v5/dev")
        a.results = a.results or ("results_v5/final" if a.final else "results_v5/dev")
        a.null_seed = (REG_NULL if a.final else DEV_NULL) if a.null_seed is None else a.null_seed
        if a.cmd in ("generate", "all"):
            _gen_v5(a)
        if a.cmd in ("analyze", "all"):
            _analyze_v5(a)
        return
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
