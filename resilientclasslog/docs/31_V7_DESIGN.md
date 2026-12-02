# 31 V7 DESIGN (designer/auditor, docs only)

SYNTHETIC DATA. Research prototype, not validated. This file specifies v7; it changes no code, data, result or registration. Target file for the coder: `starter/ai_class_log_v7_proposed.html` (a copy of v6). v6, v5, v2, the original, `src/`, `tests/`, docs 13-29, the pre-registrations, `data*` and `results*` stay untouched. The Python freeze guard pins only `starter/ai_class_log_v6_proposed.html` (`src/rcl/cli.py` line 103), so editing the `rclfore6-src` and `rclviz` scripts of the v7 copy does not trip `tests/test_v6_freeze.py`; the numerics (parity core) must still not change (section 3.3).

Sources read: docs/30, the three screenshots (3: Setup "Synthetic test results", seed 400, always "100 Classrooms", 2806 sessions; 4: Forecast on demo, flat "Recent average" 53% with a band, "Clear demo"; 5: Resilience on demo, "AI in 5 of 10 lessons", 52 words), the v6 page (line numbers below refer to it), docs/25, 25b, 26 and `results_v6/final/summary.json` + `breakdowns.csv`. I also ran three read-only probes in the scratchpad (word counter of `app_tests/ui_v6_lib.mjs` on the v6 states; LinTrend12 versus Trail6 on the v6 demo; timing of the model on 48 140 entries). They changed no repository file.

---------------------------------------------------------------------------------------------------

## 1. Audit of v6

### 1.1 Verdict on the lead's findings (docs/30 "Facts found by the lead")

| Lead's statement | Verdict | Correction or detail |
|---|---|---|
| Three separate stores: D, SB (100 classrooms, seed input), V6.demo (seed 7050, 6 classes, weeks 40) | CONFIRMED | Plus a fourth and fifth, smaller: `V6.fix` (test fixtures, read first by `srcData`), and UI state `S` (`S.sbSeed`, `S.sbText`, `S.exportText`, `S.issues`, `S.range`). `DEMO_WEEKS = max(40, MIN_WEEKS + 12) = 40` (line 1444); `SB_DAYS = 40` days = 8 weeks, so SB data are shorter than the 10-week Forecast minimum and could never feed the Forecast. |
| Seed input in Setup does not reach the demo | CONFIRMED | `S.sbSeed` is read only by `sbSeedValue()` (line 3114) for `sbGenerate()`. `makeDemo()` (line 3480) calls `genDemo(C6.DEMO_SEED, V6.world)` with the constant 7050. There is no control at all for classrooms, weeks or world: `V6.world` changes only through the test hook `RCLApp.setDemoWorld`. |
| 'Clear demo', 'Clear synthetic data' and 'Clear all data' each clear different things | CONFIRMED, and worse | See 1.3: 'Clear all data' does NOT clear the demo, the sandbox, the source switch or the class filter; after it Resilience and Forecast can still show demo data. |
| Forecast is the registered flat recent average (F6 usage = last 6 weeks carried forward, M2b/M1 ratings) | CONFIRMED | `forecast()` returns one q10/q50/q90 per 4-week block; `svgUseForecast` draws each block flat (`F.step`). No trend, curve or seed-dependent shape exists. Height and band change slightly with the data; the SHAPE never does. |
| Caches such as AN.cache / TCACHE exist and hide changes | NOT FOUND (correction) | v6 has no `AN`, no `TCACHE`, and no memo of any derived value. `render()` (line 3774) rebuilds the view from scratch on every call: `lessonModel`, `nowStats`, `Fore.tableFromEntries`, `F6.forecast` and `resCompute` are recomputed each time. The only cache-shaped thing is `opts.cache` in the v5 engine `RCLFore` (line 1224), which the v6 screens never call. So stale caches are NOT why seed or size changes did not reach the Forecast; the cause is that no seed or size reaches the generator (constants) and that the product is flat. A cache is introduced in v7 (section 2.2) for speed, so the version counter is a new requirement, not a repair. |

### 1.2 Which tab reads which store

| Tab (function, line) | Reads | Source switch? | Notes |
|---|---|---|---|
| Log (`viewLog` 2459) | `D.classes`, `D.entries` (via `loggedSet`, `entryFor`, `sessionsFor`), `S.date`, `S.classId`, `form` | none | Always real data; blind to demo. Writes `D` through `saveEntry`, `allNone`, `undoLast`. |
| History (`viewHistory` 2641) | `D.entries` (latest 200), `D.classes` (for Edit) | none | Always real data. Hard cap 200 rows, no total shown. Edit and Delete act on `D`. |
| Insights (`viewInsights` 2677) | `D.entries` filtered by `inRange` (relative to `TODAY`: 7 days, 30 days, all) | none | Always real data. Footer says "stored on this device". Demo dates are fixed in Sept 2025 (`SB_START`), so with "Last 7/30 days" a demo would look empty. |
| Resilience (`viewNow` 3579) | `srcData()`: `V6.fix` if set, else `V6.demo.entries` if `V6.src === "demo"`, else `D.entries` + `D.events` | only by "Try demo data" / "Clear demo" buttons | Counting uses `lessonModel` over the last `LESSON_WINDOW = 8` weeks. |
| Forecast (`viewForecast` 3639) | same `srcData()`, plus `V6.cls`, `V6.mins`, `V6.today`, `V6.testVerdict`, `C6.VERDICT` | same | Per-class filter by class name; staleness uses the device date for real data only. |
| Setup (`viewSetup` 2753) | `D.classes`, `D.events`, `localStorage` (kept corrupt copies), `S.sbSeed`, `SB`, `V6.demo` (existence only), `C6.DEMO_WEEKS` | none | Contains two separate demo panels: "Testing sandbox" (SB) and "Demo data" (V6.demo). Export buttons are disabled in `render()` when `V6.src === "demo"` even though Setup shows real classes. |

Result: of six tabs only two can ever show demo data, and the other four give no hint that a demo is on. This is the "disconnected" symptom.

### 1.3 Every clear, delete and reset action and what it really clears

| Action (UI text, handler line) | Clears | Does NOT clear |
|---|---|---|
| "Clear demo" (Resilience/Forecast header `srcChips`, Setup `demoCard`; `democlear`, ~3858) | `V6.demo = null`, `V6.src = "real"`, `V6.cls = "all"`, tooltip | `SB`, `S.sbText`, `D`, storage. Toast "Demo cleared". No confirm. |
| `RCLApp.clearDemo()` hook | same three fields, no toast | same |
| "Clear synthetic data" (Setup sandbox; `sbclear`, ~3786) | `SB = null`, `S.sbText = ""`. Toast "Synthetic data cleared. Your real data was not touched." | `V6.demo`, `V6.src` (the Resilience/Forecast demo stays on screen) |
| "Clear all data" (Setup; `confirm` + `wipe`, ~3847; confirm by 2 taps within 4 s, `armConfirm`) | `D` replaced by an empty doc and written with `writeStore(true)` (so the stored key holds an empty document, it is not removed); the 5 kept corrupt copies (`KEY.corrupt`, `.2` to `.5`); `lostNote`; `S.classId`; `S.exportText`; `S.restoreText`; `S.newName`; `S.undo`. Toast "All data cleared". | `V6.demo`, `V6.src`, `V6.fix`, `V6.cls`, `SB`, `S.sbText`, `S.issues`, `S.evDate`, `S.range`, any toast timer; the v2 and v1 keys (`aiclasslog.v2proposed`, `aiclasslog.v1`; by design never written or removed). The copy says "including any test data", which is false for the in-memory demo and sandbox. |
| "Restore backup" (2 taps) | replaces `D` (`writeStore(true)`) | demo, sandbox |
| History "Delete" (2 taps, `del`) | one entry from `D.entries`, `writeStore` | derived views are recomputed on the next render only because there is no cache |
| History "Edit" | loads the entry into the Log form | |
| "Remove class" (2 taps, `delc:`) | the class record; entries stay (shown as "Class removed") | |
| Setup "Remove" a rule change | `D.events` item | |
| Toast "Undo" after save (`undoLast`) | restores the previous entry | |
| `storage` event from another tab | `D = readStored()` and `render()` | demo (still shown if on) |
| Reload | memory-only items (`V6.demo`, `SB`) vanish; `D` reloads | |

