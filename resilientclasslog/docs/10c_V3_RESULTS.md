# 10c V3 RESULTS (pre-registered final evaluation, run once as written)

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.

Run: `PYTHONPATH=src python3 -m rcl.cli analyze --extended --grid all` on the existing `data_v3/` (seeds 4101-4105, null 4199, 10 grid cells), then `pytest -q`. Code fingerprint at run: sha256 over `src/**/*.py` begins `a9420d7c7313f320` = the build-notes hand-off value, so nothing in `src/` changed between build and evaluation. No threshold, seed, rule or grid cell was altered. No bug was found, so there are **no post-hoc corrected numbers**; everything below is as run. Outputs: `results_v3/` (`summary.json`, per-cell `paired.csv` and `criteria_summary.csv`, `csv_only/`), figures in `results_v3/figures/`. pytest: 70 passed (C7 test part satisfied; disclaimers present on outputs).

## 1. As-run verdict (docs/10 section 5)

**Primary cell r = 0.5, w = 0.10: V-C Partial** (P1 and P2 pass, P3 fails). Robustness label: **robust** (P1 passes in every grid cell with r >= 0.5, in fact in every cell with r >= 0.2; the best-case cell r=0.8, w=0 passes, so the ARR extension is not dropped). Lowest r at which P1 holds: 0.2 at every w. The same V-C verdict holds in all nine chip cells; the ablation cell (r = 0) is also V-C (1 of 3).

Component status in the primary cell:

| component | status | why |
|---|---|---|
| avoidance rule | ADOPT-CONDITIONAL | F1 0.835 (>= 0.60), paired +0.58 |
| resistance rule | ADOPT-CONDITIONAL | F1 0.731, paired +0.39 |
| recovery rule | KEEP-EXPERIMENTAL | paired +0.23 (CI > 0) but F1 0.589 < 0.60 |
| resilience score | KEEP-EXPERIMENTAL | paired Spearman +0.10 but min Spearman 0.512 < 0.60 |
| portfolio ROI | DROP | paired oracle-Jaccard +0.012, CI includes 0 |

## 2. Primary-cell paired results (extended vs CSV-only, same seeds, CSV file only, no context)

| id | metric | CSV-only | extended | mean d | 95% t-CI (df 4) | seeds d>0 | threshold | result |
|---|---|---|---|---|---|---|---|---|
| P1 | ARR macro-F1 | 0.318 | 0.718 | +0.400 | +0.311 .. +0.489 | 5/5 | d >= 0.10, CI lo > 0 | PASS |
| P2 | Spearman(score, theta) | 0.481 | 0.581 | +0.100 | +0.076 .. +0.123 | 5/5 | d >= 0.05, CI lo > 0 | PASS |
| P3 | oracle Jaccard (both-axis truth) | 0.368 | 0.380 | +0.012 | -0.039 .. +0.062 | 3/5 | d >= 0.03, CI lo > 0 | FAIL |

Per-seed d: P1 +0.512, +0.420, +0.360, +0.387, +0.323; P2 +0.085, +0.097, +0.110, +0.080, +0.126; P3 +0.040, -0.011, +0.061, -0.042, +0.010 (seeds 4101-4105). The CI is over 5 worlds and is descriptive only.

Reported without verdict (primary cell): label F1 differences avoidance +0.58 (CI +0.43..+0.73), resistance +0.39 (+0.15..+0.64), recovery +0.23 (+0.14..+0.32); S2 Spearman of adjusted understanding +0.079 (+0.042..+0.116; 0.617 to 0.696); gain captured -0.017 (-0.094..+0.061; 0.538 to 0.521); bleached precision +0.077 (-0.09..+0.25; 0.805 to 0.882); bleached recall +0.078 (-0.03..+0.18; 0.686 to 0.764).

## 3. Original C1-C7 (thresholds unchanged), same seeds

