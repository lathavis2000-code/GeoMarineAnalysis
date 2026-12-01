# 15e V5 TEST ALIGNMENT (app-side tests after the registered verdicts)

SYNTHETIC DATA. Research prototype, not validated. No real student data.

Context: docs/16 section 6. All four targets are DROP-FORECAST, so `FC.VERDICT` in `starter/ai_class_log_v5_proposed.html` is DROP-FORECAST for U-A, U-B, E-IMP, E-RES. Frozen and untouched: `src/`, `tests/` (Python), docs 13-16, the pre-registration, `results_v5/`. Only app-side tests, the app's Forecast display and this note were changed. No RCLFore numerics, no constants, no thresholds changed. No assertion about a number was weakened or removed.

## 1. Test-only hook and why the shipped build cannot reach it
Hook: `window.RCLApp.setVerdict(target, verdict)` (existing; it was already the documented test hook in docs/15 section 1). It is a JS global with no UI, URL or storage path:
- the source contains `setVerdict` once, in the `window.RCLApp = {...}` definition; no button, `data-a` action, menu or sandbox control calls it (the docs/15 statement that the sandbox "sets verdicts per world" is not true of the code; it is only a console/test call);
- the page never reads `location.search`, `location.hash`, `URLSearchParams` or `document.URL`, so no query string or hash can switch it (e2e_v5 section 7 loads `?verdict=ADOPT&test=1&setVerdict=null#verdict=null` and the Forecast still says "did not pass testing");
- verdicts are constants in the file, not stored in localStorage or in backups, so no stored state can open them;
- e2e_v5 section 7 also clicks the first 12 visible buttons on every tab and re-checks that Forecast stays "not available".
Limit, said plainly: anyone with the browser developer console can call `RCLApp.setVerdict`. That is not "normal use", and it only opens machinery whose gate (G1-G3) still applies; but it is reachable by a technically skilled user, and I did not add a file:// check because the tests run from file:// and so does the published single-file build (a file:// gate would not separate them). Tests using the hook say "machinery verified only in a test-opened build".

## 2. Changed assertions (before / after)

### 2.1 app_tests/parity_v5.mjs
| # | Before | After |
|---|---|---|
| 1-4 | `cmp(F.FC, golden.FC, "")` recursed into `VERDICT`, comparing the app's four verdicts with the Python/golden `None`: 4 checks `FC.VERDICT.<target>` (all failing after the constant edit) | `cmp` still compares every other FC constant exactly as before (tolerance 1e-12, same key sets, `FC.VERDICT keys` equality kept). The four `VERDICT.<target>` values are instead compared against `results_v5/final/summary.json` -> `confirmation.verdict` (read at run time): `FC.VERDICT.<t> == registered verdict (DROP-FORECAST)` for U-A, U-B, E-IMP, E-RES, plus a check that the registered target set is exactly {E-IMP, E-RES, U-A, U-B}. |
| mutation list | 25 mutations | 26: added "VERDICT U-A DROP-FORECAST -> null (registered verdict)"; caught (1 failing check). |
All numerical parity checks (316k+) untouched.

### 2.2 app_tests/e2e_v5.mjs
| Check | Before | After |
|---|---|---|
| Empty Forecast, "Forecasts need real data" | asserted | unchanged; added: headline includes "did not pass testing" (shipped state) |
| Section 4, synthetic demo Forecast | opened Forecast and waited for analysis of 3 targets; "forecast status ready"; no fan at 12 weeks; headline "Not enough/History only" at 12 weeks; keyboard on chart point at 36 weeks | Shipped state is now asserted first as the real state: headline "did not pass testing on practice data", SYNTHETIC ribbon present, no `.vz-fan80/.vz-fan50/.vz-fanline`, more than 10 history dots, no analysis started, no horizontal scroll. Then `openAll` (test hook) and ALL the previous assertions run unchanged (status ready, no fan at 12 weeks, headline, keyboard chip, Esc, real data unaffected, no storage writes). Machinery verified in a test-opened build only. |
| Section 5, main-thread fallback | Forecast tab started the analysis | `openAll` after the tab click; same assertions (mode main-thread, longest gap < 400 ms, no errors) |
| Section 6, 1280 | waited for analysis, no horizontal scroll | shipped state: reason shown, no fan, no scroll; then `openAll`, wait, original no-scroll and no-console-error assertions |
| Section 7 (new) | none | hook not reachable: source mentions `setVerdict` once; no URL reads; no verdict action in the markup; constants are DROP for all four; query string / hash do not open; clicking through tabs does not open |

### 2.3 app_tests/fix_v5_app.mjs
| Check | Before | After |
|---|---|---|
| D4 (3 groups), D3 (5 checks), D8 (3), D9 (1), D10 (1) | ran on a page whose verdicts were null | same pages and same assertions, preceded by `openAll` (test hook); the machinery is verified in a test-opened build only. D3's wait for "all done" also requires the cache to be non-empty so it cannot pass vacuously. |
| D12 honesty strip on Forecast | one run | three runs: Now, Forecast in the shipped DROP state, Forecast test-opened; same rule (exactly one strip, above the first chart, inside the first screen) |
| REAL STATE block (new) | none | at 390 px light and 1280 px dark on a 40-week fixture: headline says the reason in at most 15 words (12), no fan / hatch / now line, no analysis started, 4 charts (ghost "not available" + AI use over time + how it seemed + mix) with logged dots, "Impressions / Not test scores" strip, no horizontal scroll, no console errors |
D5-D7, D13 unchanged.

## 3. App display change (Forecast screen in the DROP state)
`viewForecastDropped` in the app file, used when all four targets are DROP-FORECAST. It runs no analysis (nothing computed, nothing drawn that could look like a forecast). Content: headline "Forecasts did not pass testing on practice data." (8 words; with the existing note "Forecasts need real data." 12 words), the Impressions / Not test scores / This device only strip, one compact ghost chart with the slashed "not available" mark, then plain history charts of what has been logged: AI use over time (weekly share and a trailing smoother, dots sized by lessons), How it seemed over time (weekly net with the helped / same / got in the way legend), and a Mix of impressions bar. Each has a table toggle and an aria label that says "history only, no forecast". The Setup longitudinal demo shows the same charts with the SYNTHETIC ribbon (the sandbox's dashed truth line is not drawn in this state). When any target is open (test hook, or a future ADOPT / KEEP-EXPERIMENTAL), the previous Forecast screen is used unchanged. Screenshots (390 and 1280, light and dark, real fixture and synthetic demo) were opened and inspected; the fixed tab bar and the "demo ready" toast overlap charts in full-page captures only (known screenshot artifact, docs/16 section 2).

## 4. Suite results
See the final report; the table is repeated below after the last run.

All run after the final edits (2026-12-01): pytest 136 passed; parity_v5 PASS (317,402 checks, mutations 26 of 26 caught); independent parity (adv_v5_parity) PASS; e2e_v5 ALL PASSED; fix_v5_app ALL PASSED; perf_v5 exit 0; wc_v5 exit 0; e2e_resilience exit 0; v2 parity (parity.mjs) exit 0. Git: nothing committed; changed files are the app file, the three test files and this note.