### 1.4 Why seed, size and world changes did not reach the Forecast (all causes)

1. Seed: Setup seed (`S.sbSeed`) feeds only the sandbox. The demo uses the constant `C6.DEMO_SEED = 7050` (line 1439); `genDemo` also silently retries `seed + i` for i up to 39 until `demoChecks` pass, and throws if none does (an uncaught error in the click handler, so `render()` never runs).
2. Size: `SB_N = 100` and the demo's 6-entry `DEMO_CLASSES` are constants. "100 Classrooms" in screenshot 3 is a literal, not a measurement.
3. Weeks: `C6.DEMO_WEEKS = 40`, constant.
4. World: `V6.world` has no UI.
5. Shape: even with other inputs, the registered product is flat; the visible differences are one height and one band width per block.
6. The size effect on the band is structurally small: the band uses a concentration cap `phi4 = 32`, `phi8 = 16` (FROZEN, line 1423); once the expected block size is above about 100 lessons the cap binds and the band no longer narrows with more data (checked on the v6 demo: 90-lesson block gives .40 to .66, a 48 140-lesson population is capped at about the same width). This is honest (classrooms in a school are not independent), but the owner should know that "more data" will make the logged line smoother and the counts larger, not the band much narrower (section 6, R5).
7. Not a cause: caches (1.1).

### 1.5 Other defects found

- D1 `viewInsights` footer "stored on this device" would be false for demo data; "Last 7/30 days" is empty for fixed old dates.
- D2 The demo bypasses the data-volume gate (`shownH` in `RCLFore6.forecast`: `synthetic ? true : ...`, line 1928; `displayForecast`: `if (!u.ok && !o2.synthetic)`). Fine when the demo was guaranteed rich; wrong once size and weeks are free (a 1-classroom, 12-week demo would draw bands from a handful of ratings).
- D3 `demoChecks` forces "one subject short of lessons" and "at least 4 subject-grade lines" (to show "Need 2" in screenshot 5). That is staging, not data. v7 drops it.
- D4 Two Setup panels for one idea (sandbox and demo), each with its own seed semantics.
- D5 `viewResil` (the old simplified verdict cards) is dead for the Resilience tab (the tab calls `viewNow`) but still used inside the sandbox results panel via `resCardsHtml`.
- D6 Class menu in Forecast lists every class name; 200 demo classrooms would give a 200-item menu.
- D7 History has no total; with the 200-row cap "rows in History" cannot be compared to "sessions on Insights".
- D8 `S.issues` (validation result) survives "Clear all data".
- D9 Cost: the Forecast path costs about 250 ms for 48 140 entries (attachPol 134 ms, tableFromEntries 257 ms in my probe, forecast total about 232 to 260 ms, lessonModel 22 ms) on every render, including a click that only opens a table. Acceptable for 1 000 entries, not for 200 classrooms x 60 weeks without a memo.

---------------------------------------------------------------------------------------------------

## 2. Target architecture

### 2.1 Principles

P1 One active source, `mine` or `demo`, read by all six tabs through ONE accessor. No view function touches `D.entries`, `V6.demo` or the old `SB` directly (static check, section 5).
P2 One version counter `DS.ver`, bumped by every mutation of any source or of any input that changes a derived value; every derived value is memoised under a key that contains `DS.ver`.
P3 Demo data live in memory only, never written to storage, never mixed with real data, never exportable.
P4 Demo is a pure function of `(seed, classrooms, weeks, world, anchor)`; same inputs, same entries, byte for byte.
P5 The registered forecast and its honesty rules stay as they are; the Trend view is added beside it, tagged not tested.

### 2.2 Accessor, version counter, caches

`DS` (new, one object):
- `DS.source` is `"mine"` or `"demo"`. Default `"mine"` on every load (not persisted).
- `DS.active()` returns `{ id, synth, entries, events, classes, ver, params, total }`. For `mine`: `D.entries`, `D.events`, `D.classes`, `synth=false`. For `demo`: `DS.demo.entries`, `[]`, `DS.demo.classes`, `synth=true`, `params = { seed, classrooms, weeks, world, anchor }`. `total = entries.length`.
- `DS.mine()` is used only by the Log form, History Edit/Delete, Setup classes, events, export, backup and the "Clear all" path.
- `DS.ver` starts at 0 and increases by 1 in `commit(reason)`. `commit` is the only function that calls `render()` after a data change. It is called by: save entry, undo, "no AI in all remaining classes", edit, delete, add or remove class, add or remove rule change, restore, clear all, class-context change (it can alter nothing derived today, but bump anyway for safety), the `storage` event from another tab, demo generate, demo clear, source switch, class filter change, Trend toggle, test hooks (`setToday`, `setMins`, `setVerdict`, `useFixture`, `setDemoWorld`, `clearDemo`).
- Derived memo `DER = { key, lessonModel, nowStats, forecastAvg, forecastTrend, resilience, ... }` with `key = [DS.ver, DS.source, V6.cls, V6.trend, V6.mins, V6.today, testVerdictKey, cardWidthKey].join("|")`. Any difference in the key discards every derived value (a single `DER = {}`). There is no other cache. `render()` of Log/History/Insights may also use `DER` but need not.
- The root element exposes the counter: `#app[data-src="mine|demo"][data-ver="N"]` so a test can see that every command changed it.

### 2.3 Unified demo generator (one generator; replaces `genDemo` and `sbGen`)

Inputs and ranges (all validated; invalid input changes nothing, shows a message, section 4):

| Control | Range | Default | Note |
|---|---|---|---|
| Classrooms N | whole number 1 to 200 | 6 | one class = one classId and one name `SYNTH C017 Science` (3-digit index, subject) with its grade band in `band` |
| Weeks W | whole number 12 to 60 | 40 | 12 guarantees at least the 10 weeks of the minimum-data rule even after a break |
| Seed | whole number 0 to 4294967295 | 7050 | exactly the PRNG seed; no retry, no `seed + i` |
| World | `rising`, `flat`, `falling` | `rising` | legacy hook value `"null"` maps to `flat` |

