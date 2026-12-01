# 14 V5 DESIGN: visual Resilience and Forecast screens

SYNTHETIC DATA in every test and sandbox view. Research prototype, not validated. Model and gate: `docs/13_V5_PLAN.md`. Evaluation: `docs/14b_V5_PREREGISTRATION.md`.

## 1. Principles
1. Picture first, words last. Each screen is one headline sentence (<= 12 words, generated), charts, and icon legends. Everything else is a tap away.
2. One question per chart. Same colour means the same thing everywhere.
3. Colour is never alone: every category also has a glyph and a fill pattern; every chart has an aria summary and a data-table fallback.
4. Honesty is visual: thin data shows a ghost chart and a progress ring; uncertainty is a band, not a number; a permanent 3-icon strip says "teacher impressions / not test scores / this device only".
5. Hand-written inline SVG, no library, no network. The same chart functions draw real data and the sandbox's synthetic data (the latter with a SYNTHETIC ribbon).

## 2. Palette (CSS variables on `:root`, redefined for dark under `prefers-color-scheme` guarded by `:root:not([data-theme="light"])` and again under `:root[data-theme="dark"]`, like the existing app)
Usage uses one sequential hue (violet) so it is never confused with effect; effect uses a blue-grey-orange diverging scheme (safe for red-green colour blindness); the forecast reuses the target's hue at three opacities.

| Token | Light | Dark | Used for | Glyph / pattern |
|---|---|---|---|---|
| `--u0` no AI | #D5DCE1 | #33444D | donut/bars: no AI | empty ring outline |
| `--ut` teacher only | #B9A6D9 | #8F7CB8 | teacher-only | dots pattern |
| `--u1` students, a little | #9B7FD0 | #A58DE0 | intensity 1 | one bar |
| `--u2` students, about half | #6B4BB0 | #8266CC | intensity 2 | two bars |
| `--u3` students, most | #3B2475 | #5E45A6 | intensity 3 | three bars |
| `--eh` helped | #0072B2 | #56B4E9 | effect good | triangle up, solid |
| `--es` same | #6F7F8B | #9AA9B3 | effect neutral | circle, light diagonal hatch |
| `--ex` got in the way | #C24E00 | #F29A5B | effect bad | triangle down, cross-hatch |
| `--ink`, `--muted`, `--line`, `--surface`, `--bg` | as the existing app | as the existing app | axes, text | |
| `--fan50`, `--fan80`, `--fan95` | target hue at 45%, 25%, 12% opacity | same | forecast bands | 95% not drawn on phone (too busy); available in table |
| `--now` | `--muted` | `--muted` | dashed "now" line | dash |
Requirements (tested by `visual_v5.mjs`): marks >= 3:1 against `--surface`; text >= 4.5:1; helped/same/hindered remain distinguishable under protanopia, deuteranopia, tritanopia simulation by lightness difference >= 15 L* units or by glyph; the three usage intensities are ordered by lightness (L* steps >= 12). All hex values are proposals; the tester checks and the app coder adjusts within the same hues if a check fails, and logs it.

## 3. Which chart answers which question
| Question | Chart | Notes |
|---|---|---|
| How much AI is used now? | **Donut** (none / teacher-only / little / half / most), centre = "% of lessons with student AI" | segments patterned; tap a segment for the number |
| ...by subject and band? | **Stacked horizontal bars**, one row per subject x band, same five segments, sorted by student-AI share | one row = 28 px tall; value label only on the end |
| How is usage changing? | **Line with dots sized by n** per cell, small-multiples sparkline grid, tap to enlarge | observed weekly share as dots, smoothed curve as line |
| How did it seem to help? | **100% stacked bar** of helped / same / got in the way, one bar overall and one per dose (little, half, most): this is the dose-response in picture form | glyph at each segment start; whiskers = 80% interval on the helped share |
| ...which subjects? | **Heatmap** subject x band coloured by net effect (blue to orange), glyph in each tile (triangle up, circle, triangle down), hatched grey when n is below the gate | tile 52 x 40 px minimum |
| Did quizzes and projects go better? | **Diverging bar** better / same / worse for "AI used" vs "AI-free" side by side (only rows with basis recorded) | hidden until gate; ghost bars before |
| What will usage do next? | **Fan chart**: observed dots, median line, 50% and 80% bands, hatched forecast region right of a dashed "now" line | horizon chips 4 | 8 weeks |
| What will the effect do next? | **Fan chart** of net effect (P helped minus P got in the way) with zero line, plus a **tiny predicted-mix bar** for the next 4 weeks | same visual grammar as usage fan |
| Does more AI help more? | **Dose curve**: three points (little, half, most) with 80% interval whiskers and a smooth Hill curve behind them in pale colour | shape word under it only when gated (6.4) |
| How much data do I have? | **Progress ring** (weeks logged of the needed 12) | the only "thin" indicator |
| Where might I look? | **Small multiples**: one mini-tile per cell (sparkline plus verdict glyph) | tap a tile to focus the main charts |