| criterion | threshold | CSV-only | extended, primary | extended, ablation r=0 |
|---|---|---|---|---|
| C1 mean macro-F1 | >= 0.70 | 0.318 FAIL | 0.718 pass | 0.407 FAIL |
| C1 F1 avoid / resist / recover | each >= 0.60 | 0.253 / 0.338 / 0.363 FAIL | 0.835 / 0.731 / **0.589** FAIL (recovery) | 0.291 / 0.783 / 0.148 FAIL |
| **C1 overall** | | **FAIL** | **FAIL** (recovery misses by 0.011) | FAIL |
| C2 min Spearman | >= 0.60 | 0.427 FAIL | 0.512 FAIL | 0.538 FAIL |
| C2 top-30% precision | >= 0.50 | 0.486 FAIL | 0.577 pass | |
| **C2 overall** | | **FAIL** | **FAIL** | FAIL |
| C3 Dirichlet Spearman / Jaccard | 0.90 / 0.70 | 0.974 / 0.833 pass | 0.982 / 0.872 pass | |
| C4 representation, naive, p95 | 5/5, >=4, 5 | pass | pass | |
| C4 min gain captured | >= 0.60 | 0.500 FAIL | 0.471 FAIL | 0.471 FAIL |
| C4 mean oracle Jaccard | >= 0.50 | 0.368 FAIL | 0.380 FAIL | 0.380 FAIL |
| C4 truly bleached in portfolio | <= 0.05 | 0.007 pass | 0.002 pass | |
| **C4 overall** | | **FAIL** | **FAIL** | FAIL |
| C5 bleached precision / recall | >= 0.60 | 0.805 / 0.686 pass | 0.882 / 0.764 pass | |
| C6 structured split-half | >= 0.40 | 0.504 pass | **0.398 FAIL** (just under) | 0.398 FAIL |
| C6 null: flag rates (A/R/Rec) | <= 0.10 | 0.014 / 0.035 / 0.000 pass | 0.000 / 0.007 / 0.007 pass | |
| C6 null bleached fraction | <= 0.05 | 0.003 pass | 0.003 pass | |
| C6 null split-half | <= 0.30 | 0.296 pass | 0.227 pass | |
| C7 pytest + disclaimers | | 70 passed | | |

So the original C1, C2, C4 are **still failed** with the extended fields in the primary cell. C1 comes within 0.011 of passing (recovery F1) and the macro-F1 clears 0.70. A new problem for the extended pipeline: C6 structured split-half Jaccard is 0.398 against 0.40 (CSV-only 0.504); this is a secondary-looking but pre-registered original criterion, so it is reported as a fail. (The C6 split-half value is identical across all cells because it is computed on fields that chips do not touch.)

## 4. Full 3x3 grid plus ablation (extended minus CSV-only)

P1/P2 are mean d with 95% CI. P3 is +0.012 [-0.039, +0.062] in every cell (portfolio does not use chips) and fails everywhere. "Orc J" = mean oracle Jaccard (0.380 everywhere); min Spearman and min gain are 0.51-0.55 and 0.471.

