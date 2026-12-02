# 33 V7 TEST T3 (tester 3 of 3): user commands across all six tabs, edge cases, performance, accessibility, colour

SYNTHETIC DATA, research prototype. App under test: `starter/ai_class_log_v7_proposed.html` (read only). New files only: `app_tests/v7_T3_*.mjs` (lib, commands, edge, perf, forms, trendcolour, words_shots, shots), screenshots in `app_tests/shots_v7_T3/` (all 15 opened and looked at), this note. Playwright 1.63, headless chromium, real clicks and fills; hooks (`#rcltest`) only for speed and fixtures. The oracle (week model, lessons, window counts, weekly shares, headline "AI in k of 10") is my own code in `v7_T3_lib.mjs`, recomputed from the active source's entries, never copied from the page.

## 1. Verdict

No blocker and no major defect found. 7 minor defects (section 2). The data-sync core the user complained about holds: after every command, all six tabs agreed with each other and with the independent oracle, immediately and after reload. Totals of checks: commands 1611, edge 1347, forms 143, words/dead-text 386, perf 57, trend colour 12 (plus the v6 a11y/colour/ui suites on a temporary v7 copy). Failures in those runs are either the minor defects below or test artefacts that I fixed (listed in section 5).

## 2. Defects (numbered)

### Blocker: none. Major: none.

### Minor

**T3-01 Very large demo misses the 1 s limit at 4x CPU throttle (400 classrooms x 60 weeks, 102 372 sessions).**
Repro: `node app_tests/v7_T3_perf.mjs` (CDP `Emulation.setCPUThrottlingRate` 4, synchronous handler time measured with `performance.now()` around `click()`).
Expected: no main-thread freeze > 1 s for the first render. Actual (4x / unthrottled): Make demo data 1068 ms / 288 ms; first Forecast render after generate 1288 ms / 302 ms; Trend view toggle on 1106 ms and off 1006 ms (every toggle re-runs the whole forecast, no memo reuse: 285/274 ms unthrottled); Undo of Clear demo (regenerates) 1344 ms / 313 ms. All other first renders at 4x are under 300 ms (Resilience 223, Insights 273, History 125). Unthrottled everything is below 320 ms; the design budget I16 (generate < 3 s, first Forecast < 1.5 s) is met. Also: with "For researchers" open, every Setup render recomputes the analysis (370 ms at 4x, and a source switch from Setup 400-500 ms). Severity minor: only the extreme size on a 4x slower device, no functional effect.

**T3-02 "Clear all data" does not reset the Demo form; the Demo switch then brings back the old demo.**
Repro: Setup, make demo 9 classrooms / 30 weeks / seed 11 / falling; switch to My data; Clear all data (2 taps); tap "Demo" on any tab.
Expected (docs/31 C6): a new default demo (6, 40, 7050, rising), "the old one is gone". Actual: the form keeps 9/30/11/falling, so the switch generates exactly the old demo (hash b66cc227 identical). The data are regenerated, not retained, but to the user "Clear all" appears to have cleared nothing about the demo. (Clear demo data keeping the form is by design; Clear all is not specified to keep it.)

**T3-03 History total can differ from Resilience/Forecast totals for entries without band or subject (inherited from v6).**
Repro: seed `aiclasslog.v1` (or v2 or v5) with entries whose `band`/`subject` are empty (what a v1/v2 entry for a deleted class holds), load: History 30, Resilience 0, Forecast 0, no explanation on screen. `lessonModel` drops such entries silently. Design invariant I1 (History total = Resilience total) is then false for real data. Rare (entries copy band and subject from the class when logged), but nothing tells the teacher.

**T3-04 Researcher panel still describes a screen that no longer exists.**
Repro: Setup, Demo on, open "For researchers": heading "What the simplified Resilience view shows for this data" followed by the old verdict cards ("Mixed, no clear effect", "AI is helping"). The Resilience tab has no such cards any more (docs/31 D5, dead `viewResil`/`resCardsHtml` are still used here). Also the line "Made in N ms on this device. Not saved anywhere." is kept. Expected: no reference to removed things; actual: stale heading.

**T3-05 Count chip has no thousands separator.** Resilience/Forecast chip reads "102372 lessons" while History reads "102,372 demo entries". Cosmetic.

**T3-06 Plural in progress text: "1 more ratings"** (tiny demo, Forecast card "How it may seem", screenshot `d1280l_demo_tiny_fore.png`). Cosmetic; probably inherited from v6 (not verified).

