# 21 V6 DESIGN: clearer Resilience ("Now") and Forecast screens

SYNTHETIC DATA in every test and demo view. Research prototype, not validated on real classrooms. No code in this file: it is the brief for the coder (22) and the tester (23). Requirements: `docs/20a_V6_REQUIREMENTS.md`. Minimum-data numbers: `docs/20b_V6_PREREGISTRATION.md` (not written when this was drafted; named placeholders `MIN_WEEKS`, `MIN_LESSONS`, `MIN_RATED` stand in and are the only numbers the coder reads from it). Starting point: `docs/14_V5_DESIGN.md`, `docs/15_V5_APP_NOTES.md`, `docs/15d_V5_FIX_LOG.md` (word-count rule D11), `starter/ai_class_log_v5_proposed.html`.

Kept from v5 without change: the shell (header, `.card`, `.chip`, `.btn`, `.synbanner`), the six tabs (Log, History, Insights, Resilience, Forecast, Setup), the log flow and its chips, the CSS token names `--bg --surface --ink --muted --line --accent --focus`, light and dark handling (`prefers-color-scheme`, guarded by `:root:not([data-theme="light"])`, and `:root[data-theme="dark"]`), hand-written inline SVG, no library, no network, `role="img"` plus aria-label plus a table toggle on every chart.

## 0. Decisions made by the designer (reversible; the lead may overrule)
| Id | Decision | Why |
|---|---|---|
| DD1 | The donut is replaced by **five labelled horizontal bars** (one per AI level: No AI, Teacher only, A little, About half, Most). Each row has its name on the left and its share on the right. | A donut needs a legend and its slices touch; separate rows cannot overlap and each is named in place. |
| DD2 | The "Where" heatmap is replaced by **"Subject and grade"**: one group per subject (coloured dot plus name), one line per grade (6-8 square, 9-12 diamond), each line a small Helped / Same / Got in the way bar, or the words "Need N more lessons". | No tiles, no ratios, no hatch. Every line says which grade it is and either shows a bar or says what is missing. |
| DD3 | Patterns and hatches are deleted from the whole app. Identity comes from position, direct text labels and one glyph per category. | Hatches overlapped and cancelled each other in the v5 screenshots. |
| DD4 | "How it seemed" has four rows (All, A little AI, About half, Most of the lesson), one legend that shows each colour with its glyph, and the honesty line directly under the title. | Fixes "not clear what the four bars are". |
| DD5 | The Forecast screen has exactly two charts, one question each: "AI use" (line chart) and "How it may seem" (three stacked bars). The slashed ghost circle is deleted; empty states show words and a progress bar instead. | Fixes legends that did not match marks. |
| DD6 | Horizon chips (4 wk / 8 wk) are removed. Chart A always runs 8 weeks ahead with ticks at +4 and +8; chart B always shows next 4 and next 8 weeks. | Saves words and controls; one view answers both horizons. |
| DD7 | The history-length chips of the v5 demo (12 / 24 / 30 / 36 wk) are removed; the demo is always long enough (section 6). | Saves words; the demo must always show a readable forecast. |
| DD8 | Word-count lower bound 35 applies to the two rich states per screen (My data with enough data; Demo). Thin and empty states are only held to an upper bound of 50, because fewer words there is the goal. | The user asked for less text; padding an empty state to 35 words would work against that. |
| DD9 | Two constants of the Resilience screen are design constants, not forecast constants: `NOW_MIN_LESSONS = 5` (a row or bar is drawn only from 5 lessons) and `NOW_MIN_RATED = 8` (a Helped / Same / Got in the way bar is drawn only from 8 rated lessons; this is the v2 heatmap constant). The planner may overrule both in 20b. | Below these sizes a percentage is misleading. |
| DD10 | Demo seed is 7050 (a display seed, not an evaluation seed; the registered seeds 7001-7003, 7099, 7101-7105, 7199 are never used by the app). | Keeps the registered run clean. |

## 1. What the user saw in v5 and what v6 does about it
| Screenshot finding | v6 fix |
|---|---|
| 1.png: forecast card shows a slashed ghost circle and nothing else | Deleted. Thin data: "Not enough data yet", three progress bars in words, and a large "Try demo data" button (section 6.1). |
| 1.png: history charts are grey dots and a grey line, no legend | Every chart that draws more than one kind of mark has a legend generated from the marks it drew (section 4.3). Logged = dark dots and line. |
| 1.png: "Mix of impressions" bar has hatching with no label | Replaced by "How it may seem": three labelled rows, same colours and glyphs as the rest of the app, no hatch. |
| 2.png: donut slices overlap with hatches, same purple everywhere | Five labelled bars, one violet ramp reserved for AI level, no patterns. |
| 2.png: "By subject" bars are all one purple with patterns | One colour per subject (9), a text name on every bar, no patterns. |
| 2.png: "How it seemed" has four unlabelled bars (all, little, half, most) and dashed empty boxes | Row names "All / A little AI / About half / Most of the lesson", a legend with glyphs, title plus honesty line, "Need N more lessons" instead of dashed boxes. |
| 2.png: "Where" grey boxes with 6/8, 2/8 | "Subject and grade" groups (DD2); no ratios anywhere on screen. |

## 2. Vocabulary
Use: AI use, Helped, Same, Got in the way, Logged, Forecast, Likely range, Now, Not enough data, Need N more lessons, Try demo data, Clear demo, Demo, My data, Impressions, not test scores.
Banned in visible text (the tester greps for them): dose, intensity, cell, band (for grades say grade), net, pooled, posterior, interval, gate, ensemble, calibrated, hindered, effect, cause, because, improves, proves, works, significant, "%CI", and any Greek letter. The one place the word "model" may appear is the tag "Illustration, model not validated". Numerals are written as digits. No ratios such as 6/8 (progress uses "N more ...").

