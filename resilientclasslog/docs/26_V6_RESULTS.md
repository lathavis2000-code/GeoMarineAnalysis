# 26 V6 RESULTS (registered run, analysed once)

**SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning. Teacher impressions are not test scores. Association, not causation. The generator, the candidates and the baselines come from one author, so truth is partly shaped like the candidates (circular).**

Run: `cd resilientclasslog && PYTHONPATH=src python3 -m rcl.cli analyze --v6 --final --workers 4`, started 2026-12-02 about 02:19:40 UTC, finished 02:40 UTC, wall time 1163 s. One run, no restart, no resume from checkpoints (the container did not restart), no re-run. The `--final` guard (integrity freeze, 20b 15.7) passed ("integrity freeze verified: 34 src files, 20b, golden, page scripts, eval listing"). No threshold, seed, model, constant or pinned input was changed after the run began; I looked at nothing before the run finished. Raw outputs: `results_v6/final/` (`summary.json`, `breakdowns.csv`, `claims_*.csv.gz`, `lost_units.csv`, `rows_*`, `m3_*`).

## 1. Verdicts (as run, 20b section 8 applied unchanged)

Shown set U* = units meeting the frozen minimum-data rule (W 10, S8 15, R12 15 for ratings/intensity; V-USE needs W and S8 only; freshness 2 weeks). 5 structured worlds x 100 teachers, null world 7199 x 450 teachers. d = mean exact log score of the chosen model minus the best calibrated baseline on the same units (nats per unit; V-IMP per rating). CI = teacher-cluster bootstrap (world x teacher, 2000 resamples, seed 7200, 95%).

| target | h | chosen model (product label) | n units / teachers | d (95% CI) vs best baseline | best baseline | worlds with d>0 | verdict |
|---|---|---|---|---|---|---|---|
| V-USE (AI in lessons) | 4 | F6 ("simple recent-average forecast") | 1991 / 439 | 0.0000 (0.0000, 0.0000) | Trail6 | 0 of 5 (all exactly 0) | **KEEP-EXPERIMENTAL (baseline product)** |
| V-USE | 8 | F6 | 1898 / 415 | -0.0089 (-0.0335, +0.0164) | Persist3 | 3 of 5 | **DROP-FORECAST** |
| V-IMP (how it seemed) | 4 | M2b on M1 ("recent weeks, carried forward") | 1760 / 421 | +0.0048 (+0.0035, +0.0061) | AllMean | 5 of 5 | **KEEP-EXPERIMENTAL** |
| V-IMP | 8 | M2b on M1 | 1688 / 396 | +0.0050 (+0.0038, +0.0064) | AllMean | 5 of 5 | **KEEP-EXPERIMENTAL** |
| V-HEAVY (most of the lesson) | 4 | F6 | 1775 / 421 | 0.0000 (0.0000, 0.0000) | Trail6 | 0 of 5 | **DROP-FORECAST** |
| V-HEAVY | 8 | F6 | 1696 / 400 | 0.0000 (0.0000, 0.0000) | Trail6 | 0 of 5 | **DROP-FORECAST** (also h = 4 is DROP) |
| V-USE-C, V-IMP-C (cells) | | not implemented | | | | | **DROP by default (20b section 3), never shown** |

Criteria behind each verdict (pass = yes):

| target h | S1 (d>=+0.02, LB>0, 4/5 worlds) | S2 (d>=0, LB>=-0.01, 4/5 worlds >=-0.01) | K1 (cov80 pooled .73-.87, cov95 .91-.985, every world cov80 .68-.92, both marginals for V-IMP) | R1 (ECE<=.05, slope .8-1.2) | U1 (>=250 units, >=100 teachers) | NF1 (null d>=-0.01, LB>=-0.02) | NF2 (null coverage in K1 bands) |
|---|---|---|---|---|---|---|---|
| V-USE 4 | no (d = 0, tautology, A5) | yes | yes: cov80 .757, cov95 .932, worlds .701-.804 | no: ECE .054, slope .82 | yes | yes: null d 0.000 | yes: null cov80 .846, cov95 .975 |
| V-USE 8 | no | no: LB -0.034, worlds with d >= -0.01: 3 of 5 | no: world 7103 cov80 .627 (< .68); pooled cov80 .736 | no: ECE .097, slope .75 | yes | yes: null d 0.000 | no: null cov80 .928 (> .87), cov95 .991 (> .985) |
| V-IMP 4 | no: d .0048 < .02 | yes | yes: cov80 .815 (helped) / .808 (in the way), cov95 .957 / .958, worlds .790-.849 | yes: ECE .022, slope .89 | yes | yes: null d +0.0026 (LB +0.0016) | yes: null cov80 .798 / .811, cov95 .951 / .960 |
| V-IMP 8 | no: d .0050 < .02 | yes | yes: cov80 .802 / .797, cov95 .949 / .953, worlds .758-.823 | yes: ECE .027, slope .88 | yes | yes: null d +0.0023 | yes: null cov80 .791 / .809, cov95 .940 / .956 |
| V-HEAVY 4 | no (d = 0) | yes | yes: cov80 .797, cov95 .947, worlds .761-.833 | no: ECE .061, slope .30 | yes | **no: null d -0.104 (LB -0.125) vs AllMean** | yes: null cov80 .799, cov95 .947 |
| V-HEAVY 8 | no | yes | yes: cov80 .787, cov95 .949, worlds .773-.804 | no: ECE .083, slope .26 | yes | **no: null d -0.037 (LB -0.062)** | yes: null cov80 .816, cov95 .960 |