Determinism and streams:
- Every random draw comes from `sbRng(hash32(seed, "tag", indices...))`. Streams: `world` (district parameters, planted truth), `class c` (class constants), `class c, week t` (that week's sessions). Consequence 1: the first k classrooms of an N-classroom demo are identical to the k-classroom demo with the same seed, weeks and world (testable invariant, section 5 I9). Consequence 2: generating is order-independent and cheap to re-run.
- Strata: the 18 subject x grade strata are permuted by a shuffle from stream `world`; class c takes `strata[perm[c] mod 18]`. With N up to 18 every class is a distinct stratum (as in the v6 demo's 6 classes).
- Dates: `anchor` is the Monday of the current week minus 7 W days, taken from `TODAY` at generation and stored in the demo params; week t Monday = `anchor + 7 t`, days Monday to Friday. The last demo week is therefore the last completed week: every date is on or before today, "Last 7/30 days" on Insights is meaningful and the data are fresh. Break weeks: when W >= 24 the two weeks `round(0.42 W)` and the next have no sessions (the v6 demo had fixed breaks 17 and 18); never in the last 12 weeks.
- Sessions: for class c in week t, each weekday has a lesson with probability `freq_c` (0.78 to 0.85); 8 % of lesson-days have a second session (`sid` 2).
- AI-use curve (this is what the world changes; usage decision `students` with probability `p_c(t)`):
  - rising: `p = lo + (hi - lo) * sgm(k (t - m))`, `lo` .08 to .18, `hi` .62 to .82, `k` .16 to .21, inflection `m = W - 3 - 6 u_c` (u_c uniform 0..1 per class): the steep part lies in the last 3 to 9 weeks, so the last 12 weeks visibly climb for every W.
  - falling: `p = lo + (hi - lo) * (1 - sgm(k (t - m)))` with the same `lo, hi, k, m`.
  - flat: `p = L_c`, constant, `L_c` .28 to .38.
  - If the lesson is not student AI: teacher use with probability .18, else none. Students used AI: `both` with probability .35, else `students`.
  - Intensity (`int`): `most` share `pm` = rising `0.5 sgm(.2 (t - m))`, falling `0.5 (1 - sgm(.2 (t - m)))`, flat .2; the rest split `little`/`half` equally; recorded with probability .88 (else `null`, shown as Unknown). Rating (`comp`) with probability .82 from the v6 table `RATE` (`u1 [.56,.32,.12]`, `u2 [.46,.34,.20]`, `u3 [.30,.34,.36]`, unknown level `[.46,.34,.20]`).
- All other fields of an entry (`t`, `s` purposes, `mins`, `flag`, `note`, `task`, `arr`, `amode`, `tp`, `resolved`) are filled by the same per-class machinery as the old sandbox (`sbGen`: purposes drawn from the planted truth, minutes buckets, flags with the concern/good bookkeeping), so Insights has something to show: purposes only when the lesson has teacher or student use, as the real form does. `ts = 0`. Ids `demo-{c}-{n}`. Notes start with "synthetic note:".
- Planted truth (bleached cells, high-ROI cells) comes from stream `world`, independent of N and W, so the old "planted vs recovered" tables keep working as a researcher-only section computed from the active demo (2.4, Setup).
- Cost: 200 x 60 gives about 48 000 entries (probe: 48 140 for 58 copies of the 830-entry v6 demo); budget 3 s to generate on a laptop (section 5 P1).
- No acceptance retries, no staging checks: if the demo is small the tabs say so (section 2.4, "demo too small").

### 2.4 What each tab shows, per source

Common to all six tabs: a source bar at the top (switch "My data | Demo"). When `demo` is active every tab also carries the red ribbon `SYNTHETIC` (the existing `.synbanner`; on the two visual screens the compact `.synbanner.rb`).

| Tab | Source = My data | Source = Demo |
|---|---|---|
| Log | as v6 | Form, class chips, "Save" and "No AI in any..." are NOT rendered. A card: heading "Demo data is on", text "Logging is off so made-up data never mixes with yours.", a stats line "6 classrooms, 40 weeks, 1,134 sessions, seed 7050, rising.", buttons "Back to my data" (switch) and "Demo settings" (Setup). The date bar and classes are hidden. |
| History | as v6 plus a total line "N entries" (`data-total`); rows capped at 200 per page with "Show 200 more" | Same list from the demo, each card has a tag "Demo"; no Edit, no Delete; total line "N demo entries"; footer "Made up. Not saved." |
| Insights | as v6 | Same cards from the demo entries; ranges work (anchor); footer "Based on N made-up entries. Not saved." replaces "stored on this device". |
| Resilience | as v6 (registered `viewNow`) | Same view on the demo; ribbon plus the count "N lessons" (total lessons of the source, equals History total); if the demo yields fewer than 5 lessons in the window: R-EMPTY text "This demo is too small. Add classrooms or weeks in Setup." and button "Setup". |
| Forecast | as v6 plus Trend toggle (3.3) | Same screens; the data-volume gate applies exactly as for real data (3.2); ribbon, page tag "Illustration, model not validated" (V-USE h8 is DROP), count "N lessons". Too small: F-MIN with progress bars and "Add classrooms or weeks in Setup." |
| Setup | classes, rule changes, export, backup, kept copies, Clear all, plus the Demo data card (controls, "Make demo data", nothing active) | The Demo data card on top (controls, stats line, "Clear demo data"); the my-data sections stay but their edit and export controls are disabled with the line "Switch to My data to change classes or export." (nothing in `D` can change while demo is the source); "Clear all data" stays enabled; the researcher details ("Planted patterns check", the old sandbox tables, 2.9) are computed from the active demo. |

Class filter on Forecast: in `mine` the menu lists class names as today. In `demo` with more than 12 classes it lists "All classes" plus the subject-grade groups (for example "Science 9-12"); the filter then matches `subject + band`. `V6.cls` is reset to "all" on every source switch, generate and clear.

### 2.5 Log behaviour in demo mode

Log is read-only in demo: no entry form, no write path to `D`. The write functions (`saveEntry`, `allNone`, `undoLast`, edit) return immediately if `DS.source !== "mine"` (defence in depth, tested by calling them through a click injected into the DOM that cannot exist, and by the hook). The only actions are "Back to my data" (sets source `mine`, `commit`) and "Demo settings" (opens Setup).

### 2.6 Exact semantics and copy of the clear actions

**Clear demo data** (Setup, Demo data card; the only place; the old "Clear demo" buttons on the two visual screens and the sandbox "Clear synthetic data" are removed)
- One tap (the data are made up and regenerable). Toast `Demo data cleared. Showing My data.` with an Undo button for 6 s.
- Effect: `DS.demo = null`; `DS.source = "mine"`; `V6.cls = "all"`; hide the value chip; `S.sbText = ""`; Trend toggle stays; the Setup form keeps its last values (so "Make demo data" again is one tap); `commit("clear-demo")`.
- Undo: regenerates from the same params and anchor (deterministic, same hash), source `demo` again, `commit`.
- Never touches `D`, `localStorage`, kept copies, `S.*` of the real log.

**Clear all data** (Setup, bottom of "Your data"; the existing two-tap confirm: tap 1 arms for 4 s)
- Heading "Clear all data". Text: "Removes your classes, entries and school rule changes from this device, any demo data, and any saved copies of unreadable data. Data saved by older versions of the app is not touched. This cannot be undone."
- Button label: `Clear all data`; armed: `Tap again to confirm`, plus a live line (`role="status"`) `This removes 214 entries and 6 classes.` (or "This removes the demo data." when only a demo exists). Tapping anything else, switching tab or 4 s disarms (`S.confirm = null`).
- Tap 2 effect, in this order: `D = { v: 5, classes: [], entries: [], events: [], hintSeen: true }`; `writeStore(true)`; remove the five kept-copy keys; `DS.demo = null`; `DS.source = "mine"`; `V6.fix = null`; `V6.cls = "all"`; `V6.trend = false`; `S.range = "30"`; `S.classId = null`; `S.date = TODAY`; `S.exportText = ""`, `S.exportLabel = ""`, `S.restoreText = ""`, `S.issues = null`, `S.newName = ""`, `S.newBand = ""`, `S.newSubj = ""`, `S.evDate = ""`, `S.undo = null`, `S.confirm = null`, `lostNote = ""`; clear toast; `DER = {}`; `commit("clear-all")`; toast `All data cleared.` (no Undo possible). Tab stays Setup.
- Storage after: the key `aiclasslog.v5proposed` holds the empty document above (not removed, so a reload does not re-copy v1/v2 data into the app); the five `.corrupt` keys are absent; `aiclasslog.v2proposed` and `aiclasslog.v1` are byte-identical to before. Owner decision R6.
- Every tab afterwards: Log "Add your classes first"; History "No entries yet"; Insights "Nothing to show for this period"; Resilience R-EMPTY; Forecast F-MIN with empty progress bars; Setup no classes, no demo stats, no exported text.

**Make demo data / Make again / New seed** (Setup, Demo data card)
- "Make demo data" validates the four controls and generates; first use or any change of a control needs this tap (controls are a pending form; nothing regenerates while typing). On success: `DS.demo` replaced (the old demo is dropped, never merged), `DS.source = "demo"`, `V6.cls = "all"`, `commit("generate")`, toast `Demo data ready: 200 classrooms, 60 weeks.`, tab stays Setup.
- "New seed" sets the seed field to a fresh random whole number (0 to 9999), then behaves like "Make demo data" with the other three controls unchanged. It is the "Generate again" of the lead's decision.
- "Add more demo data" as an append is NOT built (owner decision R7): because every class has its own random stream, raising Classrooms from 20 to 30 and tapping "Make demo data" keeps classes 1 to 20 identical and adds 10; this gives the same result without a merge path that could mix seeds.
- While the pending form differs from the active demo a line shows `Not applied yet. Tap Make demo data.`

**Source switch** ("My data | Demo", every tab): "My data" sets `DS.source = "mine"`. "Demo": if a demo exists, sets `demo` (no regeneration, the same entries); if none exists, generates one from the Setup form values (defaults on first use) and sets `demo`, with the same toast as "Make demo data". Both `commit`. Neither touches storage.

### 2.7 Real session add, edit, delete

Only in `mine` (2.5). Add (Save), Update (edit), Delete (2 taps), Undo, "No AI in all remaining classes", Restore, Add/Remove class, rule-change add/remove: each ends in `writeStore()` then `commit(reason)`, so `DS.ver` increases and `DER` is discarded; the next render of any tab recomputes from `D`. A dormant demo (`DS.demo` set, source `mine`) is unaffected and stays switchable. A demo never writes to storage: the demo-related functions contain no `localStorage` call (static check).

### 2.8 Persistence rules

- Persisted: only `D` (as in v6, same key, same migrations, same corrupt-copy rules, same merge between tabs).
- Not persisted: `DS.source`, `DS.demo`, demo params, Trend toggle, class filter. After a reload the page opens on `mine` with no demo. Test: `localStorage` is byte-identical before and after generate, switch, seed change, clear demo.
- `storage` event from another tab: `D` is replaced and `commit` runs; the notice "Updated from another tab." is stored only if the source is `mine`.

### 2.9 Old sandbox, kept as "researcher" details

The Setup "Testing" section (counts, watch list, shortlist, planted-versus-recovered tables, honest reading, "Copy results as text", "Copy synthetic data as CSV") becomes one collapsed `<details>` "For researchers" inside the Demo data card, computed from the ACTIVE demo only (`resCompute(demo.entries)`); it shows "No demo data." when none exists. Its numbers (classrooms, sessions) come from the demo (no literal 100). CSV export of demo entries is allowed here only (rows are all `SYNTH`), never from the "Your data" buttons.

### 2.10 DOM contract the tests rely on (the coder must provide; all are attributes or existing selectors)

| Selector | Meaning |
|---|---|
| `#app[data-src]`, `#app[data-ver]` | active source and version counter |
| `[data-a="src"][data-v="mine"|"demo"]` with `aria-pressed` | the source switch (every tab) |
| `.synbanner` present on every tab iff `data-src="demo"` | ribbon |
| History root `[data-total]` and `[data-rows]` | total entries of the source, rows rendered |
| Insights root `[data-range]` and `[data-sessions]` | range key and sessions counted in that range |
| Resilience root `[data-lessons-total]`, `[data-lessons-window]`, `[data-src]` | all lessons of the source, lessons in the 8-week window |
| Forecast root `[data-lessons-total]`, `[data-logged-weeks]`, `[data-logged-lessons]`, `[data-view="avg"|"trend"]`, `[data-fc4]` (q10,q50,q90 of the 4-week block, 3 numbers), `[data-fc8]` | totals, plotted logged weeks and their lessons, view, forecast numbers; absent when nothing is forecast |
| `#demoStats[data-classrooms][data-weeks][data-seed][data-world][data-sessions][data-hash]` | the active demo (hash = FNV-1a of the entries JSON) |
| `#demoForm input[name=classrooms|weeks|seed]`, `[name=world]` radios, `[data-a="demogen"]`, `[data-a="demoseed"]`, `[data-a="democlear"]`, `[data-a="wipe"]` (the existing `confirm` button with `data-v="wipe"`) | controls |
| `[data-a="trend"]` with `aria-pressed` | Trend toggle |
| Hooks (only with `#rcltest`): `RCLApp.source()`, `RCLApp.ver()`, `RCLApp.demo.generate({classrooms,weeks,seed,world})`, `RCLApp.demo.get()`, `RCLApp.setToday`, `RCLApp.useFixture`, `RCLApp.setVerdict` (as v6), `RCLApp.setDemoWorld` (kept, maps `"null"`), `RCLApp.srcData` (now `DS.active`) | speed only; every case also has a UI path |

---------------------------------------------------------------------------------------------------

## 3. Forecast changes

### 3.1 The registered view stays as is

"Recent average" remains the default (`V6.trend = false` on every load). Its numerics, labels, gate (10 weeks, 15 lessons, 15 ratings, fresh), per-horizon verdict rules, per-card "Experimental" tags and honesty copy are unchanged. With real data and identical entries it must produce numbers identical to v6 (test I10).

### 3.2 Demo gating (behaviour change, section 6 R3)

In demo the verdict check is waived (the registered verdicts V-USE h8 DROP remain visible as "Illustration, model not validated") but the data-volume gate is the same as for real data: weeks with a lesson >= 10, lessons in the last 8 weeks >= 15, ratings in the last 12 weeks >= 15 (for chart B), freshness always true. If short, the demo shows F-MIN or F-PARTIAL with progress bars, exactly like real data. In code terms: the `synthetic` option stops meaning "always show" (`shownH` and `displayForecast` need `gate && (synthetic || allowed(verdict))`).

### 3.3 Trend view (chart A only)

What it is: the LinTrend12 baseline already ported (`linBinary`, line 1692): a logistic line fitted to the last 12 weekly AI-use shares (ridge .1, Newton steps), carried forward. Numerics must not change (parity). The coder factors the fit into `linFit` returning `b0, b1` and the 2 x 2 covariance, and `linBinary` calls it (same outputs to 1e-12). New pure function `trendForecast(S, o, h, phi)`:
- weekly values `p_k = sigmoid(b0 + b1 k)` for `k = 1 ... 4` (and `5 ... 8` in demo), `k` = weeks after "Now" (the fit's x is `t - tNow`);
- per 4-week block: `mu = mean(p_k over the block)`, concentration `conc = min(max(delta-method conc, 1), phi)` exactly as `linBinary`, with `phi4 = 32`, `phi8 = 16` (the registered usage dispersion caps), `alpha = [mu conc, (1 - mu) conc]`, expected block size `nExp` as the registered forecast, band `shareQuantiles(marginalPmf(alpha, nExp, 0))` giving q10, q50, q90 (q50 is the block share median, close to `mu`).
This is the honest band: it is the baseline's own calibrated concentration, never narrower than the registered band for the same centre because `conc <= phi`, and wider when the fitted line is uncertain (few lessons) or far ahead (weeks 5 to 8). In large demos the cap binds, so width equals the registered width (1.4 point 6, R5).

Gating and horizons:
- The toggle is shown only when chart A is in state FC (verdict allows it, usage gate passed) and the last 12 weeks contain at least 8 weeks with a logged lesson. Otherwise it is not rendered (no disabled control).
- Real data: weeks 1 to 4 only (h4), matching the registered V-USE (h8 is DROP-FORECAST and the 8-week band is the one that failed in the null world). Demo: weeks 1 to 4 and 5 to 8 (the demo already shows both).
- The toggle never changes the ratings chart (3.7), the class filter, the gate or the verdicts.
- Default off after every load, source switch does not change it, "Clear all" resets it to off.

What chart A shows when on (everything else on the card as in the registered view):
- Logged weeks as before (12 points, line, white dots).
- A solid trend line, one value per week for weeks +1 to +4 (+8 in demo), starting at "Now" at the fitted value `sigmoid(b0)`; a colour distinct from "Recent average" (not red or orange, which are reserved for "Got in the way"), >= 3:1 against both themes, checked by the existing colour tests under protan, deutan, tritan; no dashes, no hatches.
- A likely-range rectangle per 4-week block (q10 to q90 of the 4-week share, flat across the block, same stepped shape as the registered chart). The weekly line may leave the rectangle at its ends when the slope is steep; the tap text says the range is for the 4-week share, not one week.
- One value label at the right end of the last block (`63%`).
- Legend (only marks drawn): Logged, Trend, Likely range, Now. New legend key `trend: "Trend"`, new mark `data-mark="trend"`.
- Tag on card A: `Not tested` (replaces "Experimental"; in demo it sits beside the page tag). Headline: `If the trend continues` (A and B drawn), `AI use if the trend continues` (A only). No direction words ("rise", "fall") ever: claims stay off.
- Tap text (h4): "Trend: 63% over the next 4 weeks on average, likely range 50 to 76%. Likely range: where the next 4 weeks will probably land, 8 times in 10. It is the range of the 4-week share, not of one week. A trend often does not continue. Not tested. Not a prediction of AI's effect." Weeks 5 to 8 (demo): "Weeks 5 to 8: trend 72% on average, likely range 56 to 87%. ..." same tail.
- Table caption: "AI use, share of lessons each week. Trend view, not tested: a straight-line trend fitted to the last 12 weeks, carried forward. The range is for the 4-week share." Columns "Week, Logged, Trend, Range low, Range high" (range values repeated for every week of a block, as the registered table repeats its block value).
- aria text of the chart: "AI use. Logged: 12 weeks, latest 62 percent. Trend view, not tested. If the recent trend continues: about 63 percent over the next 4 weeks, likely range 50 to 76 percent." (plus the weeks 5 to 8 sentence in demo).

Info sheet (the "i" popover, closed by default so not counted; shown in the Forecast sheet in both views, after the existing two forecast lines):
1. "Trend view draws a straight-line trend from the last 12 weeks, carried forward. It is not one of the registered forecasts and is tagged Not tested."
2. "In our registered tests on made-up classrooms the trend line did worse than the recent average for AI use. At 4 weeks its typical miss was 12.6 points against 10.3, and at 8 weeks 16.1 against 12.6. On the test's log score it was 0.23 worse per forecast at 4 weeks and 0.37 worse at 8 weeks."
3. "It was better than using the whole history (by 0.47 at 4 weeks) but worse than both recent-weeks methods. It was never the best method."
4. "Even in the test world where nothing was changing, it lost to the recent average (by 0.34 at 4 weeks, 0.59 at 8 weeks)."
5. "Its 80 % range caught 78 % of the 4-week results in the tests (76 % at 8 weeks); the 95 % range caught 93 % (92 %). Worst single test world: 73 % at 4 weeks, 70 % at 8 weeks."
6. "Trends often do not continue. Use it to see what the current direction would give, not to expect it."
7. "The ratings chart has no trend view. In the tests a trend on ratings was worse than the registered ratings forecast (by 0.08 at 4 weeks, 0.10 at 8 weeks) and its 80 % range was too narrow at 8 weeks (it caught 72 % and 58 % for the two ratings shares)."
8. "All of this comes from made-up classrooms built by the same team that built the forecasts. Real classrooms may differ."

Numbers and where they come from (`results_v6/final/summary.json`, `docs/26` section 2; "model" = F6 = Trail6 for usage): V-USE h4 / h8: LinTrend12 mean absolute error of the observed share `.1257 / .1606` against the product `.103 / .126`; difference of log score model minus LinTrend12 `+0.225 / +0.368` (docs/26: `+0.225`, `+0.368`); CRPS `.0917 / .1236` against `.0738 / .0913`; model minus AllMean `+0.698 / +0.602` so LinTrend12 beat AllMean by `0.698 - 0.225 = 0.47` at h4 (`0.602 - 0.368 = 0.23` at h8); best baseline Trail6 at h4, Persist3 at h8 (LinTrend12 never best for any target); null world 7199 model minus LinTrend12 `+0.339 / +0.590`; pooled coverage of LinTrend12 `cov80 .782 / .763`, `cov95 .928 / .922`; by world 80 %: `.734 to .815` (h4), `.701 to .802` (h8). V-IMP: model minus LinTrend12 `+0.0763 / +0.0989`; LinTrend12 `cov80` helped share `.797 / .725`, in-the-way share `.700 / .581`. All synthetic, circular (docs/26 section 8).

### 3.4 What the chart shows in each world (the forecast must differ by world, seed and size)

Probe on the v6 demo (rising, seed 7050, 6 classes, 40 weeks), for scale only: recent average q50 `.529` with band `.40 to .66`; trend h4 `.633` (`.50 to .76`), h8 `.716` (`.56 to .87`). In the flat variant of the same seed: average `.339`, trend `.327`, band `.21 to .46` (trend barely differs from the average, as it should).

| World | Logged line | Registered view | Trend view |
|---|---|---|---|
| rising | climbs over the last 12 weeks (mean of last 4 weeks minus first 4 of the plotted 12 >= +0.15) | one flat step at the mean of the last 6 weeks, below the end of the climb | a line sloping up from the fitted end value, ending above the flat step; block-1 q50 above the average's q50 by >= 0.03 and block-2 above by >= 0.05 (N >= 6, W >= 24); band as wide as or wider than the registered band |
| flat | wanders around one level (|difference| < 0.08) | flat step at the level | nearly horizontal line (|trend q50 - average q50| < 0.06 for N >= 6); with N = 1 noise may tilt it (that is honest, and the band widens) |
| falling | declines (<= -0.15) | flat step above the end of the decline | line sloping down, ending below the flat step; differences mirror rising |

Different seed: logged line, average, band and every percentage move (N = 6: a few points; N = 200: about 1 to 2 points per weekly share, still different in the table). Different size: counts, smoothness of the logged line and the count chip change; the band narrows only until the dispersion cap (1.4). Different weeks: the logged window is always the last 12 weeks, so W changes the number of lessons, the "Weeks done" progress in F-MIN, Insights "All time", not the plot width. These thresholds are provisional: the first tester run must calibrate them once over seeds 1 to 20 and fix them in the test file (record the margins).

### 3.5 Registered numbers the trend text must not contradict

The Trend view never uses words such as "predicts", "will", "expected rise"; it keeps "not a prediction of AI's effect"; it never becomes the default; it never appears with the SYNTHETIC ribbon removed; it never appears in `F-HISTORY` or `F-MIN`.

### 3.6 Ratings chart under the Trend view

Unchanged: same rows (Logged, Next 4 weeks, Next 8 weeks; M2b on M1, registered KEEP-EXPERIMENTAL), same tag "Experimental", same legend. The chart carries `data-trend-effect="none"`. The info sheet line 7 says why. In the demo the ratings rows are flat in every world except through the level mix; this is a registered limitation, not a bug. Optional later (owner R2): a trend version of the ratings rows with `linImp`; it would need a wider band than LinTrend12 gives (80 % range caught only 58 to 73 % at 8 weeks).

---------------------------------------------------------------------------------------------------

## 4. UI placement and copy, word budgets

Counting rule (docs/25, strict, unchanged): every visible word with a letter counts, no de-duplication, numeric axis ticks (no letter) and the printed "Now" axis tick do not count, closed `<details>`, hidden, `aria-hidden`, `.sr`, tab bar, toasts, value chip and `<option>` text do not count, the selected class-menu value does. Counts below are measured on v6 with that counter (`app_tests/ui_v6_lib.mjs`) and then adjusted by the listed deltas; the coder re-measures and reports true counts.

### 4.1 Placement

- Source switch: a segmented control (two buttons, `aria-pressed`) "My data" | "Demo". On the six tabs it sits in the same place (first row under the research-prototype banner on Log/History/Insights/Setup; first item of the `.vhead` row on Resilience and Forecast, before the ribbon). The ribbon `SYNTHETIC` follows it when demo is on.
- Count chip (demo only, visual screens): `6412 lessons` next to the ribbon (this answers "same statistics for any amount of data": the amount is visible). One word counted ("lessons").
- Trend toggle: one chip button "Trend view" (`aria-pressed`) inside card A, on the line with "Share of lessons each week". Hidden unless 3.3 allows it.
- Removed from the visual screens: "Clear demo" button, "Try demo data" button (the switch replaces it). Everything heavy lives in Setup.
- Cut to pay for the switch: the subheading "By grade" on Resilience (the rows are already "6-8" and "9-12" under their subject). Owner review R1.
- Setup, Demo data card, top of the page when demo is on, otherwise above "Your data": tag SYNTHETIC; heading "Demo data"; text "Made-up classrooms, kept in memory only. They are never saved and never mixed with your data. Every tab shows them while Demo is on."; fields "Classrooms (1 to 200)", "Weeks (12 to 60)", "Seed (same seed, same data)"; radio group "AI use over time": "Rising", "Flat", "Falling"; buttons "Make demo data", "New seed"; when active, the stats line `200 classrooms, 60 weeks, 9,612 sessions, seed 400, rising.` and the danger button "Clear demo data"; hint "Not applied yet. Tap Make demo data." when the form differs; details "For researchers" (2.9). Errors (also as toast): "Classrooms must be a whole number from 1 to 200", "Weeks must be a whole number from 12 to 60", "Seed must be a whole number from 0 to 4294967295". Nothing changes on error.
- Setup exempt from the word budget (docs/25 D-b), as are Log, History, Insights.

### 4.2 Every visible word per state (budget 35 to 50 on Resilience and Forecast)

Legend: counts of v6 measured; v7 = v6 + deltas. `SW` = switch "My data Demo" = 3 words. `DR` = demo ribbon "SYNTHETIC" 1 + chip "lessons" 1 = 2.

R-RICH, My data (v6 49; v7 50): `My data Demo` | AI in of lessons | No AI | Teacher | A little | Half | Most | Unknown | Subjects | Science | Arts | ELA | Social studies | World languages | Need | How it seemed | Impressions, not test scores | Helped | Same | Got in the way | All | A little | Half | Most | Science | Arts | ELA | Social studies | World languages | Need. (3 + 4 + 8 + 1 + 7 + 1 + 3 + 4 + 6 + 5 + 7 + 1 = 50.) Delta: +3 switch, -2 "By grade".

R-DEMO (v6 52; v7 52): R-RICH list plus `SYNTHETIC` and `lessons`, minus nothing else (v6 had `SYNTHETIC`, `Clear demo`): 50 - 0 + 2 = 52. Two over 50, same as v6 (D-a); reaching 50 would cost "Subjects" (-1) and one more word. Owner R1.

R-EMPTY, My data (v6 19; v7 19): `My data Demo` | Not enough data yet | Log lessons each week. Bars fill up. | more lessons | Log a lesson. ("Try demo data" -3, switch +3.)

R-EMPTY, demo too small (new, 22): `My data Demo` | `SYNTHETIC` | `lessons` | Not enough data yet | This demo is too small. Add classrooms or weeks in Setup. | more lessons | Setup. (3 + 1 + 1 + 4 + 5 + 6 + 2 + 1 = 23.) True count 23.

F-RICH, My data, registered view (v6 40; v7 45): `My data Demo` | If recent weeks continue | AI use | Experimental | Share of lessons each week | Trend view | Logged | Recent average | Likely range | Now | How it may seem | Experimental | Impressions, not test scores | Helped | Same | Got in the way | Logged | Next weeks | Next weeks | All classes. Delta +3 switch +2 toggle.

F-RICH, Trend view on (45): as above with headline `If the trend continues` (4, unchanged), card A tag `Not tested` (+1 over "Experimental"), legend `Trend` instead of `Recent average` (-1). Net 45.

F-DEMO, registered view (v6 45; v7 49): `My data Demo` | `SYNTHETIC` | `lessons` | Illustration, model not validated | If recent weeks continue | AI use | Share of lessons each week | Trend view | legend (Logged, Recent average, Likely range, Now) | How it may seem | Impressions, not test scores | Helped | Same | Got in the way | Logged | Next weeks | Next weeks | All classes. Delta: `Clear demo` -2, switch +3, toggle +2, `lessons` +1.

F-DEMO, Trend view on (50): 49 + `Not tested` (+2; demo has no per-card tag in the registered view) - `Recent average` + `Trend` (-1).

F-PARTIAL (v6 32; v7 37): AI use if recent weeks continue | AI use | Experimental | Share of lessons each week | Trend view | Logged | Recent average | Likely range | Now | How it may seem | Impressions, not test scores | more ratings | All classes | `My data Demo`. Delta +3 +2.

F-MIN (v6 30; v7 30): `My data Demo` | Not enough data yet | Log lessons each week. Bars fill up. | more weeks | more lessons | more ratings | AI use | How it may seem | Impressions, not test scores. ("Try demo data" -3, switch +3; no toggle.) Demo too small: add `SYNTHETIC lessons` and the line "Add classrooms or weeks in Setup." = 30 + 2 + 6 = 38.

F-HISTORY (hook-only state, v6 41; v7 41): "Try demo data" -3, switch +3, no toggle.

Over-budget summary: R-DEMO 52 (2 over, equals v6), R-EMPTY (demo) 23 and F-MIN/F-PARTIAL/R-EMPTY below 35 (by design, DD8); everything else inside 35 to 50. Information that needs no budget: info sheets, tables (closed), toasts, Setup.

### 4.3 Copy strings (new)

| Place | Text |
|---|---|
| Switch | `My data`, `Demo` (group label "Data source") |
| Ribbon | `SYNTHETIC` (existing) |
| Chip | `{total} lessons` |
| Log in demo | Heading `Demo data is on`; text `Logging is off so made-up data never mixes with yours.`; stats line; buttons `Back to my data`, `Demo settings` |
| History tag | `Demo`; total `{N} entries` / `{N} demo entries`; button `Show 200 more`; demo footer `Made up. Not saved.` |
| Insights footer | `Based on {N} entries stored on this device.` (mine) / `Based on {N} made-up entries. Not saved.` (demo) |
| Setup disabled note | `Switch to My data to change classes or export.` |
| Toasts | `Demo data ready: {N} classrooms, {W} weeks.` / `Demo data cleared. Showing My data.` (Undo) / `All data cleared.` |
| Trend | tag `Not tested`; legend `Trend`; toggle `Trend view`; headline `If the trend continues`; tap and table text in 3.3 |

---------------------------------------------------------------------------------------------------

## 5. Test matrix (to be automated by the testers)

Conventions: "S" is the active source's entry list read independently by the test (`RCLApp.srcData().entries` or the generator replayed in the test); every expected number is recomputed from S by test code, never copied from the page. `n = |S|`. For demo `n_d`. Each row is one case; it runs at 390 and 1280 px, light and dark where it checks layout, otherwise at 1280 light. A case fails on any console error, any network request, or if `data-ver` did not increase when it should. Fixtures: `mine` with the real fixture `rich` (v6 `fixEntries("rich")` loaded as real entries into `D`, so the real path is exercised) and `thin` (4 weeks), demo defaults (6, 40, 7050, rising), and the big demo (200, 60, 400, rising). Clock frozen with Playwright `page.clock` at a fixed date.

### 5.1 Pairs, per command (Log+X)

Each row: command, then the expected DOM on Log and on the paired tab. "Same oracle" means the number is recomputed from S.

| Id | Command | Log expects | Forecast expects | Resilience expects | History expects | Insights expects |
|---|---|---|---|---|---|---|
| G1 | Generate demo (6, 40, 7050, rising) from mine | demo card (no form, no class chips, no `[data-a=save]`), ribbon | `data-src=demo`, ribbon, `[data-lessons-total]=n_d`, state F-DEMO, chart A has marks logged/forecast/range, `data-view=avg` | ribbon, `[data-lessons-total]=n_d`, state R-DEMO | `[data-total]=n_d`, every card tag `Demo`, 0 Edit/Delete | `[data-sessions]=n_d` at range all, ribbon, footer "made-up" |
| G2 | Change seed only (7050 -> 7051), Make demo data | stats line shows seed 7051 | hash differs; `[data-fc4]` or the logged table differs in at least one cell; band numbers recomputed equal the page | at least one displayed percentage differs; totals equal n_d' | `[data-total]` equals n_d' | `[data-sessions]` equals n_d' |
| G3 | Change classrooms 6 -> 60 | stats line "60 classrooms" | `[data-lessons-total]` ratio to before in [7, 13]; class menu lists groups (> 12 classes) | headline count chip equals n_d'; subject rows still <= 5 | total ratio as Forecast | sessions ratio as Forecast |
| G4 | Change classrooms 60 -> 6 | stats "6 classrooms" | class menu lists 6 class names | totals back to the 6-class values only if seed and weeks equal (prefix property): classes 1-6 entries identical to G1's (hash of first 6 classes) | | |
| G5 | Change weeks 40 -> 12 | stats "12 weeks" | `[data-logged-weeks]` <= 12; state per gate (10 weeks, 15 lessons; ratings 15) | window count unchanged in rule (8 weeks); no break weeks | total drops | "All time" weeks bar chart shows <= 6 weeks |
| G6 | Change weeks 12 -> 60 | | `[data-logged-weeks]` = 12 (window), total grows | | | |
| G7 | World rising -> falling (same seed) | | logged mean(last 4) - mean(first 4 of the plotted 12): rising >= +0.15 then falling <= -0.15; trend view sign test (5.4) | percentage of student AI in the 8-week window differs from rising | | |
| G8 | World flat | | logged |diff| < 0.08; trend vs avg < 0.06 (N >= 6) | | | |
| C1 | Clear demo data (one tap) | back to the real Log (form visible for the fixture class), no ribbon | `data-src=mine`, numbers equal the pre-generate snapshot (round trip) | same | `[data-total]=n` | `[data-sessions]=n` |
| C2 | Clear demo, then Undo within 6 s | demo card again | `data-hash` equals the pre-clear hash | | | |
| C3 | Clear all data: tap 1 only | | | | | (button text `Tap again to confirm`, live line shows counts, nothing cleared, `data-ver` unchanged) |
| C4 | Clear all: tap 1, wait 4.5 s, tap | (first tap disarmed; the second arms again; no clear) | | | | |
| C5 | Clear all: two taps (mine rich + demo active) | "Add your classes first" | F-MIN, progress `0`, no ribbon | R-EMPTY, no ribbon | "No entries yet", `[data-total]=0` | "Nothing to show for this period" |
| C6 | Clear all from source mine with a dormant demo | same as C5; the Demo segment now generates a NEW default demo (the old one is gone: hash equals a fresh default, not the dormant one) | | | | |
| A1 | Add a real session (mine, rich fixture) via the UI form | after save: next class shown, toast `Saved {class}` | `[data-lessons-total]` = n+1; the plotted week's share and count recomputed; `data-ver` +1 | window count +1 when the week is in the window; headline `k of 10` recomputed | `[data-total]` n+1, new card on top (date order) | sessions n+1; the use bars recomputed |
| A2 | Edit a real session (change use none -> students, int half) | form shows the edit; Update | the week's logged share rises accordingly; total unchanged | student-AI lessons +1, "Half" row recomputed | the card's tags change | "Had any AI use" percentage recomputed |
| A3 | Delete a real session (2 taps; arm disarms after 4 s) | | total n-1; week count n-1 | | `[data-total]` n-1; row gone | sessions n-1 |
| A4 | Undo after save | entry restored to the previous version | totals equal pre-save | | | |
| S1 | Switch My data -> Demo (a demo exists) | demo card | same as G1 without regeneration (`data-hash` unchanged) | | | |
| S2 | Switch Demo -> My data | real Log | numbers equal pre-demo snapshot | | | |
| S3 | Switch to Demo when none exists | | a default demo is generated (6, 40, 7050, rising or the last form values); toast | | | |
| S4 | Add a real session while demo is active | not possible: no form; `RCLApp` write hooks return without effect; `D` byte-identical in storage | | | | |
| R1 | Reload page | source mine, no demo, form values reset; storage identical to before | | | | |

### 5.2 Cross-tab pairs (run after a sequence of commands, in `mine` and in `demo`)

| Pair | Expected observable |
|---|---|
| History + Forecast | `History [data-total]` = `Forecast [data-lessons-total]` (all lessons that pass `lessonModel` validation; for demo and fixtures all pass); newest History date's week equals Forecast "Now" week when the class filter is "all". Selecting a class in Forecast reduces `[data-lessons-total]` to the History count of that class name (filter by name or subject-grade group). |
| History + Resilience | `[data-lessons-total]` = History total; `[data-lessons-window]` = History entries whose week index > tNow - 8 (test recomputes). Student-AI lessons in the window (from History tags "Students" + "Both") = the numerator behind the headline. |
| Insights + Resilience | Insights at range "All time": sessions = `Resilience [data-lessons-total]`; "Had any AI use" percentage = 1 - "No AI" share of ALL lessons (not the 8-week window; the test computes both and checks each against its own tab). |
| Insights + Forecast | Insights sessions (all) = `Forecast [data-lessons-total]`; weekly series in Forecast table (Logged column, last 12 weeks) = student-AI share per week recomputed from S; Insights "AI use by subject" session counts sum to Insights sessions. |
| Resilience + Forecast | Same source ribbon state; `Resilience [data-lessons-total]` = `Forecast [data-lessons-total]`; the Forecast "Logged" ratings row of chart B (8 weeks) equals the Resilience "All" row of "How it seemed" (both are Helped/Same/Got in the way over the last 8 weeks, all rated lessons), within rounding. |
| Setup + Log | Log demo card stats line = `#demoStats` text; in mine, Setup class list = Log class chips (names equal, same order). |
| Setup + History | `#demoStats[data-sessions]` = History `[data-total]` (demo); Setup "My classes" count in mine = classes in the History Edit availability. |
| Setup + Insights | same sessions equality; footer text matches the source. |
| Setup + Resilience | `#demoStats` classrooms and weeks match: distinct class names in S = classrooms; distinct Mondays in S = weeks minus break weeks. |
| Setup + Forecast | seed/weeks/world in `#demoStats` match the generator replayed in the test; Forecast numbers equal the test's independent model run on the replayed entries. |
| Setup + every tab | After Make demo data, Clear demo, Clear all, switch: all six tabs agree on source (`data-src`, ribbon present iff demo) within the same tick; `data-ver` identical on all six when each tab is rendered after the same command. |

### 5.3 Invariants (checked after every case; failure = defect)

| Id | Invariant |
|---|---|
| I1 | For the active source: Insights(all) sessions = History total = `Resilience [data-lessons-total]` = `Forecast [data-lessons-total]` = number of Forecast model lessons = `#demoStats[data-sessions]` (demo). Behind Resilience cards: sessions of the window; behind Forecast logged points: `[data-logged-lessons]` = sum of per-week lesson counts of the plotted weeks. |
| I2 | Demo never alters real storage: the serialised `localStorage` (all keys) is byte-identical before and after generate, seed/size/weeks/world change, switch, clear demo, undo. |
| I3 | After Clear all: `aiclasslog.v5proposed` parses to an empty document; the five `.corrupt` keys are absent; v2 and v1 keys unchanged; demo null; source mine; no export text. |
| I4 | Seed change changes numbers: entries hash differs; at least one displayed percentage on Resilience and one Logged value in the Forecast table differ for N = 6 and N = 200. |
| I5 | Size matters: 200 classrooms vs 20 (same seed, weeks, world): sessions ratio in [7, 13]; `Resilience [data-lessons-total]` ratio same; at least one visible tag differs ("Need n" disappears at N >= 18 for subject-grade rows). |
| I6 | Determinism: same params and frozen clock twice: identical `data-hash` and identical text of all six tabs except `data-ver`. |
| I7 | No stale view: after every command each tab's numbers equal the test's recomputation from S (the oracle), not the previous render's. `data-ver` strictly increases after each data-changing command and is unchanged after a pure disarm. |
| I8 | One accessor: static check over the v7 file: inside `viewLog`, `viewHistory`, `viewInsights`, `viewNow`, `viewForecast`, `viewSetup` no direct `D.entries`, `V6.demo` or `SB` reads; no `localStorage` call in the demo generator, `DS` or demo handlers. |
| I9 | Prefix: classes 1 to k of an N-classroom demo equal the k-classroom demo (same seed, weeks, world, anchor): entries hash over those classes equal. |
| I10 | Registered view parity: with `data-view=avg`, real-data forecast numbers (q10, q50, q90, ratings rows) equal v6 byte for byte on `fixEntries("rich"|"partial"|"min")` and on the demo entries; `parity_v6` (adapted to the v7 file) still passes: LinTrend12 outputs identical after the `linFit` refactor. |
| I11 | Ribbon present on all six tabs iff source demo; absent in mine. |
| I12 | Trend view: off after load; toggle absent when chart A is not FC or logged weeks of the last 12 < 8; band q10 <= q50 <= q90 in [0,1]; weekly trend values in (0,1); block-1 band width >= 0.9 x registered width; ratings chart numbers identical in both views (deep equal of rows); tag `Not tested`; no direction words (`rise`, `fall`, `will`) in any trend text; legend marks equal drawn marks. |
| I13 | Log in demo has no input, no `[data-a=save]`, no `[data-a=use]`; `saveEntry` through the hook returns without changing `D` (storage identical). |
| I14 | Clear demo never changes `D` (deep equal); Clear all after Clear demo is allowed and gives I3. |
| I15 | Word budgets of 4.2 (true counts reported per state, at 390 and 1280): R-RICH 50, R-DEMO 52, R-EMPTY 19, F-RICH 45, F-DEMO 49, F-PARTIAL 37, F-MIN 30, trend-on F-RICH 45 and F-DEMO 50; any other value is reported, not silently accepted. |
| I16 | Performance (1280, headless): generate 200 x 60 < 3 s; first render of Forecast after generate < 1.5 s; second render with an unchanged key (for example opening a table) < 150 ms (memo hit); memory: no growth after 20 generate/clear cycles (> 20 MB growth = fail). |
| I17 | Accessibility and colours: the existing `ui_v6_colour`, `adv_v6_a11y` suites pass for the new switch, toggle, trend line (colour distinct from Recent average under protan, deutan, tritan, grey); toggles have `aria-pressed`; the switch is a labelled group; tap targets >= 44 px. |
| I18 | Honesty: "Impressions, not test scores" present on every ratings chart; "not a prediction of AI's effect" in tap text of every forecast; no causal wording; trend tag never missing when the line is drawn. |

### 5.4 Cases specific to world and trend (Forecast)

| Id | Setup | Expected |
|---|---|---|
| T1 | Demo (20, 40, seeds 1 to 20, rising), toggle on | for every seed: block-2 trend q50 - average q50 >= +0.05; sign of fitted slope positive; legend Logged, Trend, Likely range, Now; tag Not tested; chip count |
| T2 | Same, falling | difference <= -0.05 |
| T3 | Same, flat (N >= 6) | abs difference < 0.06 |
| T4 | N = 1, W = 12 | state per gate (F-MIN or F-PARTIAL), toggle absent if gate fails; if drawn, band >= band for N = 6 |
| T5 | Real fixture `rich`, toggle on | h4 only (`data-fc8` absent), tag Not tested on card A, tag Experimental on card B |
| T6 | Real fixture `partial` (usage ok, ratings short) | toggle present on A; B progress bar unchanged |
| T7 | Real fixture `min` (thin) | no toggle; F-MIN |
| T8 | Toggle on, switch source to demo and back | `data-view` stays trend; numbers recomputed (ver +2) |
| T9 | Toggle on, class filter to one class | recomputed from that class; toggle hidden if its logged weeks < 8 |
| T10 | Info sheet open | text lines 1 to 8 present, numbers equal 3.3 table (string match) |
| T11 | Seed change at N = 200 | trend line points differ in at least one week at the 1-point level |
| T12 | Tap chip on trend block | text contains "A trend often does not continue" and "Not tested" |

### 5.5 Edge and abuse cases

Seed 0 and 4294967295; seed "abc", "-1", "1.5", empty (empty = default 7050, others rejected without change); classrooms 0, 201, "x"; weeks 11, 61; double tap on Make demo data; Make demo data while a Clear-all arm is pending (disarms); tab switch during an arm; two browser tabs (the other tab writes real data while this tab shows demo: demo unchanged, `D` updated, ver +1); `localStorage` blocked (page still runs, demo works, banner as v6); clock change across midnight with a demo on (anchor stored, no regeneration); History with n = 0, 1, 199, 200, 201, 48 000 (rows 200, button "Show 200 more", total correct); class menu with 1, 12, 13, 200 classes; forward compatibility of v1/v2/v5 storage migration (copy of the v6 tests on the v7 file).

---------------------------------------------------------------------------------------------------

## 6. Risks and decisions for the owner

| Id | Decision or risk | Default taken | Reverse |
|---|---|---|---|
| R1 | Word budget: "By grade" cut to pay for the switch; R-DEMO stays 2 over 50 (equal to v6 52). The count chip "lessons" costs one word. | cut "By grade"; accept R-DEMO 52 | restore "By grade" (R-RICH 52) or drop "Subjects" and the chip to reach 50 in demo |
| R2 | Ratings chart has no trend version (registered M2b stays) because LinTrend12 on ratings lost by 0.08 to 0.10 log-score points and its 8-week band was too narrow | unchanged ratings | build `linImp` rows with a wider band, tagged Not tested |
| R3 | Demo now obeys the data-volume gate (v6 bypassed it). Tiny demos therefore show "Not enough data yet". Touches `rclfore6-src` of the v7 copy only (the guard pins v6) | gate applies | restore `synthetic ? true` (then a 1-class demo draws bands from a few ratings) |
| R4 | Maximum 200 classrooms (lead), though the user said "200 or 400". 400 x 60 gives about 96 000 entries; with the memo the model fits (about 0.5 s), generation about 1 s | 200 | raise the limit (check I16) |
| R5 | More data will not narrow the band below the registered dispersion cap (`phi4 = 32`, `phi8 = 16`); in the trend view too. The user's expectation "400 gives a sharper forecast" is only partly met: counts, smoothness and the logged line change; the band stays | honest cap | a narrower band would be a new, unregistered, probably overconfident claim; not recommended |
| R6 | "Clear all data" leaves the v1/v2 keys (written by older apps) and leaves the empty v5 document in place (so migration does not re-import old data). The user's sentence "everything" means this app's data | keep, say so in the copy | also delete v1/v2 keys (add a sentence to the copy; a reload then has no migration source) |
| R7 | No "Add more demo data" append: raising Classrooms keeps the first classes identical; "New seed" is "Generate again" | no append | add a button that raises Classrooms by 10 |
| R8 | Demo dates are anchored to the device date (last completed week), so Insights ranges and freshness behave; the same seed on another day gives other dates, same numbers | anchored; anchor stored in params | fixed dates (Insights "Last 30 days" would be empty) |
| R9 | Trend view real-data horizon is 4 weeks only; demo shows 8 | h4 real, both demo | allow 8 weeks on real data (its 80 % coverage was .76 pooled, .70 in the worst world) |
| R10 | The trend line can leave its likely-range rectangle at the ends (the range is for the 4-week share). A funnel band per week would be new, unregistered maths | block rectangles | weekly funnel (needs new calibration) |
| R11 | The trend and all demo shapes are circular: logistic trend fitted to a logistic generator. The info sheet says so; the tag says "Not tested" | tag and text | none; do not drop the caveat |
| R12 | Class menu groups at > 12 demo classes (subject-grade) instead of 200 names | grouped | cap the list, or keep names |
| R13 | Demo not persisted (reload clears it, form resets). Persisting even the parameters writes to storage, which I2 forbids | not persisted | allow a per-viewer `localStorage` key for form values only |
| R14 | Clear demo is one tap with Undo; Clear all is two taps (as v6) and cannot be undone | as stated | add a confirm to Clear demo |
| R15 | The old sandbox "planted vs recovered" tables remain as a researcher detail; any reader who relied on the literal 100 classrooms will see the real N | kept | remove |
| R16 | Time and perf: forecast about 250 ms per render for 48 000 entries without a memo; the version-keyed memo is required, a stale-view bug is the main regression risk (I7 exists for it) | memo | none |
| R17 | Provisional thresholds in 3.4 (+0.03/+0.05, 0.06, 0.15, 0.08) were not simulated for the new generator; the first test run must calibrate and freeze them | provisional | n/a |
| R18 | The info-sheet numbers come from the registered synthetic run (docs/26, summary.json) and must be updated if that run is ever repeated; they are quoted as "our tests on made-up classrooms" | quoted | n/a |
| R19 | Hook compatibility: v6 tests call `setDemoWorld("null")`, `useFixture`, `srcData`; kept as aliases. v6 expectations on word counts, `Clear demo` buttons and `Try demo data` change by design and must be re-baselined, not weakened silently | list changes in the test notes | n/a |

Not changed by this design: the registered verdicts, thresholds, seeds, the numerics of F6, M2b and the parity core, the Resilience visuals (apart from the removed "By grade" label and the switch/chip), the colour-blind-safe palette, the "Impressions, not test scores" line, network-free and no `eval`, v1/v2/v5/v6 storage migration.