**T3-07 Insights "Last 7 days" is empty for a demo on Friday, Saturday and Sunday** (and partial on Mon-Thu): the demo ends on the Friday of the last completed week (checked with a frozen clock on Sunday 29 Nov: demo last date 20 Nov, 7-day count 0). Accepted in docs/31 R8 as "meaningful", but the screen shows "Nothing to show for this period" while History/Forecast show data. Observation rather than a bug.

### Observations (not defects)

- Setup in My data mode shows the stats line and "Clear demo data" when a dormant demo exists (needed to clear it; docs/31 says "nothing active"). Reasonable.
- `By grade` is kept as a screen-reader-only heading (build note deviation 2); my dead-text sweep includes `.sr`, hence it showed up.
- A demo is per tab and in memory: a Clear all in another tab empties real data in this tab (storage event) but this tab's demo survives. `localStorage.clear()` in another tab leaves this tab's memory unchanged (v6 behaviour).
- Back/forward: the app pushes no history entries; Back leaves the page, Forward reloads it with the demo gone (source My data), storage intact.
- Trend colour (`--trend` #7B2FA3 light, #D3B0FF dark): contrast 7.56 / 8.83 against the surface; distance to the Recent-average accent under protan/deutan/tritan 11.1 (light) / 8.7 (dark); solid, no dash. Cross-chart distance to the "Helped" blue is 6.1 / 3.7 (deutan / protan) but those marks never share a chart; not counted as a failure.

## 3. Coverage table

| Area | Result |
|---|---|
| Generate demo (defaults) from My data with real data present; all six tabs, ribbon on every tab, switch state, chips, History tags and no Edit/Delete, Insights, Setup `#demoStats`, Log demo card, counts equal on all tabs and to the oracle; storage byte-identical (I2); reload returns to My data with storage identical | PASS |
| Change seed / classrooms (6, 60, 400) / weeks (12, 40, 60) / world (rising, flat, falling) and regenerate; numbers move; same params give same hash and identical text; 60 -> 6 gives the G1 hash again (prefix/determinism); rising +, falling -, flat ~0 on the logged line; class menu grouped above 12 classes; class filter total = oracle (669 for "Arts 6-8") | PASS |
| "New seed" button (random 0-9999 in field and stats) | PASS |
| Form validation (22 inputs incl. "006", " 7 ", "6.0", "+6", "1e2", Arabic digit, huge, seed 0 / 4294967295 / 4294967296, "<b>", empty seed) | PASS, rejected inputs change nothing |
| Source switch My data / Demo from each of the six tabs, both directions; demo not regenerated; real text identical to pre-demo; Demo with no demo generates from form | PASS |
| Clear demo data (1 tap, toast, Undo within 6 s returns same hash, Undo button gone after about 6 s, form keeps values, storage untouched, double tap) | PASS |
| Clear all: tap 1 only arms (ver unchanged, live line with counts and "and the demo data"), 4 s timeout disarms, tab switch disarms, other button disarms, second tap after timeout only re-arms; with real+demo, source Demo, dormant demo, demo only, nothing; all six tabs empty; v5 key empty document; five kept corrupt keys removed; v1/v2 keys byte-identical; no other app key; foreign key untouched; reload does not re-import; Trend reset | PASS except T3-02 |
| Real add / edit / delete / undo while a demo exists; dormant demo untouched; only the v5 key changes; no demo ids or SYNTH in real storage; delete arm disarms after 4 s | PASS |
| Logging disabled in demo (no form controls; hooks and 11 injected write clicks inert; programmatic rename ignored; storage identical) | PASS |
| Export buttons in demo (all disabled, forced clicks produce nothing; researcher CSV rows all SYNTH) | PASS |
| Restore backup (two taps, totals follow on all tabs, dormant demo unchanged, bad JSON / wrong shape rejected, invalid-date entry dropped) | PASS |
| Migration v1 / v2 / v5=v6 key / all three together: old keys byte-identical, hint shown, demo on top, Clear all leaves legacy keys, no re-import | PASS except T3-03 |
| Corrupt stored JSON (6 kinds + hostile entries): kept copy, banner, no multiplication on reload, 5-slot limit, demo leaves store untouched, Clear all removes copies and banner, no script injection | PASS |
| Blocked / failing localStorage (getItem/setItem throw, getter throws, quota on write): page runs, in-memory logging, banner, demo, Clear all, no uncaught errors | PASS |
| Two tabs (storage events): B logs, A (on demo) updates D, ver +1, demo unchanged; B Clear all; merge of two class adds | PASS |
| Midnight rollover (Playwright clock) with demo and real data: demo not regenerated, Log date follows, all tabs consistent | PASS (T3-07 observed) |
| Large demo 400 x 60 (responsiveness, memory) | T3-01; memory PASS: 20 cycles 100x40 and 5 cycles 400x60 end at 3.6 MB (no growth), 400x60 demo held = 25 MB |
| Rapid clicks: double tap on Clear demo, Make demo data, New seed; 5x generate; 30 source flips | PASS, no errors |
| Back/forward, hash gating: no `RCLApp` for `""`, `#`, `#rcltest=1`, `#RCLTEST`, `#/rcltest`, `#x#rcltest`, `?rcltest`, or hash added after load; `setVerdict` inert once hash removed | PASS |
| Word counts, independent counter, identical at 390 and 1280: R-RICH 50, R-EMPTY 19, F-RICH 45, F-RICH trend 45, F-PARTIAL 30, F-MIN 30, R-DEMO 48, F-DEMO 49, F-DEMO trend 50, R-EMPTY demo-small 37, F-MIN demo-small 41; all equal to build notes 32; all in 35-50 where rich | PASS |
| Things that no longer exist (Clear demo button, Try demo data, Testing sandbox, Synthetic test results, Clear synthetic data, "100 Classrooms", 2806, Generate again, "v6") on all six tabs, four data states, including aria/tips/tables | PASS except T3-04 |
| v6 a11y suite on v7 (temporary copy) | 58 passed, 2 failed: the same two focus-artefact failures as v6 (F-MIN, R-EMPTY). No difference. |
| v6 colour suite on v7 | 32 passed, 2 failed: the same two nine-subject failures (light 4.78 Arts vs CTE deutan; dark 6.03 World languages vs Special ed protan). Identical numbers to v6. |
| `ui_v6_colour` v6 vs v7 | 2064 vs 2096 passed, 0 failed both |
| `ui_v6_marks` v6 vs v7 | 21098 vs 19932 passed, 0 failed both (fewer checks: removed elements) |
| New Trend colour / switch / tap targets | see observations; `v7_T3_trendcolour.mjs` 2 informational fails against my own 8-point cross-chart threshold, not defects |

Temporary copies `v7_T3_tmp_*.mjs` (advlib with `reach` calling `RCLApp.demo.generate`, a11y, colour, ui lib, ui_colour, ui_marks) were deleted. One difference worth knowing for later re-baselining: with the `useFixture` hook, History and Insights now read the fixture (v7 reads `DS.active()`), so the a11y suite's "words on tab history" went from 27 to 2119; test-hook behaviour only.

## 4. Screenshots (all opened)

`G1_setup_demo.png`, `E_setup_demo_research.png`, `C5_after_clear_all.png`, `d1280l_demo400x60_{fore_trend,resil,history}.png`, `d1280l_demo_tiny_{fore,log}.png`, `m390d_demo_{log,history,insights,resil,fore,fore_trend,setup}.png`. Seen: ribbon and switch on every tab, consistent counts, Trend line distinct from range, no horizontal overflow at 390; the toast overlays content in full-page shots (timing artefact). Issues seen: T3-04, T3-05, T3-06.

## 5. Test artefacts corrected during the run (not app defects)

sessionStorage-based seeding raced with reload (changed to seed after load); same-document `goto` with only a hash change does not reload (about:blank first); `[data-v=7]` selector quoting; adding a session to an already logged class edits it (use "+ Another session"); headline for 0 AI lessons is "No AI in lessons".

## 6. Not tested / limits

Real touch devices, Safari/Firefox, true bfcache behaviour, real quota limits (simulated), screen readers (semantic checks only), the Python parity suite (not re-run; the coder reports it), calibration of trend thresholds over seeds 1-20 (T1 owns it), colour-blind simulation is token level (own Machado matrices), 4x throttle is CDP emulation not a slow device, History with 48 000 rows beyond the 400x60 run (800 rows rendered after 3 "Show 200 more" taps, 6 400 DOM nodes, fast), `fixEntries("rich")` legacy generator comparison with v6.

Run: `node app_tests/v7_T3_commands.mjs`, `v7_T3_edge.mjs`, `v7_T3_forms.mjs`, `v7_T3_perf.mjs`, `v7_T3_words_shots.mjs`, `v7_T3_trendcolour.mjs`, `v7_T3_shots.mjs`. `v7_T3_commands` currently reports 2 failures that are T3-02 and a test-expectation about the 0-AI headline.