Why each result is what it is, in plain words:
- **V-USE h = 4: KEEP-EXPERIMENTAL (baseline product).** F6 is Trail6's point forecast with its own dispersion cap, so d = 0 to the last digit in every world (A5, stated in advance). S1 and therefore ADOPT cannot be met. Every remaining testable criterion passes: the observed-outcome band is honest (pooled 80% coverage .757, inside .73-.87, lowest world .701), the null world is quiet (null d 0.000, null coverage .846 / .975), size is ample. R1 fails (ECE .054 vs .05) but R1 is only needed for ADOPT. The verdict says the band is honest, it does not say anything was learned.
- **V-USE h = 8: DROP-FORECAST.** In the null world the 8-week band is too wide (cov80 .928, cov95 .991), NF2 fails; K1 fails because world 7103 has cov80 .627; and the product is not non-inferior to the best baseline (Persist3 is best at h = 8 on these units; d -0.009, LB -0.034, 3 of 5 worlds fine). Also h = 8 may be shown only if h = 4 is at least as good (true here), but its own verdict is DROP.
- **V-IMP h = 4 and 8: KEEP-EXPERIMENTAL.** The chosen M2b (M1 with reference share, no school aggregate in the app) is better than the best baseline (AllMean) by +0.005 nats per rating in all 5 worlds with a CI far above 0 (LB +0.0035 and +0.0038) but only a quarter of the +0.02 margin needed for ADOPT (S1 fails). Calibration is good on both marginals, reliability passes (ECE .022 / .027, slope .89 / .88), the null world shows no harm (null d slightly positive) and honest null coverage. Against the weaker baselines the gain is larger (h = 4: +0.022 vs Trail6, +0.039 vs Persist3, +0.076 vs LinTrend12) but the verdict uses the best one.
- **V-HEAVY h = 4 and 8: DROP-FORECAST.** F6 passes S2, K1 and U1 (d = 0 by construction, coverage honest) but fails NF1: in the null world (no trend, stable per-teacher level) AllMean beats the flat 6-week average by 0.104 nats (h = 4) and 0.037 (h = 8), because heavy-use answers are sparse and a six-week window is noisy where nothing changes. Reliability slope .30 / .26 is also far from 1 (predictions are too spread out relative to what is observed), so ADOPT would have failed anyway.

Pooled coverage of the other candidates, descriptive: for V-USE M1 .725, M2a .729, M2b .728 (all below the K1 floor .73 at h = 4 and worse than F6 by d -0.055 to -0.068, upper bounds well below 0: the dev-selection winner among the A4 members still loses to the flat average on the registered seeds); V-HEAVY M1 d -0.041 (h = 4), -0.099 (h = 8); V-IMP M1 -0.0006, M2a -0.0018, M3 -0.0029 against AllMean, i.e. the M3 ordinal ensemble, M2a and M1 are all slightly worse than the product M2b; M3 is not selected and not in the app.

## 2. Log-score gains by baseline, calibration, CRPS, MAE (chosen model, shown units; CIs are teacher-cluster)

