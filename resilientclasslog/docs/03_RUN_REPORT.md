# 03 RUN REPORT

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.

Runner role: ran the pipeline as built. No code, test or threshold was changed. Failures are reported as they came out.

## 1. Commands and runtimes

| command (cwd `resilientclasslog/`) | result | wall time |
|---|---|---|
| `PYTHONPATH=src timeout 1500 python3 -m rcl.cli all` | exit 0; regenerated 5 structured + 1 null dataset into `data/`, analysed all, wrote `results/` | 47.7 s (real) |
| `PYTHONPATH=src python3 -m pytest -q` | `20 passed in 5.14s` | 5.7 s (real) |

Defaults used (seeds 11 22 33 44 55, null seed 99, 140 classrooms, 36 weeks, 1000 Dirichlet draws). Stdout log was captured to the scratchpad. First attempt without `PYTHONPATH=src` printed `ModuleNotFoundError: No module named 'rcl'` (a `--help` probe only, not the real run).

Warnings/errors in the run log: none (no Traceback, no warning lines). The only stdout was the disclaimer, the criteria PASS/FAIL list and `generated 5 structured + 1 null dataset(s) in data`.
Oddity: `git status` shows only `results/` untracked; `data/` regenerated without showing changes (deterministic or ignored; not investigated).

## 2. Criteria summary (verbatim from the run)

```
FAIL C1 mean ARR macro F1: 0.6270645433397724 (need >=0.70)
PASS C1 mean F1 avoidance: 0.6381677345585621 (need >=0.60)
PASS C1 mean F1 resistance: 0.7214622153209109 (need >=0.60)
FAIL C1 mean F1 recovery: 0.521563680139844 (need >=0.60)
FAIL C2 min Spearman(score, theta): 0.26934901926483135 (need >=0.60)
PASS C2 mean top30 precision: 0.5047619047619047 (need >=0.50)
PASS C3 median Dirichlet Spearman: 0.9849336336402006 (need >=0.90)
PASS C3 median Dirichlet top30 Jaccard: 0.8666666666666667 (need >=0.70)
PASS C4 representation satisfied all seeds: True (need True)
PASS C4 min gain captured: 0.7852472050347452 (need >=0.60)
FAIL C4 seeds beating naive time-only: 3 (need >=4)
PASS C4 seeds above random p95: 5 (need =5)
PASS C4 mean Jaccard with oracle: 0.6388874352625025 (need >=0.50)
PASS C4 mean frac truly bleached in portfolio: 0.0 (need <=0.05)
PASS C5 mean bleached precision: 0.9478174603174603 (need >=0.60)
PASS C5 mean bleached recall: 0.6259560439560439 (need >=0.60)
PASS C6 structured split-half Jaccard: 0.4017225752884667 (need >=0.40)
PASS C6 [null_seed_99] null ARR flag rate avoidance: 0.03571428571428571 (need <=0.10)
PASS C6 [null_seed_99] null ARR flag rate resistance: 0.0 (need <=0.10)
PASS C6 [null_seed_99] null ARR flag rate recovery: 0.0 (need <=0.10)
PASS C6 [null_seed_99] null flagged bleached frac: 0.00510204081632653 (need <=0.05)
PASS C6 [null_seed_99] null split-half Jaccard: 0.1919191919191919 (need <=0.30)
```

Verdict by criterion: C1 FAIL (macro-F1 and recovery F1), C2 FAIL (min Spearman; precision passes), C3 PASS, C4 FAIL (naive time-only comparison only; all else passes), C5 PASS (on the average; recall under 0.60 in 2 individual seeds), C6 PASS (structured split-half passes at a 0.0017 margin), C7 pytest PASS (20 passed); disclaimer grep over results/data json/md/txt found no file missing "SYNTHETIC" (csv files and PNG footers not machine-checked by the runner).

## 3. Per-seed numbers

### C1 ARR recovery (F1; precision / recall in brackets)

| seed | avoidance | resistance | recovery | macro-F1 (need 0.70) | avoidance restricted to non-ban truth |
|---|---|---|---|---|---|
| 11 | 0.588 (P 1.00 / R 0.42) | 0.844 (P 0.96 / R 0.75) | 0.556 (P 1.00 / R 0.38) | 0.663 FAIL | F1 0.938 |
| 22 | 0.353 (P 0.75 / R 0.23) | 0.600 (P 1.00 / R 0.43) | 0.471 (P 1.00 / R 0.31) | 0.475 FAIL | F1 0.480 |
| 33 | 0.769 (P 0.87 / R 0.69) | 0.783 (P 1.00 / R 0.64) | 0.611 (P 1.00 / R 0.44) | 0.721 pass | F1 0.800 |
| 44 | 0.644 (P 0.90 / R 0.50) | 0.667 (P 1.00 / R 0.50) | 0.483 (P 1.00 / R 0.32) | 0.598 FAIL | F1 0.776 |
| 55 | 0.836 (P 1.00 / R 0.72) | 0.714 (P 1.00 / R 0.56) | 0.488 (P 1.00 / R 0.32) | 0.679 FAIL | F1 0.885 |
| mean | 0.638 | 0.721 | 0.522 | 0.627 | |