## 3. Words per screen (a)
### 3.1 Counting rule (replaces and tightens D11; the tester implements it as `wc_v6.mjs`)
A word is a whitespace-separated token that contains at least one letter. A token with no letter ("3", "47%", "6-8", "+4") is not a word. Counted: everything visible at the stated state, in the page body, in SVG text, in buttons, chips, menus, tags, legends, titles. Not counted: the tab bar (`nav.tabs`), axis tick labels and data-category labels carrying class `ax` (numbers on axes, the "Now" label printed on the x-axis, the teacher's own subject names, class names and grade labels), anything with `aria-hidden`, `aria-label`, `<title>`/`<desc>`, `.sr-only`, the data tables behind the table toggle, toasts, the (i) sheet while closed. A message template that repeats on several rows ("Need 5 more lessons" on three lines) is counted once. Both the limits and the state list below are the test oracle: each state has an exact expected number.

Budget per state: rich states 35 to 50; thin or empty states at most 50 (DD8). Trim ladder if the coder goes over (apply in this order, log in 25): (1) "Teacher only" to "Teacher", (2) "Share of lessons each week" to "Lessons each week", (3) "Subject and grade" to "By grade", (4) "Impressions, not test scores" is never cut.

### 3.2 Every word, every state
Tables list the exact text, each counted word, and the count. Totals: Resilience 44 (My data) and 50 (Demo view); Forecast 39 (My data, forecast allowed) and 49 (Demo view with the 4-word tag). Other headline variants are never longer than the stated one: Resilience headline "AI in N of 10 lessons" or "No AI in lessons" (4 words); Forecast headline "Next 4 weeks: AI use may rise." or "...may fall." (6), "Next 4 weeks: about the same." (5), "No clear change expected." (4, then the total is 37). If the registered verdict is KEEP-EXPERIMENTAL the Forecast screen adds the tag "Experimental" (1 word); ADOPT adds nothing.


**Resilience, rich data (My data)**

| Id | Exact visible text | Words | Count |
|---|---|---|---|
| N1 | AI in 3 of 10 lessons | AI in of lessons | 4 |
| N2 | No AI / Teacher only / A little / About half / Most | No AI Teacher only A little About half Most | 9 |
| N3 | By subject | By subject | 2 |
| N4 | How it seemed | How it seemed | 3 |
| N5 | Impressions, not test scores | Impressions, not test scores | 4 |
| N6 | Helped / Same / Got in the way | Helped Same Got in the way | 6 |
| N7 | All / A little AI / About half / Most of the lesson | All A little AI About half Most of the lesson | 10 |
| N8 | Subject and grade | Subject and grade | 3 |
| N9 | Need 5 more lessons | Need more lessons | 3 |
| | **Total** | | **44** |

**Resilience, extra in Demo view**

| Id | Exact visible text | Words | Count |
|---|---|---|---|
| N10 | My data / Demo | My data Demo | 3 |
| N11 | SYNTHETIC | SYNTHETIC | 1 |
| N12 | Clear demo | Clear demo | 2 |
| | **Total** | | **6** |

**Forecast, forecast allowed (My data)**

| Id | Exact visible text | Words | Count |
|---|---|---|---|
| F1 | Next 4 weeks: AI use may rise. | Next weeks: AI use may rise. | 6 |
| F2 | All classes | All classes | 2 |
| F3 | AI use | AI use | 2 |
| F4 | Share of lessons each week | Share of lessons each week | 5 |
| F5 | Logged / Forecast / Likely range / Now | Logged Forecast Likely range Now | 5 |
| F6 | How it may seem | How it may seem | 4 |
| F7 | Impressions, not test scores | Impressions, not test scores | 4 |
| F8 | Helped / Same / Got in the way | Helped Same Got in the way | 6 |
| F9 | Logged / Next 4 weeks / Next 8 weeks | Logged Next weeks Next weeks | 5 |
| | **Total** | | **39** |

**Forecast, extra in Demo view**

| Id | Exact visible text | Words | Count |
|---|---|---|---|
| F10 | My data / Demo | My data Demo | 3 |
| F11 | SYNTHETIC | SYNTHETIC | 1 |
| F12 | Clear demo | Clear demo | 2 |
| F13 | Illustration, model not validated | Illustration, model not validated | 4 |
| | **Total** | | **10** |

**Forecast, history only**

| Id | Exact visible text | Words | Count |
|---|---|---|---|
| H1 | No forecast yet | No forecast yet | 3 |
| H2 | Not validated yet. Showing logged data only. | Not validated yet. Showing logged data only. | 7 |
| H3 | All classes | All classes | 2 |
| H4 | AI use | AI use | 2 |
| H5 | Share of lessons each week | Share of lessons each week | 5 |
| H6 | Logged / Now | Logged Now | 2 |
| H7 | How it seemed | How it seemed | 3 |
| H8 | Impressions, not test scores | Impressions, not test scores | 4 |
| H9 | Helped / Same / Got in the way | Helped Same Got in the way | 6 |
| H10 | Logged | Logged | 1 |
| H11 | Try demo data | Try demo data | 3 |
| | **Total** | | **38** |

**Forecast, minimum not met**

| Id | Exact visible text | Words | Count |
|---|---|---|---|
| M1 | Not enough data yet | Not enough data yet | 4 |
| M2 | 8 more weeks / 12 more lessons / 5 more ratings | more weeks more lessons more ratings | 6 |
| M3 | Log lessons each week. Bars fill up. | Log lessons each week. Bars fill up. | 7 |
| M4 | Try demo data | Try demo data | 3 |
| M5 | AI use / How it may seem | AI use How it may seem | 6 |
| M6 | Impressions, not test scores | Impressions, not test scores | 4 |
| | **Total** | | **30** |

**Resilience, no lessons**

| Id | Exact visible text | Words | Count |
|---|---|---|---|
| E1 | Not enough data yet | Not enough data yet | 4 |
| E2 | 3 more lessons | more lessons | 2 |
| E3 | Log lessons each week. Bars fill up. | Log lessons each week. Bars fill up. | 7 |
| E4 | Try demo data | Try demo data | 3 |
| E5 | Log a lesson | Log a lesson | 3 |
| | **Total** | | **19** |

### 3.3 States and totals (test oracle)
| Screen | State | How reached | Words | Range check |
|---|---|---|---|---|
| Resilience | R-RICH | My data, at least `NOW_MIN_LESSONS` lessons | 44 | 35-50 |
| Resilience | R-DEMO | Demo view (adds N10-N12) | 50 | 35-50 |
| Resilience | R-EMPTY | fewer than `NOW_MIN_LESSONS` lessons | 19 | at most 50 |
| Forecast | F-RICH | My data, forecast allowed by the registered verdict, `MIN_WEEKS` / `MIN_LESSONS` / `MIN_RATED` met | 39 (37-40 by headline and tag variant) | 35-50 |
| Forecast | F-DEMO | Demo view (adds F10-F13; tag is "Illustration, model not validated" when the registered verdict is DROP-FORECAST, "Experimental" for KEEP-EXPERIMENTAL, none for ADOPT) | 49 max | 35-50 |
| Forecast | F-HISTORY | My data, verdict DROP-FORECAST (forecast not allowed on real data) | 38 | at most 50 |
| Forecast | F-MIN | My data, forecast allowed, minimum not met | 30 | at most 50 |
| Forecast | F-PARTIAL | chart A ready, `MIN_RATED` not met: chart B card shows "N more ratings" bar instead of its legend and rows | 30 | at most 50 |

## 4. Resilience ("Now") screen (a, b, e)

### 4.1 Wireframe, 390 x 844 (R-DEMO shown; R-RICH has no ribbon, no chip row)
Glyphs in ASCII: `^` triangle up (Helped), `o` circle (Same), `v` triangle down (Got in the way), `[]` square (grade 6-8), `<>` diamond (grade 9-12), `|  ||  |||` bars (A little, About half, Most).
```
 390 px, gutters 16, cards 358 wide, 12 gap, card padding 16 (inner 326)
+--------------------------------------------------+
| SYNTHETIC                       ribbon 24 px     |
| (My data) (Demo)   Clear demo   chips 44 px      |  only when a demo exists
| AI in 3 of 10 lessons                      (i)   |  h1 22/28, generated sentence
+--------------------------------------------------+
| AI IN LESSONS  (no title; the headline is it)[tbl]|
| No AI        |[          ]                  47%  |  outline bar, empty = none
| Teacher only |[:.]=======                    8%  |  pale violet, dot glyph
| A little     |[|]==========                 20%  |
| About half   |[||]========                  15%  |
| Most         |[|||]=====                    10%  |
+--------------------------------------------------+
| By subject                                   [tbl]|
| (o) Science        |======== (colour 1)      47% |  dot + name + bar + value
| (o) Arts           |======= (colour 2)       46% |
| (o) Other          |====== (colour 3)        43% |
| (o) Special ed     |==== (colour 4)          25% |
| (o) World languages|== (colour 5)             9% |
| (o) Math           Need 3 more lessons            |  muted text, no bar
+--------------------------------------------------+
| How it seemed                                [tbl]|
| Impressions, not test scores                      |  muted, 13 px
| [^]Helped  [o]Same  [v]Got in the way             |  legend: swatch + glyph + word
| All            [^ 52% |o 30% |v 18%]              |
| A little AI    [^ 61% |o 25% |v 14%]              |
| About half     [^ 48% |o 33% |v 19%]              |
| Most of the    Need 5 more lessons                |
| lesson                                            |
|--------------------------------------------------|
| Subject and grade                                 |
| (o) Science                                       |
|   [] 6-8    [^ 58% |o 28% |v 14%]                |
|   <> 9-12   [^ 49% |o 31% |v 20%]                |
| (o) Arts                                          |
|   <> 9-12   Need 4 more lessons                   |
+--------------------------------------------------+
| tab bar: Log History Insights Resilience Forecast Setup (unchanged from v5)
```
Desktop (at least 900 px wide): container max 1040, two columns of 508 with 24 gap; no row changes, only the chart widths grow (bar zones stretch; label columns stay 112 px; fonts stay 13-14 px). Left column: AI in lessons, By subject. Right column: How it seemed with Subject and grade. Header row (ribbon, chips, Clear demo, headline, (i)) spans both columns.
```
 1280 x 800
+---------------------------------------------------------------------------+
| SYNTHETIC   (My data)(Demo)  Clear demo                                    |
| AI in 3 of 10 lessons                                                (i)  |
+-----------------------------------+---------------------------------------+
| AI in lessons (5 bars)            | How it seemed + legend + 4 rows        |
|                                   |                                        |
| By subject (up to 9 bars)         | Subject and grade (groups)             |
+-----------------------------------+---------------------------------------+
```

### 4.2 Charts on this screen
Sizes: bar rows 32 px pitch (bar 20 px) for AI and subject; stacked rows 44 px pitch (bar 22 px); grade lines 28 px pitch (bar 18 px). Value text 13 px tabular, bold. Tick-free: bars start at a 1 px `--muted` baseline; no gridlines. Hit area of every row: full width, at least 44 px high (invisible rect); tap or Enter pins a value chip ("Science 47%, 9 of 19 lessons", announced with `aria-live="polite"`; Esc clears; arrow keys move between rows). Shown range: last 8 weeks, same as the v5 default; no range chips.

**AI in lessons (replaces the donut).** Five rows in fixed order: No AI, Teacher only, A little, About half, Most. Length = share of all logged lessons in the last 8 weeks (0-100 % over the 150 px bar zone). The headline counts lessons in which students used AI (A little, About half, Most, and student use with the amount not recorded). Colours: No AI is an outlined empty bar (fill `--surface`, 1.5 px `--muted` outline, glyph empty ring); Teacher only is pale violet with a 1.5 px violet outline and a dot glyph; A little, About half, Most use the violet ramp `--ai1 --ai2 --ai3` with glyphs `|`, `||`, `|||` inside the left end (same glyphs as the log chips). Lessons where students used AI but no amount was recorded are not a sixth bar: they are named in the table fallback and the aria text ("amount not recorded"), so the five rows can add up to less than 100 %. Rows never overlap: each has its own line. No legend is needed because each bar carries its name (direct label).

**By subject.** One row per subject that has at least one logged lesson, sorted by share (highest first, ties A to Z). Length = share of that subject's lessons in which students used AI (little + half + most + amount not recorded). Row = 10 px dot in the subject colour, subject name (13 px, `--ink`), a bar in the same subject colour, value at the right end. A subject with fewer than `NOW_MIN_LESSONS` lessons shows its dot and name and the words "Need N more lessons" instead of a bar. Subject colours: section 8.4; they are used nowhere else. Colour is never the only cue: the name is printed on the row and rows are separated by position.

**How it seemed (replaces the four unlabelled bars).** Title "How it seemed". Directly under it, always visible, "Impressions, not test scores". Legend (one line at 390 px, drawn from the same swatch function as the bars): three swatches 20 x 14 px, each filled with its colour and carrying its glyph, then its word: Helped (blue, triangle up), Same (grey, circle), Got in the way (orange, triangle down). Rows: All, A little AI, About half, Most of the lesson. Each row is one 100 % stacked bar, 22 px high, segments separated by a 2 px gap in `--surface` (never overlapping), order always Helped, Same, Got in the way left to right. Inside a segment: the glyph at its left end if the segment is at least 24 px wide; the whole-number percent if it is at least 44 px wide. Rows with fewer than `NOW_MIN_RATED` rated lessons show "Need N more lessons" in `--muted` instead of a bar. Row names wrap to two lines at 390 px (label column 96 px). No whiskers, no brackets, no dashed boxes.

**Subject and grade (replaces "Where").** A group per subject with at least one rated lesson: header = 10 px dot in the subject colour plus the name. Under it one line per grade that has data: grade glyph plus grade text (6-8 square in `--g68`, 9-12 diamond in `--g912`), then either the same three-segment bar (18 px high, same rules for glyph and number) or "Need N more lessons". A grade with no lessons gets no line. If no subject qualifies, the section shows one line "Need N more lessons" (N = lessons still needed in the best subject). No colour-only tile exists on this screen.

### 4.3 Legend rule (applies to both screens)
Every mark in a chart has `data-mark="<key>"`. A legend entry has `data-legend="<key>"`. The legend is built from the set of keys actually drawn: if a mark kind is not drawn, its entry is not shown; if a legend entry exists, at least one mark with that key exists. A mark may instead be direct-labelled (`data-direct="true"`: its name or value is printed against it, as for AI rows, subject rows and grade lines) and then needs no legend entry. The legend swatch uses the same function as the mark (same fill, same glyph, same outline).

## 5. Forecast screen (a, c, d, e)

### 5.1 Wireframe, 390 x 844 (F-DEMO shown; F-RICH has no ribbon, chips, tag)
```
+--------------------------------------------------+
| SYNTHETIC     Illustration, model not validated  |  ribbon + tag (tag only if verdict says so)
| (My data) (Demo)   Clear demo                    |
| Next 4 weeks: AI use may rise.             (i)   |  h1, generated; arrow-free
| [ All classes          v ]                       |  menu 44 px
+--------------------------------------------------+
| AI use                                      [tbl]|
| Share of lessons each week                       |
| 100%|                                            |
|     |                                            |
|  50%|             ..:::::::                 42%  |
|     |   . .  .   :'                  (forecast)|
|   0%|. .'  ' ' .'  Now                          |
|     +--------------------------------------------|
|     -12   -8    -4   Now    +4    +8            |
| (.-.) Logged  (--) Forecast  (##) Likely range   |
| (:) Now                                          |
+--------------------------------------------------+
| How it may seem                             [tbl]|
| Impressions, not test scores                     |
| [^]Helped  [o]Same  [v]Got in the way            |
| Logged       [^ 52% |o 30% |v 18%]               |
| Next 4 weeks [^ 50% |o 31% |v 19%]               |
| Next 8 weeks [^ 48% |o 32% |v 20%]               |
+--------------------------------------------------+
```
Desktop (at least 900 px): two columns, 3fr and 2fr (chart A left, wider; chart B right); header row spans both.
```
 1280 x 800
+---------------------------------------------------------------------------+
| SYNTHETIC  Illustration, model not validated  (My data)(Demo) Clear demo   |
| Next 4 weeks: AI use may rise.                  [ All classes v ]     (i)  |
+-----------------------------------------+---------------------------------+
| AI use (chart A, 620 x 300 plot)        | How it may seem (chart B)       |
| legend under the chart                  | legend above the bars           |
+-----------------------------------------+---------------------------------+
```

### 5.2 Chart A, "AI use" (one question: how much student AI use is coming?)
Plot: y = share of that week's logged lessons with student AI use, fixed 0-100 %, ticks 0, 50, 100 (class `ax`); x = weeks, last 12 logged weeks plus 8 weeks ahead, ticks -12, -8, -4, Now, +4, +8 (class `ax`; "Now" sits at the marker). SVG 326 x 220 at 390 px (margins: left 34, right 44, top 12, bottom 28), so one week is about 12 px and the 7 px dots never touch.

Marks, and the only entries of the legend, in this order:
| Legend text | Mark drawn | Style | Key |
|---|---|---|---|
| Logged | One dot per logged week plus a 1.5 px straight line joining the dots (no smoothing) | `--ink`, dot radius 3.5; the legend swatch shows a dot on a short line | `logged` |
| Forecast | One 2.5 px line from Now to +8 (the model's central path), end value printed at the right ("42%", accent text) | `--accent` | `forecast` |
| Likely range | Band around the forecast line from Now to +8 (the 80 % range); 1 px edges at 75 % accent, fill accent at 16 % | `--accent` tints | `range` |
| Now | Vertical dashed line at the last logged week (1.5 px, 4-3 dash) with its x label | `--muted` | `now` |
The legend sits under the chart, one swatch per entry, wrapping to two lines at 390 px. Allowed overlaps (declared, the test knows them): `logged` dots on the `logged` line; `forecast` inside `range`; `now` touching the start of `range` and `forecast`. Nothing else may overlap, including labels. The range numbers ("30-60%") are not drawn; they are in the tap chip and the table. If the end value label would touch the band, it moves up 12 px.
States of chart A: F-RICH and F-DEMO draw all four; F-HISTORY draws `logged` and `now` only and the legend shows only Logged and Now; F-MIN draws an empty frame (axes, no marks, no legend).

### 5.3 Chart B, "How it may seem" (one question: what share of ratings will be Helped, Same, Got in the way?)
Three 100 % stacked bars: Logged (the last 8 weeks of ratings), Next 4 weeks, Next 8 weeks (expected share). Same segments, colours, glyphs, gap and number rules as "How it seemed" on the Resilience screen (section 4.2), the same legend with the same three entries, and the honesty line "Impressions, not test scores" under the title. Forecast rows carry no extra decoration (no dashed outline, no hatch) because the row names say which is which. The range for the Helped share is in the tap chip and table, not drawn. Marks: three keys `eh`, `es`, `ex` only. States: F-HISTORY draws only the Logged row; F-PARTIAL replaces everything below the title with a progress bar and "N more ratings"; F-MIN draws an empty frame.

### 5.4 The "model" the screen shows
The screen shows whatever forecast the registered v6 model produces (docs/20b; candidates in docs/20a). The design does not depend on the choice: chart A needs a central path and an 80 % range per week for the next 8 weeks; chart B needs three expected shares for 4 and 8 weeks. Real-data availability follows the registered verdict (`ADOPT`, `KEEP-EXPERIMENTAL`, `DROP-FORECAST`, per target if the planner registers per target):
| Verdict for the target | My data, minimum met | Demo |
|---|---|---|
| ADOPT | forecast drawn, no tag | forecast drawn, SYNTHETIC ribbon |
| KEEP-EXPERIMENTAL | forecast drawn, tag "Experimental" | forecast drawn, ribbon, tag "Experimental" |
| DROP-FORECAST | F-HISTORY: Logged only, message "Not validated yet. Showing logged data only." | forecast drawn, ribbon, tag "Illustration, model not validated" |
Forecast wording is never causal and never says AI "will" change learning; the generated headline uses "may". The words "because", "due to" and "effect" never appear.

## 6. Minimum data and demo data (d)

### 6.1 Rule and display
Three counters, defined and valued in docs/20b (placeholders here): `MIN_WEEKS` (weeks with at least one logged lesson), `MIN_LESSONS` (logged lessons), `MIN_RATED` (lessons with a Helped / Same / Got in the way rating). Chart A needs `MIN_WEEKS` and `MIN_LESSONS`; chart B needs `MIN_RATED`. If 20b defines the counters differently (for example per class or pooled), the display below is unchanged, only the counts behind it. Precedence on the Forecast screen: (1) verdict does not allow the target on real data: F-HISTORY; (2) allowed but chart A's counters not met: F-MIN; (3) allowed, A met, B not met: F-PARTIAL; (4) all met: F-RICH.

F-MIN wireframe (390 px; one card, three progress bars, one prominent button; ghost frames below):
```
+--------------------------------------------------+
| Not enough data yet                         (i)  |  h1
+--------------------------------------------------+
| Log lessons each week. Bars fill up.             |
|                                                  |
| [==========------------]   8 more weeks          |  bar 12 px high, accent fill,
| [=====-------------------] 12 more lessons        |  1 px --muted track outline
| [=================] (check) Ratings done           |  met: full bar, check glyph
|                                                  |
| [        Try demo data        ]                  |  full width, 48 px, --accent fill
+--------------------------------------------------+
| AI use                (frame only, 50% opacity)  |
| How it may seem       Impressions, not test scores |
+--------------------------------------------------+
```
Progress bar rows: bar length = have / need (capped at 100 %), text at the right in plain words: "N more weeks", "N more lessons", "N more ratings"; a met row shows a check glyph and "Weeks done", "Lessons done" or "Ratings done". Each bar is `role="progressbar"` with `aria-valuenow`, `aria-valuemin="0"`, `aria-valuemax` = the minimum, and `aria-valuetext` equal to the visible words. The check glyph is never the only sign: the words change too. The ghost frames below draw axes and the empty plot area only (no marks, hence no legend; the test asserts zero `data-mark` elements) and carry no slashed circle. "Try demo data" is the only filled button on the screen. The same card with one row ("N more lessons") and the extra button "Log a lesson" is the Resilience R-EMPTY state. On desktop the card is 480 px wide, centred, ghost frames side by side below it.

### 6.2 Demo data (as in v5, simplified)
- "Try demo data" (on F-MIN, F-HISTORY, R-EMPTY and in Setup under "Demo data"; Setup keeps the v5 "Longitudinal demo" card, renamed, without the 12/24/30/36 chips) generates the synthetic demo in memory in under 1 s, then switches the source to Demo on the same tab. A toast says "Demo ready" (not counted).
- Contents: one made-up teacher, 6 classes over the 9 subjects and the grades 6-8 and 9-12, `DEMO_WEEKS = max(40, MIN_WEEKS + 12)` weeks, a rising-use structured world (seed 7050) so chart A shows a visible, readable trend; enough ratings that every row of chart B and at least four subject-grade lines pass `NOW_MIN_RATED`; at least one subject below `NOW_MIN_LESSONS` so "Need N more lessons" is visible in the demo. All three minimum counters are met by construction (the demo generator asserts it and fails loudly otherwise). A hidden test hook `RCLApp.setDemoWorld("null")` gives a no-trend world; there is no visible control for it.
- Never mixed with real data: the demo lives in memory only (zero `localStorage` / IndexedDB writes, tested), is drawn with the SYNTHETIC ribbon on every screen it appears on, exports are disabled while the demo is shown, and "Clear demo" (chip-row button, also in Setup) deletes it and returns to My data. The source chips "My data / Demo" appear only while a demo exists.
- The forecast on the demo is computed by the same code path as on real data, so it is a real picture of what real data would look like. It is shown whatever the registered verdict is; the tag in section 5.4 says what it is. The demo may show a forecast only with the SYNTHETIC ribbon.

## 7. Buttons, menus and controls per screen (e)
| Screen / state | Control | Visible label | Type |
|---|---|---|---|
| All | Tab bar | Log, History, Insights, Resilience, Forecast, Setup (unchanged) | tabs |
| All (a demo exists) | Source | My data / Demo | 2 chips, one pressed |
| All (Demo view) | Clear | Clear demo | text button (danger style), 44 px |
| Resilience R-RICH | Info | (i) icon, aria "About this screen" | icon button; sheet of at most 6 lines |
| Resilience R-RICH | Table | table icon on each of the four cards, aria "Show table" | icon button, `aria-expanded` |
| Resilience R-RICH | Row | tap row for a value chip | no label |
| Resilience R-EMPTY | Demo | Try demo data | primary button |
| Resilience R-EMPTY | Log | Log a lesson | secondary button, goes to the Log tab |
| Forecast F-RICH, F-DEMO, F-HISTORY, F-PARTIAL | Class | All classes (menu lists the teacher's classes by name) | select menu, 44 px |
| Forecast | Info, Table | as on Resilience (two table icons, one per chart) | icon buttons |
| Forecast F-HISTORY, F-MIN | Demo | Try demo data | primary button |
Removed from v5: the time-range chips on Resilience (always the last 8 weeks), the 4 wk / 8 wk horizon chips, the 12 / 24 / 30 / 36 wk demo length chips, the "Written summary" disclosure (its sentences are replaced by aria text; the v2 verdict cards stay on the Insights tab). The (i) sheet holds at most six lines, not counted: "Your own logs, on this device only." "Impressions, not test scores." "Shows what was logged, not what caused it." "Forecasts are a research prototype." "Demo data is made up." "Not tested on real classrooms."

## 8. Palette (f)
New tokens are added to the v5 `:root` block; `--u0 --ut --u1 --u2 --u3 --pu* --fan* --glyph*` and every `<pattern>` are removed. Hex values are normative; if a check in section 11 fails the coder may move a value within its hue only and logs it in 25. Contrast ratios are WCAG 2.x relative luminance against the card surface (`--surface`: light #FFFFFF, dark #15222A), computed by the designer with a script; the tester recomputes them.

### 8.1 Surfaces and text
| Token | Light | Dark | Contrast vs `--surface` (L / D) | Use |
|---|---|---|---|---|
| `--surface` | #FFFFFF | #15222A | - | card |
| `--bg` | #F3F6F7 | #0D161B | - | page |
| `--ink` | #14212A | #E6EEF2 | 16.4 / 13.8 | text, Logged marks |
| `--muted` | #5A6A75 | #93A5B0 | 5.6 / 6.4 (on `--bg` 5.2 / 7.2) | small text, baselines, track outline, Now marker |
| `--line` | #DCE3E7 | #26373F | 1.3 / 1.3 (decorative only) | card borders, grid |
| `--accent` | #0E6B6B | #4FC3C0 | 6.3 / 7.7 | Forecast line, progress fill, primary button (button text #FFFFFF 6.3 light, #052120 8.0 dark) |
| `--accent-edge` (accent at 75 % on surface) | #4A9090 | #409B9A | 3.7 / 4.9 | Likely range edges |
| `--accent-fill` (accent at 16 % on surface) | #D8E7E7 | #1E3C42 | 1.3 / 1.4 (area tint; the edges carry the 3:1) | Likely range fill |

### 8.2 Effect colours (Helped, Same, Got in the way; the only blue, grey and orange in the app)
| Token | Light | Dark | Contrast vs surface (L / D) | Text on it (L white / D #0D161B) | Glyph (always) |
|---|---|---|---|---|---|
| `--eh` Helped | #0072B2 | #56B4E9 | 5.2 / 7.0 | 5.2 / 7.9 | triangle up |
| `--es` Same | #5E6E7A | #9AA9B3 | 5.3 / 6.7 | 5.3 / 7.6 | circle |
| `--ex` Got in the way | #B84700 | #F29A5B | 5.3 / 7.4 | 5.3 / 8.3 | triangle down |
Light `--es` and `--ex` differ from v5 (#6F7F8B, #C24E00) so that white text on every segment reaches 4.5:1 (v5 grey gave 4.0:1). Segment fill pattern: none (solid). Segments are separated by a 2 px gap, never by an overlay.

### 8.3 AI in lessons (violet family, used only on the AI bars; no other chart uses violet)
| Row | Light fill / outline | Dark fill / outline | Contrast of fill or outline vs surface (L / D) | Glyph |
|---|---|---|---|---|
| No AI | none / `--muted` 1.5 px | none / `--muted` 1.5 px | 5.6 / 6.4 (outline) | empty ring |
| Teacher only | #EDE7F8 / #5A3FA3 | #2A2146 / #A184FF | 7.9 / 5.6 (outline) | dot |
| A little `--ai1` | #8B6FD0 | #7F5FE8 | 4.0 / 3.6 | one bar `|` |
| About half `--ai2` | #5A3FA3 | #A184FF | 7.9 / 5.6 | two bars `||` |
| Most `--ai3` | #2E1A66 | #D2C2FF | 14.4 / 10.0 | three bars `|||` |
Order is carried by lightness steps (L*: 53, 35, 17 in light; 50, 63, 82 in dark, each step at least 13 L*) and by the number of bars. Glyph colour: white in light; #0D161B in dark (4.0 to 11.2 against the fills). Pattern: none.

### 8.4 By subject (nine colours, one per subject, used only for subject dots and subject bars)
| Subject | Light | Contrast (L) | Dark | Contrast (D) |
|---|---|---|---|---|
| ELA | #B33736 | 6.0 | #DC5E59 | 4.5 |
| Math | #467557 | 5.3 | #A0EEA2 | 11.8 |
| Science | #2FA094 | 3.2 | #69F3D3 | 11.9 |
| Social studies | #877A49 | 4.3 | #F2D76C | 11.4 |
| World languages | #769C03 | 3.2 | #BACD9B | 9.5 |
| Arts | #96225C | 7.8 | #BE728A | 4.6 |
| CTE | #1D6270 | 6.9 | #2F9BB2 | 5.0 |
| Special ed | #A33A81 | 6.0 | #E3B3D4 | 9.0 |
| Other | #AD8262 | 3.4 | #B5987F | 6.0 |
All marks at least 3:1 (WCAG 1.4.11). Chosen by a designer-side search (OKLCH, maximising the smallest colour-vision-simulated distance, keeping 5 or more away from the effect and violet colours and away from blue, orange and violet hues). The cue besides colour is the subject's name printed on its own row, at the left of every bar and dot. Honest limit: nine categorical colours cannot all be separated for every colour-blind viewer (smallest simulated distance, OKLab x 100: 4.7 light, 5.9 dark; typical safe sets reach about 5 to 8); that is why the name is on every row and rows are never matched to a legend by colour.

### 8.5 Grade glyphs on the Subject and grade lines (used only there)
| Grade | Glyph | Light | Dark | Contrast (L / D) |
|---|---|---|---|---|
| 6-8 | filled square | #14212A | #E6EEF2 | 16.4 / 13.8 |
| 9-12 | filled diamond | #7A5600 | #E3B94F | 6.7 / 8.8 |
The grade text ("6-8", "9-12") is printed next to each glyph, so colour is never the cue.

### 8.6 Forecast marks (chart A)
Logged `--ink`; Forecast `--accent`; Likely range `--accent-edge` edges plus `--accent-fill`; Now `--muted` dashed. Smallest colour-vision-simulated distance between Logged and Forecast: 24.0 light, 16.0 dark. Shapes differ as well: Logged = dots plus thin line; Forecast = thick line with no dots; Likely range = filled band; Now = dashed vertical.

### 8.7 Colour-vision-deficiency check plan (baseline numbers are the designer's; the tester reruns them)
Method: simulate protanopia, deuteranopia and tritanopia on every palette entry and on screenshots using Machado et al. 2009 matrices, severity 1.0, applied in linear RGB; distance = OKLab delta E x 100.
| Group | What must hold | Baseline (L / D) |
|---|---|---|
| Effect trio (Helped, Same, Got in the way) | smallest simulated distance at least 8, or a distinct glyph in every segment wide enough to hold one (always true by rule) | 6.7 / 7.8 (Helped vs Same under tritan, light; under protan, dark), others 9.0 or more |
| AI ramp steps | at least 10 | 14.8 / 10.5 |
| AI ramp versus effect trio (different cards, not adjacent) | at least 4 | 5.1 / 5.5 |
| Nine subject colours | at least 4.5 (floor) and every bar carries its name | 4.7 / 5.9 |
| Subject colours versus effect and violet colours | at least 4.5 | 5.0 / 5.9 |
| Grade glyph colours | at least 8 | 23.6 / 17.0 |
| Logged versus Forecast | at least 8 | 24.0 / 16.0 |
Plus a visual pass: screenshots of all states in four simulations (normal, protan, deutan, tritan) and a greyscale pass, reviewed in a contact sheet; the pass condition is "every bar and legend entry can still be told apart using its glyph, label or position".

## 9. Aria summaries and data-table fallbacks (g)
Every chart: `role="img"` on the SVG, `aria-label` from the template, `<title>` and `<desc>` the same text; a table icon button (`aria-expanded`, aria-controls) reveals a real `<table>` with caption and `scope` headers. The table is hidden by default and not counted in the word budget. Numbers in aria text are rounded the same as on screen. Value chips announce through one `aria-live="polite"` region. Elements that are marks are not focusable one by one; rows are (arrow keys move, Enter pins, Esc clears).
| Chart | Aria template (example) | Table columns |
|---|---|---|
| AI in lessons | "AI in lessons, last 8 weeks, 38 lessons. No AI 47 percent. Teacher only 8. A little 20. About half 15. Most 10. Amount not recorded 2." | AI use, Lessons, Share |
| By subject | "Student AI use by subject. Science 47 percent of 19 lessons. Arts 46 percent of 13. Math: need 3 more lessons." | Subject, Lessons, With student AI, Share |
| How it seemed | "How lessons seemed. Impressions, not test scores. All: 52 percent helped, 30 same, 18 got in the way, 21 rated. A little AI: 61, 25, 14. Most of the lesson: need 5 more lessons." | Row, Rated, Helped, Same, Got in the way (counts and percent) |
| Subject and grade | "How lessons seemed by subject and grade. Science grade 6-8: 58 percent helped, 28 same, 14 got in the way. Arts grade 9-12: need 4 more lessons." | Subject, Grade, Rated, Helped, Same, Got in the way |
| Forecast chart A | "AI use. Logged: 12 weeks, latest 38 percent. Forecast: 42 percent in 8 weeks, likely range 30 to 60 percent. Now is the last logged week." (Demo adds: "Made-up demo data.") | Week, Logged, Forecast, Range low, Range high |
| Forecast chart B | "How it may seem. Impressions, not test scores. Logged: 52 percent helped, 30 same, 18 got in the way. Next 4 weeks: 50, 31, 19. Next 8 weeks: 48, 32, 20." | Row, Helped, Same, Got in the way, Rated |
| Progress bars | `role="progressbar"`, `aria-valuetext`: "8 more weeks". Group `aria-label`: "Data needed for a forecast". | (none; the words are the data) |
Announcements (`aria-live="polite"`): "Demo ready", "Demo cleared", "Forecast ready", "Not enough data yet".

## 10. Rendering notes for the coder (not code)
New `RCLViz` functions replace the v5 ones: `svgLevelBars` (replaces `svgDonut`), `svgSubjectBars` (replaces `svgStack` on Now), `svgSeemed` (rows of three-segment bars; replaces `svgBars100`; also draws chart B and the Subject and grade lines), `svgSubjectGrade` (replaces `svgHeat`), `svgUseForecast` (chart A; replaces `svgFan`), `svgProgress` (replaces `svgRing`); `svgDiverge`, `svgDose`, `svgSpark` stay unused on these two screens. One shared swatch function draws marks and legend swatches. No `<pattern>`, no `mask`, no opacity-stacked overlays except the declared Likely range fill. Text inside SVG at least 11 px at 390 px. Respect `prefers-reduced-motion` (no animated bars).

## 11. Acceptance tests (h): the tester automates these in `app_tests/visual_v6.mjs` / `wc_v6.mjs` (Playwright or the existing harness), at 390 x 844 and 1280 x 800, light and dark, for every state listed in 3.3
Hooks the coder must provide: `data-chart="<id>"` on each chart card; `data-mark` and `data-legend` and `data-direct` as in 4.3; class `ax` on axis ticks and data-category labels; `data-state="<R-RICH|R-DEMO|R-EMPTY|F-RICH|F-DEMO|F-HISTORY|F-MIN|F-PARTIAL>"` on the screen root; `RCLApp.setVerdict(v)`, `RCLApp.setMins({weeks, lessons, rated})` (test only), `RCLApp.setDemoWorld(w)`, `RCLApp.useFixture(name)` to load canned data for each state.
| Id | Test | Method | Pass criterion |
|---|---|---|---|
| T01 | Word count per state | run the counting rule of 3.1 over the screen root | equals the expected total of 3.2 (44, 50, 19, 39, 49 max, 38, 30, 30); rich states within 35-50; no state above 50; headline variants within 37-40 for F-RICH |
| T02 | Word list equals the design | collect the counted words and compare with the tables of 3.2 | no extra or missing word (diff printed) |
| T03 | Banned vocabulary | search visible text for the banned list of section 2 | zero hits; "model" only inside the demo tag |
| T04 | No ratios | regex `\d+\s*/\s*\d+` on visible text | zero matches |
| T05 | Legend to marks | per chart: set(legend keys) minus set(mark keys) is empty, and every mark has a legend key or `data-direct` | both empty on every state; F-HISTORY legend is exactly {logged, now}; F-RICH legend is exactly {logged, forecast, range, now}; chart B legend exactly {eh, es, ex} |
| T06 | Legend swatch equals mark | compare computed fill, stroke and glyph of each legend swatch with its first mark | identical (same token, same glyph) |
| T07 | No overlap of marks | `getBoundingClientRect` of all `[data-mark]` per chart; pairwise intersection area | zero, except the declared pairs (logged dot on logged line; forecast in range; now touching range or forecast, 1 px tolerance) |
| T08 | No overlap of labels | rects of all SVG `<text>` and HTML labels per card with 2 px padding | no text rect intersects another text rect or any mark that is not its own row or segment |
| T09 | No clipping or overflow | `scrollWidth <= clientWidth` for the page and every card; every text rect inside its card | no horizontal page scroll at 390 px; nothing outside its card |
| T10 | No patterns | search the DOM for `<pattern>`, `mask`, `url(#` fills | zero |
| T11 | Text contrast | for every text node and its effective background token | at least 4.5:1 (all pairs listed in 8.1 and 8.2, text on segments, button text, tag text, ribbon text; tag and ribbon reuse the v5 `--warn` and `--bad` pairs, measured 5.0 / 7.0 and 4.8 / 6.5) in light and dark |
| T12 | Mark contrast | every mark or outline fill against `--surface` | at least 3:1 per tables 8.1-8.6 (areas tinted by design, `--accent-fill` and `--line`, are exempt because their edges are checked) |
| T13 | Subject colours | nine distinct colours; each bar has a text label in the same row; pairwise simulated distance | all distinct; labels present; floor 4.5 under protan, deutan, tritan |
| T14 | Colour-vision simulation | apply the three matrices to the screenshots and to the token table; effect trio, AI steps, Logged vs Forecast, grade glyph colours | thresholds of 8.7 met; contact sheet saved to `app_tests/shots_v6/` |
| T15 | Glyph rule | every effect segment at least 24 px wide has its glyph; every AI row has its glyph | zero violations |
| T16 | Three-way separation | colour families: AI tokens, subject tokens, effect tokens, accent share no hex value | zero shared values; AI hues are not used by any subject token |
| T17 | Honesty text | "Impressions, not test scores" present whenever an effect card or its ghost frame is displayed (R-RICH, F-RICH, F-DEMO, F-HISTORY, F-MIN, F-PARTIAL); absent on R-EMPTY | present or absent as stated |
| T18 | Minimum-data display | `setMins` to several fake counts | progress rows show the right "N more weeks / lessons / ratings" and "... done"; bar lengths equal have / need; `aria-valuenow` correct; zero `[data-mark]`; no slashed circle element; "Try demo data" present and the only `.btn.primary` |
| T19 | Demo | tap "Try demo data" on F-MIN and R-EMPTY | state becomes F-DEMO / R-DEMO within 1 s on desktop and 3 s at 4x CPU throttle; SYNTHETIC ribbon visible; zero `localStorage` writes; real data byte-identical before and after; "Clear demo" restores My data; legend and mark sets identical to F-RICH |
| T20 | Demo tag by verdict | `setVerdict` each of ADOPT, KEEP-EXPERIMENTAL, DROP-FORECAST on demo and on real data with minimum met | demo: forecast marks drawn in all three; tag text "", "Experimental", "Illustration, model not validated"; real data: forecast marks drawn only for ADOPT and KEEP-EXPERIMENTAL; DROP-FORECAST gives F-HISTORY |
| T21 | Aria and tables | every chart has role img, non-empty aria-label equal to the template output for the fixture, a table toggle, and a table whose numbers equal the drawn values | pass on all charts; aria-label contains no digit pair like "6/8" |
| T22 | Keyboard and touch | tab order follows reading order; arrow, Enter, Esc on rows; hit targets | each row at least 44 px high; focus ring visible (`--focus`); chip announced in live region |
| T23 | Theme parity | same state in light and dark | same marks, same legend keys, same word count; no console errors; no network request |
| T24 | Row order and sorting | AI rows fixed order; By subject sorted by share then A to Z; effect rows All, A little AI, About half, Most of the lesson | order as specified |
| T25 | Threshold messages | fixture with a subject at 3 lessons, a row at 5 rated | "Need 2 more lessons" and "Need 3 more lessons" shown with the right N; no bar drawn for that row |
| T26 | Screenshots | every state, both viewports, both themes, plus three colour-vision simulations | stored under `app_tests/shots_v6/`; contact sheet reviewed by a human or the tester before sign-off |

## 12. Not changed and not claimed
The Log tab, History, Insights and Setup (apart from the renamed Demo data card), storage keys, export columns and the forecast model code are outside this design. Nothing here is a claim about real classrooms: every picture is teacher impressions, the demo is made up, and a forecast on real data appears only when the registered verdict allows it.