| target h | d vs AllMean | d vs Trail6 | d vs Persist3 | d vs LinTrend12 | CRPS (model / Trail6 / AllMean) | MAE of observed share (model / Trail6 / AllMean) | MAE vs latent truth | 80% band width |
|---|---|---|---|---|---|---|---|---|
| V-USE 4 | +0.698 | 0.000 | +0.094 | +0.225 | .0738 / .0738 / .1287 | .103 / .103 / .173 | .079 | .30 |
| V-USE 8 | +0.602 | 0.000 | -0.009 (best baseline) | +0.368 | .0913 / .0913 / .1550 | .126 / .126 / .210 | .111 | .35 |
| V-IMP 4 | +0.0048 (best baseline; LB +0.0035) | +0.0217 | +0.0392 | +0.0763 | .0902 / .1012 / .0919 | .131 / .144 / .133 | .063 | .42 |
| V-IMP 8 | +0.0050 (LB +0.0038) | +0.0195 | +0.0330 | +0.0989 | .0820 / .0934 / .0846 | .117 / .131 / .119 | .064 | .37 |
| V-HEAVY 4 | +0.100 | 0.000 | +0.109 | +0.565 | .0994 / .0994 / .1072 | .142 / .142 / .149 | .084 | .43 |
| V-HEAVY 8 | +0.203 | 0.000 | +0.071 | +1.259 | .0988 / .0988 / .1180 | .136 / .136 / .157 | .095 | .42 |

(For V-USE and V-HEAVY the large gains over AllMean and LinTrend12 show that a flat recent average beats the long-history mean and the trend line in this generator, not that anything was learned: the comparison that counts is against the best baseline, which is Trail6 itself.)

Calibration (observed-outcome coverage, randomised PIT) and reliability are in the table of section 1; figures: `docs/fig26/fig2_reliability.png` (five equal-count bins, h = 4), `docs/fig26/fig3_coverage.png` (per world and null-world coverage against the K1 band), `docs/fig26/fig1_skill.png` (d with CI and per-world dots). All three carry the SYNTHETIC DATA banner.

## 3. Null world 7199 (450 teachers, no trend, no effect) and claims

- Forecast criteria: see the NF1 / NF2 columns above. Shown fraction in the null world: V-USE 1827 of its units at h = 4 (the rule is a coverage floor, NF3 reported only).
- Claims (20b section 7, unit = teacher at origin 32; pass needs rate <= 0.05, Clopper-Pearson one-sided upper bound <= 0.08, eligible >= 200):

| claim | eligible null teachers (o = 32) | false claims | rate | CP upper | null test | structured: issued / eligible | precision (needs >= .85) | enabled |
|---|---|---|---|---|---|---|---|---|
| V-USE trend | 340 | 0 | 0.000 | .0088 | pass | 0 / 1164 | n/a | **no** |
| V-IMP trend | 333 | 0 | 0.000 | .0090 | pass | 1 / 1088 | 0.0 (1 claim) | **no** |
| V-IMP level | 333 | 13 | 0.039 | .0614 | pass | 394 / 1088 | 0.967 | **no** |
| V-IMP dose | 227 | 0 | 0.000 | .0131 | pass | 16 / 634 | 0.938 (needs .80) | **no** |
| V-HEAVY trend | 334 | 1 | 0.003 | .0141 | pass | 2 / 1090 | 1.0 (2 claims) | **no** |

Level and dose claims pass the null test and the precision test, but a claim type is enabled only if the same target at h = 4 is ADOPT (20b section 8). No target is ADOPT, so **CLAIMS_ENABLED is false for every claim type** (V-USE trend, V-IMP level, V-IMP dose). Null claims counts by origin (issued / n): V-IMP level 14/357 (o 24), 11/339 (28), 13/333 (32); V-IMP dose 1/146, 0/192, 0/227; V-HEAVY trend 0, 0, 1; all other trend claims 0.

## 4. Minimum-data rule as frozen and applied

Frozen (20b 15.6): V-USE W 10, S8 15; V-IMP and V-HEAVY W 10, S8 15, R12 15; freshness 2 weeks; same at h = 4 and 8. Applied unchanged. Units lost to dropout or an empty block are in `lost_units.csv` (for example V-IMP h = 4 at origin 16: 29 lost, 772 shown; h = 8 loses 27 to 57 per origin). The rule excludes only few units here (V-IMP h = 4: 211 below the rule of 1971 evaluable; below-rule units score d +0.034 against the best baseline, better than shown units, i.e. no sign that the rule protects against bad forecasts in this generator; V-HEAVY h = 4 below-rule d -0.035; V-USE: 0 units below the rule, because every unit already has more than 15 lessons in 8 weeks). The V-USE and V-HEAVY rules were feasible only because d = 0 satisfies d >= 0 (20b 15.6); they are a coverage floor, not a skill threshold. Synthetic teachers log more regularly than real teachers, so for real use these are lower bounds and must be re-derived in a pilot.

## 5. Descriptive breakdowns (no verdict role; `breakdowns.csv`)

