# 15b V5 TEST REPORT (independent tester)

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.

Scope: Python reference, JS app (`starter/ai_class_log_v5_proposed.html`), UX. Nothing in `src/`, `starter/`, existing tests or docs 13-15 was edited. Registered seeds 6101-6105 / 6199 and `--final` were NOT run. All probes used own seeds 6501-6503, 6599 (and dev 6001-6003 for loader files). **Probe numbers below are not evidence for the registered verdicts** (20 teachers, B = 100, c = 1.0 unless stated).

New files: `tests/adv_v5_python.py`; `app_tests/adv_v5_{lib,fixtures,ref,loadcsv}.py|mjs`, `adv_v5_parity.mjs`, `adv_v5_app_perf.mjs`, `adv_v5_app_data.mjs`, `adv_v5_app_ux.mjs`, `adv_v5_app_ux2.mjs`, `adv_v5_cases/`, `shots_adv_v5/`.
Run: `PYTHONPATH=src python -m pytest tests/adv_v5_python.py`; `PYTHONPATH=src python app_tests/adv_v5_fixtures.py; python app_tests/adv_v5_ref.py`; then `node app_tests/adv_v5_*.mjs`.

## 1. Results at a glance
- Existing suite: 112 passed. Existing `parity_v5.mjs` PASS (316,567 checks), `parity.mjs` 0 failures, `e2e_v5.mjs` and `e2e_resilience.mjs` ALL PASSED.
- `tests/adv_v5_python.py`: 69 tests, 62 pass, **7 fail (all are defects D4/D7 below, kept failing, not loosened)**.
- `adv_v5_parity.mjs` (my 19 NEW tables): PASS, 133,889 checks; worst errors equal the documented classes (usage MAP 1.4e-3, usage ensemble 1.1e-2, paired effect 5.3e-3, effect MAP 1e-11). Own mutation test: 17 of 21 caught; 3 missed (G1 sessions 40->41, G2 min-train 8->9, effect drift cap) because no table sits on those boundaries (test gap, not an app defect); G3 not parity-covered by design.
- `adv_v5_app_perf.mjs`: 2 FAIL (D3). `adv_v5_app_data.mjs`: 5 FAIL (D4, D5, D6, D14, D7-app). `adv_v5_app_ux2.mjs`: 14 FAIL (all contrast/colour-only rules, D13; keyboard, reduced motion, aria, tables, scale all pass).

## 2. Defects
Severity: blocker = must fix before registered run; major = affects a registered criterion, honesty, or data safety; minor = cosmetic or low-probability.
Blockers: none.

### Major
**D1. Null world cannot satisfy N3 by construction (pre-registration/generator).** `synth_v5.py` keeps class level `u_c ~ N(0, 0.5^2)` in the null world. Seed 6599 truth: 63% of classes have |true net (helped - hindered)| > 0.10, sd 0.20. The level label ("looks helpful"/"looks in the way", P(N beyond +-0.10) >= 0.80) is a statement about level, so it is correct for those classes yet N3 (<= 10% labelled) counts it as false. Probe (not evidence): 4 of 8 gated E-IMP null forecasts carried a level label. Expected: null world with no effect gives no labels. Actual: labels follow class baseline. Effect: E-IMP verdict is probably DROP-FORECAST whatever the model does. 14b section 1 is silent on `u_c` in the null world; needs a dated amendment (e.g. u_c = 0 in null) BEFORE the registered run, decided by the owner, not tuned after results.
**D2. One inflation c cannot calibrate usage and effect together (design).** Probe, selection origins 16/20, 2 worlds x 15 teachers, 80% coverage by c = 1.0/1.25/1.5/2.0: U-A h4 .55/.66/.72/.82, U-B .45/.53/.59/.73, E-IMP .65/.75/.84/.94, E-RES .68/.75/.83/.93. At c = 2.0 usage is still low (U-B .73, 95% cover .85) while effect over-covers (.94 > .88). P3 will likely fail for at least one family; c grid ends at 2.0 and is frozen. Expected: coverage in [0.70, 0.88]. Actual: no single c satisfies both. Also c = 1.0 under-covers badly (0.42-0.58 for usage).
**D3. P6 compute budget not met on the main thread.** 8 cells x 52 weeks (356 table rows), Chromium, 5 reps: 1x: fit + B=200 for U-A, U-B, E-IMP median 0.71 s; full app job with G2 median 1.34 s. 4x throttle: fit + B=200 (3 targets) **median 3.14 s (> 3 s), max 3.26 s (< 6 s)**; U-A alone 1.43 s; full job with G2 **6.13 s**. E-RES is not run in the UI, so four targets would be slower. Also: CDP CPU throttle does not slow the Web Worker (UI worker wall time 1.7 s at both 1x and 4x), so the worker numbers in docs/15 and mine say nothing about phones. Expected: <= 3 s median. Actual: 3.14 s (P6 rule: fall back to B = 100 and report).
**D4. Staleness is judged against the last log, never against today (app + Python).** Fixture whose last entry is 2025-04-10 (today 2026-12-01): Forecast headline "Next 4 weeks: AI use looks steady." with a full fan (shot `fore_stale-400d_390`, identical to the fresh case; no "last logged" date anywhere). Python `cell_stats`: a gap of any length counts as a "break week" if later sessions exist; 20 weeks of data, 40-week silence, then 1 (or 3) sessions passes G1 "fresh" (tests `test_break_week...`, `test_long_gap_then_three_sessions_is_stale` fail). Expected: no forward-looking claim for a log that is months old.
**D5. Two tabs: silent lost update (inherited from v2).** Tab A adds class A, tab B (opened earlier) adds class B: storage holds only B. No `storage` listener, whole-document overwrite. Expected both survive or a warning.
**D6. Corrupt v5 storage: silent reset (inherited pattern).** Any unparsable v5 key is replaced by an empty store with no notice; v2/v1 data is not re-offered (v2 key present, 0 classes loaded); a second corruption event overwrites the earlier `.corrupt` backup (test: prior backup lost). First `.corrupt` copy is kept (6 corrupt shapes checked). No XSS, no prototype pollution, no console errors on any corrupt shape.