## 4. Screens

### 4.1 Tab bar
Log | History | Insights | **Resilience** | Forecast | Setup (six tabs at 390px: icons above 11px labels; Insights stays as is). The Resilience tab replaces the v2 verdict cards (docs/08), which are folded into the heatmap.

### 4.2 Resilience ("Now") screen, 390 x 844
```
+--------------------------------------------------+
| [SYNTH ribbon only in sandbox]        (i) (data) |
| "AI is in 3 of 10 of your lessons."              |  headline: one generated sentence
|                                                  |
|        ,-----.            legend (icons):        |
|      /  38%   \           [ ] none  [.] teacher  |
|     |  AI in   |          [|] little [||] half   |
|      \ lessons /          [|||] most             |
|        `-----'                                   |
|                                                  |
| By subject            (stacked bars, 5 colours)  |
| Math 6-8   |##::||||||||                         |
| ELA 9-12   |#:::|||                              |
| Science    |###:::||                             |
| ...                                              |
+--------------------------------------------------+
| "How it seemed"       (up) helped (o) same (dn)  |
| all    [ ^^^^^^^ | oooo | vvv ]                  |
| little [ ^^^^^^^^^ | ooo | v ]    whisker        |
| half   [ ^^^^^^ | ooo | vv ]                     |
| most   [ ^^^ | oo | vvvvv ]                      |
| (honesty strip: [chat-bubble] [no test] [phone]) |
+--------------------------------------------------+
| Where   (heatmap)   6-8   9-12                   |
| Math     [ ^ ]       [ o ]                       |
| ELA      [ o ]       [ ///hatched ]              |
| Science  [ v ]       [ ^ ]                       |
+--------------------------------------------------+
| Quizzes & projects  AI | AI-free   (diverging)   |
|   worse <|---|--> better                         |
+--------------------------------------------------+
```
Text budget: headline sentence + the legend words (<= 3 words each) + row labels + a one-line honesty strip made of 3 icons with <= 3-word labels. Target <= 45 visible words besides row labels and axis ticks. No paragraph anywhere; the "How this works" detail is behind a (i) icon in a sheet that holds <= 6 short lines.
Empty state (no logs): same layout drawn as ghost charts (dashed outlines, grey), a single large icon button "Log a lesson" and no text beyond the headline "Log a lesson to see this." Thin state: charts that pass n draw normally; those that do not draw hatched with a mini progress ring (e.g. 7 of 12) instead of numbers in prose.

### 4.3 Forecast screen
```
+--------------------------------------------------+
| "Next 4 weeks: AI use likely rises."             |  generated headline; arrow only if claim rule passes
| [4 wk] [8 wk]      cells: [All][Math 6-8][ELA..] |  chips
|                                                  |
| Usage  % of lessons with student AI              |
| 60|                         ..:::::::            |
|   |              .  . ..::::                     |
| 30|   .  . ..:::::     :::: (50% dark, 80% light)|
|   | .          |now|////hatched forecast///      |
|  0+-----------------------------------           |
|  weeks 1 ........ 24 | 28 ...... 32              |
|                                                  |
| Effect   net: helped minus got in the way        |
| +1|                                              |
|  0|------------------------------ zero line      |
| -1|        (fan)                                 |
| mini bar next 4 wks:  [^^^^|oooo|vv] with whiskers |
|                                                  |
| More AI?  dose curve (little, half, most)        |
|  ^ . . . ^   (points with whiskers)              |
| (honesty strip) (ring: weeks 7/12 when thin)     |
+--------------------------------------------------+
```
Per cell, a chip row at top switches the focus; "All my classes" is the default and uses pooled counts weighted by recent sessions.
States per chart (13 section 6.5): HIDDEN-THIN = ghost chart + ring (the ring fills toward the gate); DESCRIPTIVE ONLY = observed dots and a smooth line, no fan, a small "no forecast yet" lock glyph; SHOWN = fan; SHOWN-WIDE = fan drawn hatched with a "?" glyph and a note chip "very uncertain"; NOT AVAILABLE = greyed chart with a slashed-circle glyph (target dropped by the pre-registered verdict).
Text budget: headline (<= 12 words), chips, axis words (3 each), honesty strip. <= 40 visible words besides tick labels.
Interaction: tap a point or band to show a floating chip with the value (e.g. "38% (25-52)"), also announced via aria-live polite; keyboard: arrow keys move along the series, Enter pins, Esc clears; hit targets >= 44 px (invisible larger circles).

### 4.4 Log screen additions (visual, one tap each)
Appear inline under the existing use buttons, only when relevant:
- Q1 after "Students" or "Both": three big icon chips with the same violet bars as the donut legend: `|` a little, `||` about half, `|||` most (labels under the glyphs, 2 words).
- Q2 task chips: add two icon chips, "Quiz/test" and "Project".
- Q3 (assessed tasks): three chips with triangle glyphs and the effect colours: worse (down), same (circle), better (up), under the heading "vs usual".
- Q4 (after Q3): two chips "my usual" | "AI-free run".
- Q5 in Setup: a small "School AI rule changed" button with the three rule icons (ban, neutral, mandate) and a date.
No new free text. Everything optional. The no-AI path stays one tap.

## 5. Rendering approach
- Module `RCLViz` inside the single HTML file: pure functions `svgDonut(segs, opt)`, `svgStack(rows, opt)`, `svgHeat(grid, opt)`, `svgFan(series, opt)`, `svgDose(points, opt)`, `svgRing(done, need)`, `svgSpark(series)`, each returning an SVG string with `viewBox` and `width:100%` (fluid), `role="img"`, `<title>` and `<desc>`, and `aria-label` from `ariaFor(type, data)`. Colours come from CSS variables via classes, so dark mode and theme switch need no redraw. Patterns are `<pattern>` defs declared once per SVG with ids unique per chart.
- Scales: simple linear helpers, 4 ticks max; y-axes in percent, 0-100 for usage; effect -1..+1. Text in SVG at >= 11 px at 390 px width; numerals tabular.
- Layout: 358 px chart width (16 px gutters), heights 160-200 px; at >= 700 px two columns. Smooth curve through the median uses monotone cubic interpolation; bands are paths between quantile arrays computed from the ensemble (no per-draw spaghetti).
- Reduced motion respected; progress ring uses no animation under `prefers-reduced-motion`.
- Performance: charts render from precomputed arrays; the Web Worker posts the MAP result first, then ensemble quantiles after each batch, and charts redraw at most 4 times.

## 6. Accessibility
- Every chart: `role="img"` with an `aria-label` sentence built by a template (the same words as the headline plus the key number): e.g. "Donut: 38 percent of lessons had student AI use; 14 percent most of the lesson; 62 percent none or teacher only." Forecast: "Usage forecast for the next 4 weeks: median 41 percent, 80 percent range 28 to 55, rising."
- A "table" toggle button per chart (icon, aria-expanded) reveals a `<table>` of the same numbers (caption, scope headers). Hidden by default; not counted in the text budget.
- Focus order follows reading order; focus ring uses `--focus`; touch targets >= 44 px; colour never the only channel (glyph plus pattern plus position); text contrast per section 2; forecasts announce state changes via `aria-live="polite"` ("Forecast ready", "Not enough data yet").
- Language: plain; "got in the way" rather than "hindered"; "a little / about half / most".

## 7. Constants shown in the UI and where they come from
Gate and claim thresholds are not shown as numbers to teachers. They live in `FC` and are listed in the (i) sheet in <= 6 short lines for researchers. Sandbox results show the planted truth next to the fan (a thin dashed line) with the SYNTHETIC ribbon, never in the real tabs.

## 8. Deliverables for the visuals
`RCLViz` plus the two screens plus the log chips plus aria templates plus data-table fallbacks plus the sandbox v5 worlds; `visual_v5.mjs` screenshots (light and dark, 390 and 1280, empty, thin, rich, null sandbox, gate-closed, wide-fan, dropped-target) stored under `app_tests/shots_v5/`, and a contact sheet reviewed by the tester before sign-off.
