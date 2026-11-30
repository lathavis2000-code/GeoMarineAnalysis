# 05 FIX LOG

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.

Fixer role. Nothing committed or pushed. The v1 results (`results/`, `data/`, `docs/03`) are kept unchanged for comparison. The pre-registered C1-C7 are unchanged and still count as FAILED (C1, C2, C4) on the v1 data. The fresh seeds 3101-3105 / 3199 were generated after `05c_PREREGISTRATION_V2.md` and have NOT been analysed (no final evaluation run; only pytest and tiny smoke runs).

## A. Interface (task 1)

| change | file | why |
|---|---|---|
| Loader/validator for the exact real header | `src/rcl/ingest.py` | The input contract is the app's CSV (00b). Wrong header raises `HeaderError`. Bad rows (bad date, K-5 grade, unknown subject / ai_use / flag, blank class, ragged row, duplicate class+date) are rejected and listed in a load report (`load_report.csv` per run). Fixable oddities (unknown purpose codes, purposes or minutes on a side with no AI use, minutes not in {5,10,15,30,45,60}, bad understanding, blank flag) are warned and cleaned. Blanks are legal. `|`-joined codes become tuples. The app's formula-guard apostrophe is stripped. BOM, quoting, commas in notes handled. `python -m rcl.cli validate FILE` prints the report. |
| Optional context loader + join by class | `ingest.read_context`, `join_context` | `ctx_*` columns are PROPOSED app additions; validated, unmatched classes reported, never required. |
| New generator emitting the real format | `src/rcl/synth.py` | Writes `ai_class_log.csv` (exact header, 6-8 and 9-12, class names prefixed `SYNTH`), `ai_class_log_context_PROPOSED.csv`, `truth_classrooms.csv`, `truth_practices.csv`, `meta.json`. Optional `--k5-extension N` writes K-2/3-5 rows ONLY to `synthetic_k5_extension_log.csv` (strict loader rejects them). Latent mechanics from v1 kept: planted avoid/resist/recover archetypes, theta, district pressure confounder, ban-district 30% misreporting, MNAR logging, bad episodes. Practices are now (purpose code x subject x grade) because the app has no task type. |
| CLI | `src/rcl/cli.py` | Default = v2 (real interface, `data_v2/`, `results_v2/`, fresh seeds). `--legacy` reproduces v1. New `validate` command. `analyze` runs a primary CSV-only pass and a secondary with-context pass. |
| Fresh seeds | `data_v2/` | 3101-3105 structured, 3199 null. Old data/results untouched. |

Fields the real CSV does not have and the generator therefore hides from the pipeline: task type, class size, IEP share, policy, pressures, numeric understanding, bad-episode / trial / failure-logged / days-to-recover columns, assessment mode, ARR tag.

## B. Re-derivation from real columns only (task 2) and debugger recommendations (task 3)