| r | w | P1 macro-F1 d [CI] | P2 Spearman d [CI] | F1 A / R / Rec | macro-F1 | C2 min Sp | avoid / resist / recover status | verdict |
|---|---|---|---|---|---|---|---|---|
| 0.2 | 0.00 | +0.393 [+0.341, +0.445] | +0.110 [+0.078, +0.143] | 0.744 / 0.801 / 0.588 | 0.711 | 0.533 | ADOPT / ADOPT / KEEP | V-C |
| 0.2 | 0.10 | +0.345 [+0.286, +0.403] | +0.110 [+0.086, +0.133] | 0.709 / 0.691 / 0.589 | 0.663 | 0.523 | ADOPT / ADOPT / KEEP | V-C |
| 0.2 | 0.20 | +0.257 [+0.170, +0.345] | +0.108 [+0.085, +0.130] | 0.656 / 0.530 / 0.540 | 0.575 | 0.513 | ADOPT / DROP / KEEP | V-C |
| 0.5 | 0.00 | +0.446 [+0.375, +0.516] | +0.105 [+0.072, +0.138] | 0.860 / 0.828 / 0.604 | 0.764 | 0.532 | ADOPT / ADOPT / ADOPT | V-C |
| **0.5** | **0.10** | **+0.400 [+0.311, +0.489]** | **+0.100 [+0.076, +0.123]** | 0.835 / 0.731 / 0.589 | 0.718 | 0.512 | ADOPT / ADOPT / KEEP | **V-C (primary)** |
| 0.5 | 0.20 | +0.300 [+0.209, +0.391] | +0.107 [+0.080, +0.135] | 0.817 / 0.535 / 0.501 | 0.618 | 0.510 | ADOPT / DROP / KEEP | V-C |
| 0.8 | 0.00 | +0.470 [+0.412, +0.528] | +0.110 [+0.073, +0.147] | 0.876 / 0.836 / 0.651 | 0.788 | 0.549 | ADOPT / ADOPT / ADOPT | V-C |
| 0.8 | 0.10 | +0.419 [+0.353, +0.485] | +0.105 [+0.083, +0.126] | 0.860 / 0.716 / 0.636 | 0.737 | 0.529 | ADOPT / ADOPT / ADOPT | V-C |
| 0.8 | 0.20 | +0.303 [+0.255, +0.351] | +0.110 [+0.086, +0.134] | 0.852 / 0.481 / 0.530 | 0.621 | 0.522 | ADOPT / KEEP / KEEP | V-C |
| 0 (ablation, no chips) | 0 | +0.089 [+0.025, +0.154] FAIL (mean < 0.10) | +0.108 [+0.075, +0.141] | 0.291 / 0.783 / 0.148 | 0.407 | 0.538 | DROP / ADOPT / DROP | V-C (1 of 3) |

Observations (descriptive, uncorrected for multiplicity):
- The ARR gain is almost entirely chip-driven: without chips P1 is +0.089 and avoidance and recovery rules are DROPped (avoidance +0.04, recovery -0.22 vs CSV-only). Resistance holds at r = 0 because the `assessment_mode` field and teacher-only share still carry signal.
- P2 is about +0.10 in every cell including r = 0, so the resilience-score gain comes from the non-chip fields (understanding and minutes on every AI session, more sessions per day), not from chips. The absolute composite still fails C2 (min Spearman 0.51-0.55).
- Wrong tags hurt resistance most: at w = 0.20 the resistance rule is DROPped (r 0.2 and 0.5) or demoted (r 0.8); no gain from raising r there. Resistance F1 falls with w (0.84 to 0.48 at r = 0.8); avoidance is robust to w (0.85-0.88 at r = 0.8). H4 is supported for w; its rate effect is modest above r = 0.2.
- Macro-F1 clears 0.70 only at w <= 0.10 with r >= 0.2 (r=0.2,w=0.1 is 0.663, so r >= 0.5 at w=0.10; r >= 0.2 at w = 0). Recovery F1 >= 0.60 only at w = 0 (r >= 0.5) or r = 0.8, w = 0.1.
- H3 not supported: portfolio overlap with the both-axis oracle does not improve (+0.012, 3/5 seeds), the gain-captured diagnostic is flat.

## 5. Null-seed (4199) false-positive rates, extended rules