- By usage family (S-curve, S-curve plus shock, double-bump, flat), V-IMP: d +0.004 to +0.007 in every family at both horizons, all CIs above 0 (flat +0.0039 [0.0010, 0.0071] at h = 4); weakest coverage in unrecorded-shock teachers (.764 at 80%). V-USE h = 4: d 0 everywhere; 80% coverage .728 (double-bump), .734 (S-curve with shock), .764 (S-curve), .796 (flat): bands are a little narrow when the curve bends, as expected for a flat average. V-USE h = 8: d negative in every non-flat family (-0.008 to -0.029, CIs span 0), flat family .860 coverage (too wide).
- By dose family V-USE h = 4: coverage .679 (mild_harm, 212 units) to .773 (hill). By shock: recorded .748, unrecorded .758, none .761. Dropped teachers: V-USE h = 8 d -0.071 [-0.154, +0.002] (survivor bias runs the expected way), V-IMP unaffected (+0.004).
- By origin V-IMP h = 4: d falls from +0.0088 (o 16) to +0.0017 (o 28, CI includes 0) and +0.0023 (o 32): the advantage over the long-history mean shrinks as the history grows (the baseline AllMean gets better with data).
- Pooling (M2a minus M1, all units): V-USE +0.012 (h = 4) and +0.019 (h = 8) (CIs above 0, but both are beaten by F6, which was selected); V-IMP -0.002 and -0.003; V-HEAVY -0.006 and -0.004. M2b school pooling cannot be shown in the app (no external aggregate), so M2b runs as M1 there; this port is parity-tested.

## 6. Comparison with the planner's expectations (20b section 12, written before any code)

| expectation | outcome |
|---|---|
| V-USE d about 0 to +0.02; P(at least KEEP) .70 at h = 4, .55 at h = 8; ADOPT .15 | d = 0 exactly (A5 made it so); KEEP (baseline product) at h = 4 as hoped, but only as a baseline product; DROP at h = 8; ADOPT impossible |
| V-IMP d +0.01 to +0.03; KEEP .65 / .50; ADOPT .30 | d = +0.005 (below the range); KEEP at both horizons (as likely); no ADOPT |
| V-HEAVY KEEP .45 | DROP at both horizons (null no-harm failed, also reliability) |
| Cell-level targets KEEP .30 | not implemented, DROP by default |
| M3 beats M1 on dev for V-IMP .35; M2a beats M1 .25; M2b selected .20 | M3 and M2a lose to M1 on the registered seeds for V-IMP; M2b was selected on dev and wins by +0.005 against the best baseline |
| Claim types enabled: trend .35, level .30, dose .15 | none enabled (needs ADOPT; null and precision tests of level and dose passed) |
| Rule feasible for V-USE h = 4 .90; V-IMP h = 4 .75; h = 8 .65 / .50 | feasible everywhere after A5 (V-USE and V-HEAVY only because d = 0 is allowed) |
| All targets DROP about .10; nothing ADOPT about .45; V-IMP DROP at both horizons about .30 | nothing ADOPT (happened); not all DROP; V-IMP not DROP |

Surprises: (1) the +0.02 margin was not close for the effect target, the model that learns a teacher's level gains only +0.005 over a long-history mean; (2) the dev-selected A4/M-style V-USE models lose clearly to the flat 6-week average on the registered seeds, as on dev; (3) V-HEAVY fails the null, not on calibration but on no-harm, a consequence of A5's baseline product, which is a poor forecast for sparse answers in a stable world; (4) V-USE h = 8 fails in the null world on band width.

## 7. What the app shows, per target (binding 20b section 14, with the app's one-verdict-per-target setting)

The app holds one verdict per target for both horizons and the gate requires both (22b). Registered verdicts differ by horizon for V-USE (h = 4 KEEP, h = 8 DROP); per 22b the weaker is entered. Registered in the page: `use: "DROP-FORECAST"`, `imp: "KEEP-EXPERIMENTAL"`, `heavy: "DROP-FORECAST"`; all `CLAIMS_ENABLED` false.

- **Real data, Forecast screen:** AI use (V-USE) is shown as history only ("No forecast. Logged data only."), although the registered h = 4 verdict was KEEP-EXPERIMENTAL (baseline product): the page cannot show only the 4-week block. This is a design limit, flagged for the lead (an h = 4-only display of "simple recent-average forecast" would need a page change, which is outside this task). "How it may seem" (V-IMP) shows Logged plus Next 4 weeks and Next 8 weeks as stacked Helped / Same / Got in the way, with an "Experimental" tag, "Impressions, not test scores", no arrow, no level or dose words, once the frozen gate passes (10 weeks, 15 lessons in 8 weeks, 15 ratings in 12 weeks, a lesson this or last week); until then progress bars. Heavy use has no screen.
- **Demo (synthetic sandbox):** the full visual is drawn for both charts (flat "Recent average" line, "Likely range", Logged line; ratings rows) with the red SYNTHETIC ribbon and the tag "Illustration, model not validated" (weaker verdict of the page, DROP), headline "If recent weeks continue".
- Screenshots of these states (real rich data, thin, partial, demo; 390 and 1280 px, light and dark) were produced and opened; one-block edit; see section 9.