### Minor
**D7. Implausible dates accepted silently.** Python loader and app: years 0001, 1900, 1999, 2052, 9999 and Arabic-Indic digit dates load with no issue. One stray date makes the week index ~1400, history window empty, forecast "Next 4 weeks: steady" still shown (app, fixture with 1999 and 2052 entries). Loader fuzz otherwise clean (see section 4).
**D8. Analysis error is worded as lack of data.** A worker error message gives status "error" but the screen says "Not enough data to forecast yet." with rings 0/12, 0/30; only a small "Forecast could not run" status.
**D9. Dropped target still shows an active-looking "More AI?" card** (ghost arch plus 1/2 ring promising unlock) while Effect shows the slashed circle (`fore_dropped-target`).
**D10. Ghost S-curve and ghost dose arch** (dashed, no "example" label) can be read as a forecast or as "best in the middle" in empty/thin states.
**D11. Text budget exceeded.** Visible words (all text except tab bar and numeric ticks, closed info sheet excluded): Forecast 33-77 (data screens 49-77), Now 48-133 (data screens 98-133). Target <= 45 / 40 besides row labels and ticks; my count includes ~11 fixed banner/brand words and row labels, but non-chart words alone are still ~67-80 on Now. The coder's `.wc` metric (52) counts a chosen subset.
**D12. "Impressions / Not test scores" strip sits at page bottom** (y 1421-1685 px on a 844 px viewport): present on every screen and visible when scrolled, not visible with the effect fan. Not near the Effect chart.
**D13. Contrast/colour.** Text >= 4.5:1 everywhere (min 5.01 over 96 screens; no failures). Marks as flat fills: light u0 1.39, ut 2.21; dark u0 1.60, **u3 2.22** (< 3:1; docs/15 listed these, tokens unchanged). Muted outline rescues them but measures 3.3:1 in light (docs/15 claims >= 4.4). helped/same/hindered colours differ by only 0.1-6 L* (protan/deutan/tritan/achromat) so identification relies wholly on glyph + hatch (verified present: distinct patterns, every legend entry has a glyph). Usage ramp L* steps pass (>= 13.5).
**D14. Class name starting with an apostrophe + formula char** ("'=x") is exported as is and the loader strips the guard apostrophe: name changes to "=x" on round trip.
**D15. Misc.** Old-format files: loader output identical on 103 repo CSVs (0 diffs); fuzz differs only in the warning text listing task types and (intended) `quiz`/`project` now accepted instead of blanked. Empty-target bootstrap raises numpy RuntimeWarnings (mean of empty slice). Python loader speed ~6k rows/s (50k rows 7.8 s). Tester observation, not defect: HOME/END keys on chart do nothing (spec lists arrows/Enter/Esc only).

