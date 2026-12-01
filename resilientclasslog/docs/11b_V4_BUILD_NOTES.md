# 11b V4 build notes (portfolio v4)

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.

Status: built, unit-tested (77 tests pass: 70 old + 7 new), smoke-run on DEV seeds 9201-9203 and dev null 9299 only. The registered evaluation (seeds 5101-5105, null 5199) has NOT been run; `results_v4/` holds only `dev/` and the prior-seed diagnostic. Pre-registration `docs/11_PREREGISTRATION_V4.md` is unchanged since it was written (before any v4 module). Nothing committed or pushed. `synth_ext.py` and all existing rules/thresholds untouched; `cli.py` only gained options.

## Files
`src/rcl/portfolio_v4.py` (estimator, gates, bootstrap, permutation null, per-stratum MILP via scipy HiGHS), `evaluate_v4.py` (oracle, metrics, blocked validation, paired Q1-Q4 / B / A / N checks, verdict), `pipeline_v4.py` (generate, analyze; refuses 5101-5199 unless `--final`), `scripts/v4_diagnostic.py` (section 1 of the registration, prior seeds only), `tests/test_portfolio_v4.py`.

## Run
```
PYTHONPATH=src python3 -m rcl.cli generate --portfolio-v4                       # dev data -> data_v4/dev (done)
PYTHONPATH=src python3 -m rcl.cli generate --portfolio-v4 --seed 5101 5102 5103 5104 5105 --null-seed 5199 --out data_v4/eval   # done (generation only, 18 MB total, not gitignored: < 20 MB)
PYTHONPATH=src python3 -m rcl.cli analyze  --portfolio-v4                       # dev smoke, ~1 min
# registered evaluation (later, once): analyze --portfolio-v4 --final --seed 5101 ... --null-seed 5199 --out data_v4/eval --results results_v4/eval
```
Data are deterministic (seeded generator). Eval-seed data were generated but their truth files and results were not read.

## Constants
No constant was changed after the dev smoke: all values in `V4Params` equal the registration. Nothing to amend.

## Dev smoke (9201-9203, null 9299; NOT a result, dev seeds used up)
Oracle Jaccard v4 0.521 vs v3 0.380 (+0.140, CI +0.085..+0.196); captured ROI 0.745 vs 0.585; held-out-classroom ROI +0.033 (CI spans 0); split-half stability 0.476 vs 0.303; dev checks: B2 (v4 captured ROI above naive time-only on >=4/5 seeds) is not evaluable with 3 seeds and printed False; naive time-only has higher classroom split-half stability (0.57-0.65) than v4. Null: 0 cells selected, all four axes gated out. Variants (descriptive): no risk term and no permutation gate each gain about +0.01-0.03 Jaccard; kappa 1 loses; blend 0.7/0.3 and 0.3/0.7 lose. Under-selection: 65-84 of 92 slots filled, 7-15 strata with unspent budget.

## Caveats
1. The gain is expected to be partly circular: the model pools over purpose x grade x subject, which is exactly how the generator builds truth (code + grade + subject explain 70-85% of true ROI variance). Prior-world checks (4101-4103, 9101-9103) gave Jaccard 0.48-0.55, above the per-cell-reader noise ceiling 0.47 for that reason.
2. Reliability/skill gates measure cross-half reproducibility, not validity.
3. Teacher-cell understanding (reliability about 0.3) and student-cell minutes remain weak; teacher-understanding axis is often gated out or low weight.
4. Dev smoke Q2/Q3 CIs include 0 with n=3; evaluation uses 5 seeds and may differ.
5. Memory: per-class Gram matrices use about 300 MB; an earlier smoke was killed (exit 137) by a container restart, rerun succeeded.