## 8. Honest reading

- The generator is ours. The usage curve families, the teacher and class effects, the observation layer and the dropout were written by the same author as the candidates; stable class and teacher effects make impressions easier to forecast than in real life (partly circular). A good V-IMP result here says nothing about real classrooms.
- **A flat recent average has d = 0 by construction.** F6 is Trail6; the verdict "KEEP-EXPERIMENTAL (baseline product)" for V-USE h = 4 shows that its band is honest (about 80% of observed 4-week shares fall in the 80% band, null world quiet), and it is not evidence of skill. It must be described as "simple recent-average forecast", never as a model or AI.
- The V-IMP gain (+0.005 nats per rating over a long-history mean) is statistically clear in this synthetic world (5 of 5 worlds, CI above 0) and practically tiny; the app shows it with an Experimental tag. It forecasts what teachers will log (impressions), not student learning.
- Association, not causation. Dose is independent of class effects in the generator, which flatters dose claims (stated caveat); no claim type is enabled anyway.
- Survivor bias (only teachers still logging get a forecast), unrecorded policy shocks (coverage .764 for V-IMP h = 4), and calibration transfer from three dev worlds to five registered worlds (K1 held for V-USE h = 4 and V-IMP, failed for V-USE h = 8).
- A pilot with real teachers must confirm: (a) whether the observed 80% band keeps about 80% coverage on real logs, which are sparser and less regular; (b) the minimum-data rule (re-derive W, S8, R12 from real data); (c) whether anything beats a flat recent average for usage and a long-history mean for impressions; (d) that the impression forecast carries no causal meaning, and what teachers do with it; (e) heavy-use answers, which here fail the null and are not forecast.

## 9. Integrity record, app consequence, tests

- sha256 before and after the run (identical, checked): all 34 `src/rcl/*.py` as in docs/25 section 5 (for example `cli.py` 2c4791af...0dad7 is `2c4791af0277a75cc4b306607c97f3a72aa892aba5c19b31d3b0b7ef256d1a87`, `forecast_v6.py` 0d09a3ec..., `evaluate_v6.py` f033d37b..., `synth_v5.py` c14872f4...); `docs/20b_V6_PREREGISTRATION.md` 2803ceed...; `tests/golden_v6/golden_v6.json` 91423e22...; `results_v6/dev/selection.json` abc35b73...; `mindata_rule.json` cb1606c1...; `freeze.json` 1197ab32...; v5 frozen files unchanged (summary `v5_files_unchanged: true`); page scripts `rcl6-constants` 23e9c4ab..., `rclfore6-src` 3f38db4f..., `rclviz` 739677c9... unchanged (the freeze file regenerated byte-identically).
- Page edit (Part D): one line in `<script id="rcl6-registered">` of `starter/ai_class_log_v6_proposed.html`: `VERDICT: { use: "DROP-FORECAST", imp: "KEEP-EXPERIMENTAL", heavy: "DROP-FORECAST" }`; `CLAIMS_ENABLED` unchanged (all false). The freeze exempts that block, so the freeze file needs no update.
- Test suites after the edit: `parity_v6` all agree, all mutants caught; `adv_v6_app_logic` 215 passed, 0 failed; `ui_v6_words` 905, `ui_v6_marks` 21098, `ui_v6_colour` 2064, `ui_v6_behaviour` 261, `shots_forecast_v6` 48: 0 failures. **Two suites fail, both because they assume the unregistered default** (not edited, as instructed): `e2e_forecast_v6` section 6 (3 checks: "registered block edit applied", "only one line inside the registered block differs", "real data draws the forecast after the one-block edit": the test looks for the old text `use: null, imp: null, heavy: null` to replace; the actual page state is the intended outcome: chart B draws with the Experimental tag, chart A history only), and `fix_v6_checks` 23-10 (1 of 67: "without #rcltest the hook and the constants cannot enable a forecast" expects no forecast at all on the page default; with the registered V-IMP KEEP the ratings chart draws a forecast legitimately; the check confirmed that the verdict stays frozen and unchanged by the hook). `adv_v6_python` and pytest were not re-run (no Python or src changed).
- Figures: `docs/fig26/fig1_skill.png`, `fig2_reliability.png`, `fig3_coverage.png`.