Pattern: precision is ~0.75-1.0 everywhere; recall is the problem (recovery recall 0.31-0.44, resistance 0.43-0.75, avoidance 0.23-0.72). Rules are conservative.

### ARR counts (classrooms of 140; multi-label rows shown as combined)

| seed | none | avoidance | resistance | recovery | combos |
|---|---|---|---|---|---|
| 11 | 86 | 13 | 24 | 13 | resistance+recovery 2; avoidance+resistance 2 |
| 22 | 111 | 8 | 13 | 6 | resistance+recovery 2 |
| 33 | 94 | 18 | 14 | 8 | avoidance+resistance 3; avoidance+recovery 2; resistance+recovery 1 |
| 44 | 104 | 17 | 9 | 5 | avoidance+resistance 3; resistance+recovery 1; avoidance+recovery 1 |
| 55 | 98 | 18 | 11 | 7 | avoidance+resistance 3; avoidance+recovery 2; resistance+recovery 1 |
| null 99 | 135 | 5 | 0 | 0 | none |

Predicted-flag rates (avoidance / resistance / recovery): 11: .107/.200/.107; 22: .057/.107/.057; 33: .164/.129/.079; 44: .150/.093/.050; 55: .164/.107/.071.

### C2 Resilience score vs latent theta

| seed | Spearman(score, theta) (need >=0.60 each) | top-30% precision (need mean >=0.50) |
|---|---|---|
| 11 | 0.405 FAIL | 0.405 |
| 22 | 0.416 FAIL | 0.548 |
| 33 | 0.428 FAIL | 0.571 |
| 44 | 0.269 FAIL | 0.429 |
| 55 | 0.472 FAIL | 0.571 |
| mean / min | min 0.269 | mean 0.505 pass (margin 0.005) |
| null 99 (informational, not a C6 test) | 0.287 | 0.452 |

Spearman fails in all 5 seeds.

### C3 Sensitivity (1000 Dirichlet draws, concentration 50)

| seed | median Spearman | p05 Spearman | median top-30% Jaccard | p05 Jaccard | robust top30 / top30 size |
|---|---|---|---|---|---|
| 11 | 0.988 | 0.952 | 0.867 | 0.680 | 35/42 |
| 22 | 0.985 | 0.937 | 0.826 | 0.647 | 32/42 |
| 33 | 0.985 | 0.943 | 0.867 | 0.750 | 37/42 |
| 44 | 0.981 | 0.918 | 0.867 | 0.714 | 35/42 |
| 55 | 0.982 | 0.930 | 0.867 | 0.647 | 35/42 |
| null 99 | 0.982 | 0.924 | 0.826 | 0.680 | 32/42 |

Aggregate median Spearman 0.985, Jaccard 0.867: PASS. Leave-one-out, +/-50% and half-life tables are in `sensitivity_variants.csv` and `sensitivity_halflife.csv` per seed (not summarised here).

### C4 Portfolio (K = 59 of 196 cells; representation satisfied in all 5 seeds, every stratum covered, subject min 5 / grade min 8 met)

Mean true ROI of selected cells (oracle in last column); gain captured = pipeline / oracle.

| seed | pipeline | pipeline no-constraint | naive time-only | time-only constrained | understanding-only | random pool mean (p95) | random constrained mean (p95) | oracle | gain captured (need >=0.60) | Jaccard w/ oracle | frac truly bleached |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 11 | 0.871 | 0.883 | 0.878 | 0.813 | 0.807 | 0.150 (0.287) | 0.151 (0.279) | 1.013 | 0.860 | 0.616 | 0 |
| 22 | 0.799 | 0.786 | 0.806 | 0.753 | 0.721 | 0.200 (0.328) | 0.188 (0.312) | 1.017 | 0.785 | 0.494 | 0 |
| 33 | 0.959 | 0.993 | 0.910 | 0.916 | 0.791 | 0.201 (0.336) | 0.201 (0.334) | 1.023 | 0.938 | 0.710 | 0 |
| 44 | 0.954 | 0.954 | 0.891 | 0.918 | 0.760 | 0.189 (0.339) | 0.184 (0.316) | 0.988 | 0.965 | 0.735 | 0 |
| 55 | 0.891 | 0.919 | 0.871 | 0.815 | 0.750 | 0.167 (0.295) | 0.169 (0.293) | 0.994 | 0.896 | 0.639 | 0 |

