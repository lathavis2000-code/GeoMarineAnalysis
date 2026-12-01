# 10b V3 build notes (extended-field generator, rules, CLI, data)

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.

Status: built and unit-tested; the pre-registered evaluation on seeds 4101-4105 / 4199 has NOT been run (a later step does that). Nothing committed or pushed by this step. Pre-registration: `docs/10_PREREGISTRATION_V3.md` (written before any of this code).

Code fingerprint at hand-off: sha256 over all `src/**/*.py` begins `a9420d7c7313f320`; over the 7 new modules (`synth_ext, ingest_ext, arr_ext, resilience_ext, portfolio_ext, evaluate_ext, pipeline_ext`, concatenated in that order) `120606e77b9fb03c`. The v2 fingerprint at registration was `8fcf08fa506f3787` (all of `src/`), so any later change is detectable.

## What was added (existing rules, thresholds, synth.py, evaluate.py untouched)

| file | role |
|---|---|
| `src/rcl/synth_ext.py` | latent world per seed (`generate_world`), reporting layer (`report_extended`), core 11-column view (`core_view`), writers (`write_world`, `generate_all`). `synth.py` is not edited; the unit test regenerates seed 3101 and compares it byte for byte with `data_v2/seed_3101`. |
| `src/rcl/ingest_ext.py` | `load_extended`: stock `read_ai_class_log` for validation, then restores minutes and understanding for every AI session (the stock loader blanks minutes without teacher use and understanding without student use). The stock loader's warnings about those two blanked fields remain in `load_report.csv`; they are expected. |
| `src/rcl/arr_ext.py` | Avoidance / Resistance / Recovery from chips, `assessment_mode`, `concern_resolved`, `tool_problem` (rules exactly as in docs/10 section 6). Reuses `arr_real` machinery. |
| `src/rcl/resilience_ext.py` | same four components and weights; R from `concern_resolved` + `tool_problem` events; U, S, W from all-AI-session understanding and minutes. |
| `src/rcl/portfolio_ext.py` | every cell scored on both axes; same bleached rule, selection, K, baselines. |
| `src/rcl/evaluate_ext.py` | paired differences (t-CI over seeds), P1-P3, component DROP / KEEP-EXPERIMENTAL / ADOPT-CONDITIONAL, V-A..V-D verdict, robustness label, lowest rate at which P1 holds. |
| `src/rcl/pipeline_ext.py` | `run_analysis_ext`, `analyze_extended`: CSV-only comparator (existing `pipeline_real.run_analysis`, once, on `data_v3/core`) plus every requested grid cell; writes `results_v3/`. |
| `src/rcl/cli.py` | only additions: `generate --extended`, `analyze --extended [--grid primary|all|cell,cell] [--with-context]`. Default and `--legacy` paths unchanged (existing CLI tests pass). |
| `tests/test_ext_v3.py` | 20 new tests; whole suite 70 passed (50 old + 20 new). |

## Design