| item | v1 (inputs) | v2 (inputs: real columns only) | debugger recommendation |
|---|---|---|---|
| Avoidance | share of foundational-task entries with ai_user none | AI-free sessions in none-runs of >= 4 consecutive logged sessions; one-sided permutation test (999 shuffles of the class's own sessions) so between-class adoption differences do not matter; alpha 0.05; none share >= peer share. A beta-binomial share test is computed as a diagnostic (`p_avoid_share`) but not used. Ban exclusion removed (policy is not in the CSV); with context, peers are grade band x policy. | exact test, minimum n: done (permutation test, n >= 20 sessions). Ban question: no longer decided by rule; policy only enters via the optional context peers. |
| Resistance | redesigned assessments + hold test | teacher-only share of AI sessions above peers (beta-binomial with robust MAD overdispersion, n_ai >= 10, alpha 0.05, gap >= 0.15) AND student-AI outcomes stable (hindered share not significantly above peers; with fewer than 5 scored student sessions counted stable, a stated limitation). | drop the hold test: done (the hold test is gone; stability is now a one-sided exact test, not a gap threshold). |
| Recovery | >= 1 episode + failure_log_rate + trial_rate + days | concern->good flag sequences: share of concern flags followed by a good flag within 4 logged sessions vs peers (exact test, >= 2 concerns), OR higher flagged-session share than peers (reflective logging); Bonferroni over the two; veto if concerns are mostly unresolved. | trial-rate recovery: NOT possible as stated, the real CSV has no `new_workflow_trial`. A purpose-novelty proxy was built (`exploration()` in `arr_real.py`) and found to separate recoverers poorly on dev seeds (explore rate about 0.29 for both groups), so it is computed but not used. |
| Bleached | `ai_use_share` and `uc_shrunk <= -0.4` | student purposes only: `r_hat` = share of student-AI sessions in the (subject, grade) that list the purpose, >= 0.30, AND shrunk with/without contrast of understanding scores (cell sessions minus other student sessions in the same subject x grade) <= -0.25. Understanding is categorical (helped +1, same 0, hindered -1; unsure and blank unscored). | r_hat proxy: done. The absolute understanding threshold was replaced by a with/without contrast because subject, grade and class baselines move the absolute level by more than the planted effect (dev-seed check). |
| Resilience U | raw mean 1-5 | helped/same/hindered score residualised on grade and subject (always) and on IEP share, testing pressure, prep deficit, policy only when the context file is given; shrunk to the cohort. | pressure-adjusted U when context given: done. |
| Resilience S, W, R | pressure slope, prep deficit, days to recover | S: variation of 4-week block means + concern-flag rate; W: mean teacher minutes (half prep deficit only with context); R: share of concerns followed by good, shrunk. Weights 0.35/0.25/0.20/0.20 unchanged. | state that W/S do not track theta: the composite is kept as defined (C2 stays as pre-registered); S2 tests the adjusted U separately. |
| Portfolio | cell = task x subject x grade, ROI = 0.5 z(time) + 0.5 z(understanding) | cell = purpose x subject x grade (17 x 9 x 2 = 306, K = 92). The app records minutes only for teacher-side use and understanding only for student-side use, so a teacher cell is scored on time only and a student cell on understanding only (the other axis is 0). Same constrained selection, same baselines code. | like-for-like C4: S1 added. |

## C. Criteria
- `evaluate.py`: original `seed_criteria`, `aggregate`, `null_criteria` untouched in definition. Added only an optional `keys` argument (cell keys) and a lookup of the policy in truth for the non-ban avoidance diagnostic.
- New `secondary_criteria` S1-S4, labelled SECONDARY in the output, pre-registered in 05c. None replaces a C criterion.

## D. Tests (task 3 "update tests, add loader tests")
No assertion in the original 20 tests was edited. `test_cli_smoke.py`: the v1 end-to-end test now passes `--legacy` (its interface moved), plus a new v2 end-to-end test. New: `test_ingest.py` (header, blanks, `|` codes, 7 malformed-row kinds, cleaning warnings, duplicates, K-5 gate, quoting, formula guard, context validation and join, BOM), `test_synth_real.py` (exact header, loads with zero issues, K-5 only in labelled extension, context/truth joined by class, no truth in the input, determinism, field rules, null), `test_real_pipeline.py` (avoidance from none-runs, resistance incl. unstable outcomes, recovery incl. unresolved-concern case, context peers, component bounds, adjusted U, cell table axes, bleached proxy). A test written for recovery exposed a real rule flaw (heavy flagging without resolution was labelled Recovery); the rule was fixed (veto on unresolved concerns), not the test. Result: 43 passed.

## E. Development seeds (disclosure)
Generator strength and rule parameters were set while looking at three development seeds (9001-9003) and two nulls (9098, 9099): an initial share-based avoidance test and purpose-novelty recovery had almost no power, so avoidance became bursty AI-free blocks (generator) with a run test (rule), recovery moved to flag sequences, the planted exploration was rewritten to pick unseen purposes, understanding harm dominates sessions that list a harmful purpose, and session density went to 5 slots per week. That is a real caveat: the generator and the rules were co-designed, so recovering planted bursts is partly circular. Parameters were frozen before the fresh seeds were generated.

## F. What was NOT fixed
- The v1 failures are not "fixed" retroactively; they stand. The v2 numbers are a new experiment on a different interface.
- Avoidance remains hard from the CSV alone: between-class adoption differences and ban-district misreporting (30%) are invisible without context. Dev recall was about 0.1-0.5 CSV-only and 0.3-0.5 with context.
- Recovery recall is low (dev about 0.2-0.3) because most classrooms log few concerns; trial rate cannot be observed.
- Resistance counts a class with no student-AI evidence as "stable" and cannot distinguish deliberate teacher-only use from non-adoption by students.
- Understanding is a teacher impression recorded only for student sessions: per-cell ROI cannot combine time and understanding; teacher-purpose cells have no understanding at all. The oracle ROI in the truth is defined to match this (one axis per cell), which also makes the time-only baseline comparison less informative.
- S (stability) and W (workload) are not validated as resilience; composite C2 likely fails again (see 05c).
- Sparse-data failure (v1 seed 117 type) not addressed; split-half noise not addressed; no multiple-seed sign test run yet; K-5 extension is generated only on request and not analysed.
- Figures: only resilience, sensitivity and baselines are produced for v2 (quadrant/heatmap figures not ported).
- Release of results, README and figure disclaimers for v2 belong to the next agent (06).
