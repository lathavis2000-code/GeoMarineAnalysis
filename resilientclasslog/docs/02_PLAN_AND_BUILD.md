# 02 PLAN AND BUILD

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.

## Plan (derived from 01_DESIGN.md)

| module | responsibility |
|---|---|
| `src/rcl/schema.py` | constants (grades, subjects, tasks), column list, disclaimer strings |
| `src/rcl/generate.py` | seeded generator; planted archetypes, practice-cell truth, confounders, missingness, null mode; writes log + truth files + meta |
| `src/rcl/arr.py` | classroom features and Avoidance/Resistance/Recovery rules (`ARRParams`) |
| `src/rcl/resilience.py` | U/S/W/R components, weighted score, Dirichlet/leave-out/one-at-a-time and half-life sensitivity |
| `src/rcl/prioritize.py` | per-cell table with shrinkage, ROI, Pareto flag, bleached rule, 30% selection with representation, `check_representation`, split-half reliability |
| `src/rcl/baselines.py` | random (pool / constrained), naive time-only, time-only constrained, understanding-only, pipeline-unconstrained |
| `src/rcl/evaluate.py` | truth-based metrics and the pre-registered criteria C1-C6 (only module reading truth) |
| `src/rcl/viz.py` | five figures, each with disclaimer footer, colour-blind-safe palette |
| `src/rcl/pipeline.py` | `run_analysis` (one dataset) and `analyze_all` (aggregate criteria) |
| `src/rcl/cli.py` | `python -m rcl.cli {generate,analyze,all} [--seed ...] [--out ...]` |

Run (from `resilientclasslog/`, `PYTHONPATH=src`): `python3 -m rcl.cli analyze --out data --results results`. Outputs per dataset in `results/<dataset>/`: `arr_classification.csv`, `resilience_scores.csv`, `sensitivity_*.csv`, `practice_portfolio.csv`, `bleached_pd_list.csv`, `baseline_masks.csv`, `criteria_seed.csv`, `metrics.json`, `figures/*.png`; aggregate `results/criteria_summary.{csv,json}`.

## Build status

- Implemented all modules above. Tests in `tests/` (generator determinism/ranges/null, ARR rules incl. ban exclusion and inconsistency guard, resilience bounds/weight invariance/sensitivity, portfolio size/representation/bleached/baselines, tiny CLI end-to-end with figures): `pytest` gives 20 passed.
- Datasets generated into `data/`: `seed_11, 22, 33, 44, 55` (140 classrooms, 36 weeks, thousands of rows each, all four grade bands and seven subjects, 5 classrooms per subject x grade stratum) and `null_seed_99`.
- NOT done by design: the full analysis was not run on `data/`; only the tiny smoke test (28 classrooms) ran. No thresholds have been tuned. Nothing committed or pushed.

## Known risks for the runner/debugger (not yet observed, just foreseeable)

1. Several criteria thresholds (C1 to C6) are untested guesses; report failures faithfully, do not loosen.
2. Sparse cells: some of the 196 cells may have < 5 AI entries (ineligible), making the portfolio smaller than K; `check_representation` and `n_selected` show this.
3. `random_gain_stats` normalises by the oracle's mean true ROI, so gains are comparable to `gain_captured`.
4. The null dataset still has latent `theta` driving understanding; only archetype/practice structure is removed, so `Spearman(score, theta)` is not a null test (C6 uses flag rates, bleached rate, split-half Jaccard).
5. `split_half_jaccard` halves the data, so cell counts are small; expect noisy values.
6. Recovery label can only be assigned to classrooms with a logged episode (limits recall by design).