- Pipeline vs naive time-only (true ROI difference, gain scale): seed 11 -0.0069 (loses), 22 -0.0071 (loses), 33 +0.0481, 44 +0.0630, 55 +0.0200. Beats naive in 3 of 5 (need 4): FAIL. The two losses are tiny; the wins are also small except 44.
- Pipeline above random p95 in 5 of 5 (margins +0.573, +0.457, +0.602, +0.627, +0.601 in the criteria rows).
- Mean Jaccard with oracle 0.639 (need 0.50). Naive time-only is a strong baseline here, as the design anticipated.
- Naive time-only had 1 truly bleached cell (1.7%) in seeds 22 and, for time-only constrained, in seeds 11 and 22; understanding-only 1.7% in seed 33. Pipeline 0 in all seeds.
- Observed (not true) mean understanding change of portfolios, pipeline / naive: seed 11 0.405/0.246, 22 0.327/0.160, 33 0.411/0.325, 44 0.401/0.228, 55 0.347/0.198.
- Cells: eligible 144/119/164/159/162 (seeds 11/22/33/44/55); portfolio reached K=59 in every seed.

### C5 Bleached zone (testable cells = >=5 AI entries)

| seed | flagged | testable | true bleached (testable) | precision | recall | flagged frac of 196 cells |
|---|---|---|---|---|---|---|
| 11 | 12 | 156 | 25 | 1.000 | 0.480 FAIL | 0.061 |
| 22 | 21 | 140 | 28 | 0.857 | 0.643 | 0.107 |
| 33 | 21 | 185 | 28 | 1.000 | 0.750 | 0.107 |
| 44 | 16 | 175 | 26 | 0.938 | 0.577 FAIL | 0.082 |
| 55 | 18 | 180 | 25 | 0.944 | 0.680 | 0.092 |
| mean | | | | 0.948 pass | 0.626 pass (margin 0.026) | |

Recall over all true bleached cells (incl. untestable): 0.414, 0.581, 0.700, 0.536, 0.607. The recall criterion passes only on the mean; two seeds are individually below 0.60. Flagged lists are in `bleached_pd_list.csv`.

### C6 Null (seed 99) and split-half

| quantity | null 99 | threshold |
|---|---|---|
| ARR flag rate avoidance | 0.036 (5 classrooms) | <=0.10 pass |
| ARR flag rate resistance / recovery | 0.000 / 0.000 | <=0.10 pass |
| flagged bleached cells | 1 of 196 = 0.0051 | <=0.05 pass |
| split-half Jaccard | 0.192 | <=0.30 pass |
| null portfolio est. mean understanding change (pipeline / naive) | 0.027 / -0.142 | informational |

Structured split-half Jaccard: seed 11 0.372, 22 0.230, 33 0.475, 44 0.457, 55 0.475; mean 0.402 vs need >=0.40 (passes by 0.002; seeds 11 and 22 individually below 0.40). Null: 5 avoidance false positives with no truth archetypes; this is an invented-structure signal at a low rate, within threshold. Null Spearman(score, theta)=0.287 is not a null test (theta still drives understanding).

## 4. Figures (per dataset, 6 datasets, in `results/<dataset>/figures/`)

`baselines.png`, `portfolio_heatmap.png`, `quadrant_bleached.png`, `resilience_ranking.png`, `sensitivity.png` (30 PNGs total, seed_11 sizes 56-81 KB). The runner did not open/inspect the images; disclaimer footer in PNGs not verified by the runner.

Other outputs per dataset: `arr_classification.csv`, `resilience_scores.csv`, `sensitivity_halflife.csv`, `sensitivity_variants.csv`, `top30_frequency.csv`, `practice_portfolio.csv`, `bleached_pd_list.csv`, `baseline_masks.csv`, `criteria_seed.csv`, `metrics.json`; aggregate `results/criteria_summary.csv` and `.json`.

## 5. Failures and oddities (no fixes attempted)

1. C1 FAIL: macro-F1 0.627 < 0.70 (only seed 33 reaches 0.70); recovery F1 0.522 < 0.60. Cause visible in the numbers: high precision (nearly 1.0), low recall, i.e. rules too strict or classrooms lack evidence (no logged episode, fewer than 4 foundational/assessment entries, ban-district avoiders by design). Avoidance F1 when restricting truth to non-ban classrooms is 0.48-0.94.
2. C2 FAIL: Spearman(score, theta) 0.27-0.47 in every seed, all below 0.60. Top-30% precision mean passes by 0.005.
3. C4 FAIL: pipeline beats naive time-only in 3 of 5 seeds (11 and 22 lose by about 0.007); every other C4 check passes.
4. C5 passes on the mean only; seeds 11 (0.48) and 44 (0.577) have recall < 0.60.
5. C6 structured split-half passes by 0.002 on the mean; seeds 11 and 22 are below 0.40.
6. Null: 5 spurious avoidance flags (3.6%) and 1 bleached flag in the null dataset.
7. No runtime errors or warnings. Thresholds, code and tests untouched. Nothing committed or pushed; no background processes left.