| cell | avoidance | resistance | recovery | null bleached frac | null split-half |
|---|---|---|---|---|---|
| r0 w0 | 0.000 | 0.000 | 0.000 | 0.003 | 0.227 |
| 0.2 / 0 | 0.000 | 0.000 | 0.000 | 0.003 | 0.227 |
| 0.2 / 0.1 | 0.000 | 0.007 | 0.007 | 0.003 | 0.227 |
| 0.2 / 0.2 | 0.000 | 0.007 | 0.007 | 0.003 | 0.227 |
| 0.5 / 0 | 0.000 | 0.000 | 0.000 | 0.003 | 0.227 |
| **0.5 / 0.1 (primary)** | 0.000 | 0.007 | 0.007 | 0.003 | 0.227 |
| 0.5 / 0.2 | 0.000 | 0.000 | 0.000 | 0.003 | 0.227 |
| 0.8 / 0 | 0.000 | 0.000 | 0.021 | 0.003 | 0.227 |
| 0.8 / 0.1 | 0.000 | 0.007 | 0.021 | 0.003 | 0.227 |
| 0.8 / 0.2 | 0.000 | 0.021 | 0.007 | 0.003 | 0.227 |

All within the pre-registered limits (<= 0.05 primary, <= 0.10 any cell; bleached <= 0.05; split-half <= 0.30); no label was disqualified by 3c. Caveat: one null world of 144 classes means a rate of 0.007 is one class; the limit is checked on a single null draw.

## 6. Honest reading

1. **The gains are favourable by construction.** The same author wrote the generator and the rules. `tried_new_workflow` is exactly the generator's exploration event, `ai_free_by_design` is exactly the planted avoiders' AI-free blocks, tags are conditionally independent given the event, and errors are random swaps. The extended rules are near-optimal readers of this specific generator, so a large paired gain (+0.40 macro-F1) is close to what the design guarantees. It shows the rules can use the fields when they behave as modelled; it does not show real teachers or real classrooms would produce them.
2. **Everything is conditional on the assumed reporting model.** The result needs (primary cell) teachers who tick about half of true events (class propensity varies, higher-theta enthusiastic teachers tag more), with roughly 10% of event-linked tags wrong, who answer `assessment_mode` correctly 90% of the time when they answer, and who fill `concern_resolved` on about 80% of eligible sessions. P1 still passes down to r = 0.2 and w = 0.2, but the resistance rule needs w <= 0.10 to stay ADOPT/KEEP and the macro-F1 target (0.70) needs w <= 0.10 with r >= 0.5 (or w = 0, r >= 0.2). Chip noise that is structured rather than random (motivated ticking, misreading of the chip meaning, burden-driven non-use that correlates with the label) is not in the grid and could remove the gain. Burden from the added fields would lower r.
3. **What the result does not say.** It does not reach the original targets: C1 (recovery F1 0.589), C2 (min Spearman 0.51), C4 (gain 0.47, oracle Jaccard 0.38) fail, and C6 split-half is 0.398. The honest summary is "improves, below target", with the extra-structure caveat that the formal verdict rule gives V-C because the portfolio paired test fails.
4. **Where the improvement really comes from.** ARR gain: chips (r = 0 gives +0.09). Resilience-score gain: non-chip fields, and it is not enough to meet C2. Portfolio: no gain, and its understanding and minutes for single-source sessions come from effects we invented, so P3 is the least interpretable metric.
5. **Small sample.** 5 structured seeds and 1 null world; the CIs are over worlds and descriptive; only the primary cell is confirmatory; the other nine cells are uncorrected descriptive sensitivity.
6. **Not tested here:** the optional context-file runs (secondary, not run), real teacher accuracy, ethics and privacy review (docs/08 still applies).

## Figures (all labelled SYNTHETIC DATA)

- `results_v3/figures/fig1_paired_gain_by_reporting_rate.png`: P1 and P2 paired gains by chip rate for each wrong rate, with CIs and the ablation point.
- `results_v3/figures/fig2_arr_f1_csv_vs_extended.png`: per-label ARR F1, CSV-only vs extended (ablation, low, primary, high reporting).
- `results_v3/figures/fig3_null_flags.png`: null-seed flag rates for every grid cell against the 0.05 and 0.10 limits.

Nothing committed or pushed.