**One world, two views, many reporting layers.** `generate_world(seed)` draws everything latent (classroom types, theta, sessions, true events). `report_extended(world, rate, wrong)` turns true events into what a teacher would record, using uniforms from an RNG that depends on the seed only, so grid cells are coupled draw by draw and differ only in reporting. Consequences: the 11 core columns, the minutes, understanding, flags and notes are identical in every grid cell; `data_v3/core/<seed>/` (first session per class and date, minutes only with teacher use, understanding only with student use, i.e. the v2 app's core export) is written once and is what the existing pipeline sees. Paired differences therefore reflect the extra fields, not a different random world. Seeds 4101-4105 and 4199 are new worlds; they are not the 3101-style worlds plus fields (the extended session loop consumes random numbers differently), so v2 numbers are context, not a within-world baseline.

**Layout.** `data_v3/core/{seed_41xx,null_seed_4199}/` (ai_class_log.csv, context, truth_classrooms.csv, truth_practices.csv = both-axis ROI, truth_practices_singleaxis.csv = v2-style diagnostic); `data_v3/ext_rRR_wWW/<dataset>/` (ai_class_log_extended.csv, same context and truth, `truth_event_counts.csv` = true events vs ticked tags per class, `meta.json`). Cells: r in {20,50,80}% x w in {0,10,20}% plus `ext_r00_w00` (ablation), primary `ext_r50_w10`. Size 105 MB. Extended dirs have no `ai_class_log.csv`, so the old `analyze` ignores them.

**Latent mechanics added** (all in `generate_world`; assumed, listed in docs/10 section 4): second and third same-day sessions (20% / 4% of logged slots); task type drawn from use-dependent weights; 12% assessments, redesigned 80% for planted resistors, 10% otherwise; by-design AI-free sessions = planted avoiders' AI-free blocks plus a 4% background in every class; `tried_new_workflow` event = the generator's novel-purpose exploration (50% recoverers, 6% others); `tool_problem` event on 75% of bad episodes plus 2% background; `concern_resolved` truth = the good flag came from a real resolution, or 35% of random good flags; minutes for student-only sessions and understanding for teacher-only sessions from small assumed cell effects (`S_TIME`, `T_DELTA`); both-axis cell truth and ROI.

**Reporting layer** (the assumption): each true event is ticked with probability r_c = clip(r exp(0.45 z_c - 0.10), 0, 0.99), z_c = 0.6 standardised theta + 0.8 N(0,1) (enthusiastic, higher-theta teachers tag more); a ticked chip is swapped to another chip with probability w; plus a spurious chip on 0.1 w r_c of sessions; `assessment_mode` and `concern_resolved` answers flipped with probability w; recording rates for task_type 85%, assessment_mode 85%, concern_resolved 80%; tool_problem "no" 50% / blank 50%. At r = 0 nothing is ticked (ablation).

**Rules** are exactly the docs/10 section 6 specification. Two small implementation facts the pre-registration left open: the recovery rule also requires the stock `min_sessions` = 20 (as the existing rule does), and the avoidance direction guard is the stock `none_share >= peer none_share`. No constant was changed after seeing development results.

**Evaluation.** Original `evaluate.aggregate / null_criteria / seed_criteria` and S1, S2, S4 run unchanged on both pipelines (C4 truth = both-axis ROI for both pipelines; single-axis diagnostic stored as `portfolio_singleaxis_diag`, no pass/fail). The paired file `results_v3/<cell>/paired.csv`, `results_v3/summary.json` (per-cell verdict, component status, null limits, robustness) and `criteria_summary.csv` per cell and for `csv_only` are written by one command.

## How to run (not yet run on the evaluation seeds)

```
cd resilientclasslog
PYTHONPATH=src python3 -m rcl.cli generate --extended --grid all      # already done: data_v3/ (65 s)
PYTHONPATH=src python3 -m rcl.cli analyze  --extended --grid all      # later agent: all 10 cells (est. 25-40 min on 4 cores); primary only: --grid primary
PYTHONPATH=src python3 -m pytest -q                                   # 70 passed
```
Smoke on development seeds (this step): `generate --extended --seed 9101 9102 9103 --null-seed 9199 --out <scratch>`, then `analyze --extended --out <scratch> --results <scratch> --seed 9101 9102 9103 --null-seed 9199 --only-seeds --grid ext_r50_w10 --draws 100 --sens-draws 100 --no-figs`.

## Development-seed smoke results (9101-9103, null 9199; NOT evaluation, not a result)

Run only to check that the pipeline works end to end, with 100 Dirichlet and baseline draws. Primary cell: paired macro-F1 +0.34 (0.34 CSV-only to 0.69 extended), composite Spearman +0.14 (min 0.36 to 0.54), oracle Jaccard -0.003 (0.37 both; the extended fields did not help the portfolio), null flag rates 0. Ablation cell (no chips): macro-F1 +0.04 (not significant), Spearman +0.16: the resilience gain comes from the non-chip fields (all-session understanding and minutes, more sessions), the ARR gain from the chips. Rates 0.2/w 0.2 still beat CSV-only on macro-F1 at 3 seeds. Spurious tags at w = 0.2 produced a null resistance flag rate of 1.4%. These were looked at once; no rule or generator constant was changed afterwards. The dev seeds are used up for tuning purposes; do not tune on 4101-4105.

## Risks and caveats

1. **Circularity (most important).** Generator and rules were written by the same author with matching semantics (e.g. the `tried_new_workflow` event is exactly the generator's exploration; tags are conditionally independent given the event). The extended rules are close to the optimal readers of this generator, so large gains are expected and mean little about real teachers. Results are "if teachers behave like this".
2. **Reporting model is assumed.** Tick rates, wrong-tag mechanics, chip-use bias, spurious tags and missingness are guesses; real tick behaviour may be correlated with burden, mood or the thing measured (e.g. teachers tag AI-free days only when they felt virtuous), and chips may be misunderstood. Added burden would lower r. The grid covers rate and error, not structural misreading.
3. **Both-axis ROI is partly invented.** Understanding for teacher-only sessions and minutes for student-only sessions come from small effects we made up; whether teachers can give meaningful numbers is untested. The portfolio gain (P3) is limited by noisy bucketed minutes and four-level impressions; dev smoke shows no gain.
4. **Paired CI over 5 worlds** is wide, a descriptive interval over seeds, not a population statement. Only the primary cell is confirmatory; the other 9 are descriptive and uncorrected.
5. **CSV-only comparator semantics.** "First session per day, app core export" is a modelling choice; the 11-column view loses the other sessions.
6. **The loader warns** on student-only minutes and teacher-only understanding in the extended file by design (the stock contract blanks them); `ingest_ext` restores them. A real extended export from the app has the same property (docs/09).
7. **Recovery from `concern_resolved`** only exists where a concern was logged first, so classes that log few concerns stay hard; the trial chip carries most recovery signal in the generator.
8. A parallel snapshot commit containing partial `data_v3/` and these sources appeared in git during the work (not made by this step).
9. Context-file runs for the extended pipeline exist (`--with-context`) but are untested beyond a code path shared with `arr_real`; they are secondary in the pre-registration.