## 3. Verified OK (no defect)
- First principles: log score (ensemble, beta-binomial, effect), CRPS, coverage rule, mulberry32/FNV vectors match independent re-derivation (1e-12).
- Generator: registered family proportions within 4 sigma, double-bump non-monotone, cliff and threshold-harm shapes, null world flat truth / f = 0 / rho = 0 / no events / no policy_change / no observed trend (|slope| < 0.003 per week); byte-deterministic; independent of global numpy state; no teacher starts after school week 1 in my worlds; all rows load with 0 issues.
- Seed handling: CLI `generate --v5` and `analyze --v5` refuse 6101/6199 without `--final` (verified, nothing written).
- Optimiser: 8 degenerate scenarios x 10 model/target pairs (all-none, separation, all-hindered, 1 and 2 weeks, gappy, result-only, no intensity): no crash, no NaN/inf, probabilities in [0,1], sums 1.
- Gates: exhaustive `gate_state` truth table; G2 NaN/None closed; claim thresholds exact; DOM sweep of 66 views (6 data sets incl. null world, 12/24-week, thin, rich, stale cell) never drew a fan with a gate closed.
- App: v1/v2 migration leaves old keys byte-identical (odd whitespace, unicode); v1/v2/v5 backups restore (second tap required, garbage ignored); XSS payloads inert; storage blocked/quota shows banner; exports (22/18/11 col; commas, quotes, =+-@, 200-char names/notes, 30 sessions/day) load in the Python loader with 0 error issues, 144 rows, notes <= 140; sandbox causes 0 storage/IDB writes and never enters exports/backups; 0 network requests, no external URLs in source; Worker missing/throwing/silent/onerror/no-Blob all fall back (silent worker after 4 s; longest event-loop gap <= 79 ms); rapid tab switching at 4x clean; 7000-entry log renders in 0.2 s.
- UX: aria role/label on every chart; every table toggle opens a real table via keyboard; focus visible on all stops, reading order, targets >= 44 px; arrow keys/Enter/Esc and aria-live chip; reduced motion removes animation and transitions; band extents match axis and aria numbers and the analysis result; forecast region hatched; truth line only in sandbox; "Association, not cause" present; no causal verbs found in any screen text (regex scan); honesty strip present on all 96 captures; no overflow, no console errors.

## 4. Coverage table
| Area | Covered | Not covered |
|---|---|---|
| Re-derivation | log score, CRPS, coverage, RNG | MAP optimum independent of repo optimiser |
| Generator | families, null, determinism, seeds | dropout hazard distribution, observation rates |
| Loader | 11/12/17/18/19-23 col, names, dates, ragged, BOM, CRLF, blank, 50k-200k rows, old-format diff on 103 files, 150 fuzz cases | encodings other than UTF-8 |
| Optimiser | 8 degenerate scenarios | huge counts, many cells (> 8) |
| Gates | truth table, stale cell, null, DOM sweep | G2 operating characteristics at registered scale |
| JS parity | 19 new tables, 21 mutations | usage ensembles at B = 200 |
| App data | migration, corruption, restore, 2 tabs, exports, sandbox, network | real IndexedDB/quota, Safari/Firefox |
| Perf | 8x52 at 1x/4x main thread, worker, fallbacks | real phone, worker under throttle |
| UX | 12 states x 2 tabs x 2 widths x 2 themes captured and measured | below |
Screenshots: 49 composites (light|dark) generated. **Only 16 were opened and looked at** (resil rich 390; fore rich/gate-closed/thin6/struct24/null40/empty x2/dropped/stale/sandbox x2/rich8x52 at 390; fore rich/gate-closed/thin6 at 1280). The other 33 (all 1280 Now screens, remaining 1280 Forecast screens, Now screens for the other states, `cvd_simulation_390.png`) were measured automatically only; not visually inspected.

## 5. Known-risk list (before registered run)
1. D1 (N3) and D2 (P3) will probably decide verdicts independent of model quality; amend or accept knowingly.
2. Probe pass rates (not evidence): null world, gated U-A h4 about 40% (N5 <= 0.30) and 3 of 39 gated null usage forecasts carried rising/falling (7.7% vs N1 5%); U-A coverage at h8 as low as 0.42.
3. G2 for usage depends on the chaotic usage bootstrap (JS vs Python gates can differ at the margin).
4. Teacher dropout and unrecorded shocks make HLC overconfident (coverage).
5. Python reference is the same author as the JS port; independence is limited to my tables and first-principles checks.
6. D4: forecasts shown for stale logs; D6/D5 data loss paths on real users.
7. Registered run length: about 1.3 h on 4 workers (14c); no checkpointing.

## 6. Go / no-go for the registered run
Engineering: GO. Numerics, determinism, seed refusal, gate invariants and JS parity hold on independent inputs; no blocker.
Pre-registration: NO-GO as written until the owner decides on D1 (null `u_c`) and D2 (single c) with a dated amendment; otherwise expect DROP-FORECAST for E-IMP and a failed P3 as a design artefact, not a finding. D3 (P6) will be reported as failing at B = 200 (B fallback to 100 is registered). D4 to D6 are app fixes that do not alter the registered Python evaluation but should be fixed before any real-teacher use.

Defect counts: blocker 0, major 6 (D1-D6), minor 9 (D7-D15).
