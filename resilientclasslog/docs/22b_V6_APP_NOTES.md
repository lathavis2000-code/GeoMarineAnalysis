# 22b V6 APP NOTES (app coder, part 1: UI)

SYNTHETIC DATA. Research prototype, not validated. File: `starter/ai_class_log_v6_proposed.html` (copy of v5; v5, v2 and the original are untouched). Resilience (Now) and Forecast screens rebuilt per docs/21; v5 shell, Log flow, exports, migration, storage, Setup sandbox and the RCLFore engine are kept (engine unused by the two screens until the port).

## Interface for the Python port: `window.RCLFore6.forecast(table, opts)`
Constants block (one place): `<script id="rcl6-constants">` -> `window.RCL6_CONSTANTS` = MIN_WEEKS 12, MIN_LESSONS 40 (last 8 weeks), MIN_RATED 25 (last 12 weeks) [placeholders from docs/20 section 2; docs/20b Amendment M not frozen yet], NOW_MIN_LESSONS 5, NOW_MIN_RATED 8, DEMO_SEED 7050, `VERDICT {use, imp}` (null = unregistered, treated as DROP on real data).
Input: weekly table rows from `RCLFore.tableFromEntries` (week, n, y, imp_<dose>_<hindered|same|helped>). `opts.mins` overrides the minimums (tests).
Output: `{version, model, tNow, gate:{weeks,lessons,rated:{have,need}, usageOk, mixOk, fresh}, missing:{weeks,lessons,rated}, usage:{weeks:[0..8], q10[9], q50[9], q90[9], direction:"rise|fall|same|unclear", h4:{q10,q50,q90}, h8}, mix:{logged:{h,s,x,n}, h4:{h,s,x,help_q10,help_q90}, h8}}` (shares are fractions; index 0 of the usage arrays is Now). Current model is a STUB (weighted trend, damped, binomial band). Chart A needs q10/q50/q90 for Now..+8; chart B needs h/s/x at 4 and 8 weeks. Drop in the port, keep the shape. Stale (F) handling is returned (`fresh`) but not yet applied by the UI.

## Behaviour
States (data-state): R-RICH, R-DEMO, R-EMPTY, F-RICH, F-DEMO, F-HISTORY, F-MIN, F-PARTIAL; precedence as docs/21 6.1. Real-data forecast only if the registered verdict is ADOPT/KEEP-EXPERIMENTAL (default null = history only). Demo: in memory, seed 7050 (retries seed+i until its checks pass, throws otherwise), same forecast code path, tag by verdict. Test hooks: `RCLApp.setVerdict(v | {use,imp})`, `setMins`, `setDemoWorld("null")`, `useFixture(rich|empty|min|partial|thresh|null)`, `clearDemo`.
Deviations: "How it seemed" and "Subject and grade" share one card (one legend, one table toggle showing two tables) so the legend stays single and the word counts match; Resilience therefore has 3 cards, not 4. Charts are drawn at the real card width (re-rendered on resize), not scaled.

## Fix log (reversible)
Subject colours moved within hue (OKLCH lightness/chroma) because my simulation (which reproduces the designer's effect-trio, AI-ramp and Logged/Forecast numbers exactly) gave subject-vs-effect/violet distances of 1.1 light (Special ed vs Same, deutan) and 3.8 dark, not the 5.0/5.9 stated in docs/21 8.7: light ELA #89312F, Math #4E6053, Arts #72304D, CTE #01515F, Special ed #9E0478; dark World languages #B1B7A9. Now 4.6 / 5.1; nine-colour floor 4.78 / 6.03. Effect trio Helped vs Same stays 6.7 light (glyph in every wide segment carries it).

## Tests (`node app_tests/ui_v6_{words,marks,colour,behaviour,shots}.mjs`)
words T01-T04, marks T05-T10/T15/T24/T25, colour T11-T14/T16, behaviour T17-T23, shots T26 (242 images + contact sheets in app_tests/shots_v6/, CVD sims via ui_v6_sim.py). All pass. Per-state words: R-RICH 44, R-DEMO 50, R-EMPTY 19, F-RICH 39, F-DEMO 49, F-HISTORY 38, F-MIN 30, F-PARTIAL 30 (headline variants 4-6 words handled).
