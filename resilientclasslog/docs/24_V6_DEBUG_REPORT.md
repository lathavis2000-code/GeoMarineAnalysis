# 24 V6 DEBUG REPORT (debugger)

SYNTHETIC DATA. Research prototype, not validated. Scope: defects 23-01 ... 23-15 and the strict xfail (23-12) of docs/23. Nothing in `src/`, `starter/`, existing tests or docs 20-23 was changed. Seeds 7101-7105 / 7199: not run, not read (no `--final`; `data_v6/eval` only listed by name). Scripts and outputs: `debug_v6/` (`lib.mjs`, `words.mjs`, `proto_cutlist.mjs`, `matrix.mjs`, `matrix_shipped.json`, `d12_repro.py`, `probe.mjs`). The container restarted mid-task; every number below was re-run after the restart (words.mjs, proto_cutlist.mjs, d12_repro.py, pytest of the xfail). `matrix_shipped.json` is the pre-restart output of `matrix.mjs` (96 cells, 11 contradictions); it was not re-run after the restart, only re-read.

## 1. Classification and root cause

| Id | Class | Root cause (evidence) | Fix, ranked honest first | Effort |
|---|---|---|---|---|
| 23-01 | code bug + design flaw | `viewForecast`: `state = "F-HISTORY"` is decided from the usage verdict alone (`!sd.synth && !allowed(vu)`); headline "No forecast yet" and the message come from that state, while chart B is drawn from `f.mix`/`allowI` independently. The page-level tag (`f.tag`) also mixes the two targets. `matrix.mjs`: 96 cells, 11 contradictory cells: fresh data with use unset/DROP and imp KEEP/ADOPT (4 cells: F-HISTORY, "No forecast yet", chart B draws Next 4/Next 8, in two of them under an "Experimental" tag), plus 7 ADOPT-usage cells with no ribbon (23-09). Section 14 of 20b is per target, so the intended behaviour is per chart. | Per-chart state, section 2. Derive every text from what was drawn (`U`/`f.mix` null or not), never from the verdict. | M, 3-4 h with tests |
| 23-02 | design flaw (metric) + code (text) | Re-counted: strict (every visible word except numeric ticks) R-RICH 61, R-DEMO 67; tester rule (no `.ax`) 47 / 53; coder rule (no `.ax`, repeated "Need N more lessons" once) 44 / 50. The designer's 3.1 excluded teacher labels and de-duplicated templates; the user's "35 to 50 words per page" has neither exception. | Strict rule + cut list, section 3. | S, 1-2 h |
| 23-03 | code bug | Headline counts all student-AI lessons (`st.ai`), including "amount not recorded" (`cnt.ux`), but the fifth-to-sixth row is only in aria: bars sum 91 %, headline 5 of 10 (51 %). Aria for subjects drops "percent" for i > 0 ("Arts 54 of 35"). | Show a sixth row "Unknown" (1 word, only when ux > 0) so bars total 100 % and 9+13+20+9 = 51 % = the headline; aria always "54 percent of 35 lessons". | S, 45 min |
| 23-04 | code bug | Segment label printed whenever bar width > glyph width; a 3-char label needs about 24 px. | Print a label only if segment width >= text width + 6 (estimate 7 px/char); otherwise leave it to the tap chip and table. | S, 30 min |
| 23-05 | code bug (cosmetic) | y tick "100%" anchored at negative x, overflow visible. | Add 12 px left padding inside the viewBox (shift plot) or `text-anchor:start` inside the plot. | S, 20 min |
| 23-06 | honest limitation | Nine hues cannot be fully separable under CVD; names are direct labels. | Document; no change. Optional later: cap at 6 subject colours plus "Other". | none |
| 23-07 | none | reserved | | |
| 23-08 | test over-demand | R-EMPTY shows no impression, so the line is not needed. | No change; adjust the test to scope the honesty line to states that show ratings. If the owner wants it everywhere: +4 words (R-EMPTY 19 to 23, still < 35 by design DD8). | S |
| 23-09 | design gap | `permission()` ribbon is `verdict === "KEEP-EXPERIMENTAL"` only; ADOPT for a baseline product draws with no ribbon although 20b 15.5 says ADOPT is impossible for it. | Section 4. | S, 45 min |
| 23-10 | code hygiene | `RCLApp.setVerdict` and writable `RCL6_CONSTANTS.VERDICT`. | Section 6. | S |
| 23-11 | code bug | Title/banner say v5; `<html>` has no `lang`; the `<title>` sits in `<body>` (page wrapper). | `lang="en"`, v6 title and banner text; word count unchanged (banner is `nav`-external text "Research prototype" in the visual screens). | S, 15 min |
| 23-12 | honest limitation (latent API inconsistency) | `m1_alpha` uses `w @ cnt[:t_now+1]`; for o > T the slice has T rows, `w` has o. `d12_repro.py`: o = 12 (= T) ok, o = 13, 14 raise `matmul ... (size 12 is different from 13)`. Registered run only uses o <= T. | Do NOT edit `forecast_v6.py` before the registered run (changes the src hash that 20b section 13 reports). After the run: zero-pad `cnt` to `t_now+1` rows in `predict` (as `data_volume` and the JS port do), turn the strict xfail into a normal test, and disclose the hash refresh. | S, 30 min, deferred |
| 23-13 | design flaw (guard) | `check_amendment_m` checks only 3 v5 files, though the frozen JSON already carries `sha256_src` for all 34 files of `src/rcl`. | Section 5. | S-M, 1.5 h |
| 23-14 | code (copy) | "Not validated yet" implies pending validation; v5 failed and the dev rehearsal gives DROP for both F6 targets. | "No forecast available" (section 2). | S |
| 23-15 | design gap | `nowWeek = max(clock week, last logged week)`, so a clock before the data cannot go stale. | If the last lesson date is more than 7 days after the device date, treat the data as not fresh with reason "clock": F-MIN text "Check the date on this device." (6 words, replaces the 7-word stale line). | S, 45 min |

## 2. 23-01: intended behaviour, state logic, copy

Intended: the two charts have separate verdicts and separate gates (20b 14: "Applies per target x horizon"). A DROP chart shows its logged history and says a forecast is not available; the other chart may forecast. Nothing on the page may say "no forecast" while a forecast mark is drawn, and no tag may sit on a card that draws no forecast.

Logic (single source of truth: what the model returned, not the verdict):

```
cardState(chart) =
  FC    if usage/mix object is non-null           (verdict allowed AND gate met AND fresh, or demo)
  HIST  if not demo and verdict not in {ADOPT, KEEP}   (unset == DROP)
  WAIT  otherwise (allowed verdict, data short)   ; sub-reason thin | stale | clock
cardTag(chart) = "Experimental" if FC and (verdict == KEEP or product is baseline)   [real data]
pageHeadline = f(A, B):
  A=FC or B=FC : both FC -> "Forecast from recent weeks"; A only -> "AI use forecast from recent weeks"; B only -> "Ratings forecast from recent weeks"
  none FC, some WAIT -> "Not enough data yet"
  none FC, all HIST  -> "No forecast available"
data-state: F-RICH if any FC; F-MIN if none FC and any WAIT; F-HISTORY only if all HIST; F-PARTIAL = A FC, B WAIT.
```
Invariant for the test (replaces the 64-cell oracle): headline contains "forecast" without "No" <=> some forecast mark exists in the DOM; `Experimental` tag present on a card <=> that card has forecast marks and verdict KEEP/baseline. Legends are already generated from drawn marks (`drawnKeys`), so legend vs mark cannot diverge.

Per-chart cell copy (real data). v = card verdict class: none (unset or DROP), KEEP, ADOPT; for chart A ADOPT is treated as KEEP (baseline product, section 4).

| Card | Verdict | fresh, gate met | stale | thin | no lessons |
|---|---|---|---|---|---|
| A (AI use) | none | history only, line "No forecast. Logged data only." | same | same, no progress bars (nothing to unlock) | empty frame, same line |
| A | KEEP or ADOPT | history + forecast + range; tag "Experimental"; legend Logged / Recent average / Likely range / Now | progress card "Log a lesson this week or last week." (+ "Check the date on this device." if clock) | progress bars, "Log lessons each week. Bars fill up." | progress bars at zero |
| B (How it may seem) | none | title "How it seemed", Logged row only, line "No forecast. Logged data only." | same | same (no progress) | same |
| B | KEEP | title "How it may seem", Logged + Next 4 + Next 8, tag "Experimental" | progress card | "N more ratings" bar (F-PARTIAL) or the three bars | zero bars |
| B | ADOPT | same, no tag | same | same | same |

Page level composition (A x B) is obtained from the headline function above, e.g. use DROP, imp KEEP, fresh: headline "Ratings forecast from recent weeks"; card A "How it seemed" style history with "No forecast. Logged data only."; card B forecast with "Experimental". Use KEEP, imp DROP: "AI use forecast from recent weeks"; B history. Both none: "No forecast available" plus "Try demo data" (real data only). Demo: unchanged from the shipped rule (SYNTHETIC + page tag "Illustration, model not validated" when either verdict is not KEEP/ADOPT, else "Experimental"), always both FC; the headline becomes "Forecast from recent weeks".

Word effect (strict, my counter, selector excluded): F-HISTORY 36 -> 36 (headline 3 stays, the 7-word message is replaced by two 3-word card lines "No forecast." is 2 words; use "Logged data only." 3 words), F-RICH 35 -> 36, F-DEMO 44 -> 45; all in 35-50.

## 3. 23-02: counting rule and cut list

Rule (default, reversible): count every whitespace token containing a letter that is visible in the screen body: SVG text, tags, ribbons, legends, buttons, row and subject labels (teacher data included), the selected value of a menu. Exclude only the tab bar, tokens without letters (numbers, %, "6-8"), the printed "Now" tick and other axis tick labels, aria/sr-only text, closed sheets, hidden data tables, toasts. No de-duplication of repeated templates: a reader reads "Need 2" twice. Honest caveat: teacher-written labels make the count data-dependent; the guarantee below holds for up to 5 subject rows, so show at most 5 subject groups (largest by lessons) and put the rest in the table behind the toggle ("+4 more" would add a word; omit it).

Measured (`words.mjs`, 390 px, fixtures "rich" and demo, selector excluded): strict R-RICH 61, R-DEMO 67, F-RICH 35, F-DEMO 44, F-HISTORY 36, F-MIN 30, F-PARTIAL 26. After the cut list below (`proto_cutlist.mjs` on a copy in the scratchpad; starter untouched): strict R-RICH 49, R-DEMO 52.

Cut list (R-RICH 61 to 49):
1. "Teacher only" to "Teacher" (-1); "About half" to "Half" in both cards (-2).
2. "How it seemed" rows "All / A little AI / About half / Most of the lesson" to "All / A little AI / Half / Most" (-4).
3. "Subject and grade" to "By grade" (-1); "By subject" to "Subjects" (-1).
4. "Need N more lessons" to "Need N" on both cards (-4). Full sentence stays in aria, tap chip and table.
5. Demo chrome: remove the "My data / Demo" switch (-3; the SYNTHETIC ribbon already names the mode, "Clear demo" returns to My data).
Result R-DEMO 52, i.e. 2 words over. Achievable options: (a) "Clear demo" as icon-only with a visible tooltip: 50, zero headroom; (b) accept 52 for the testing-only demo view and report it as a known exceedance; default (b), because an unlabeled icon contradicts "clear vocabulary" (owner decision, reversible). The new 23-03 row "Unknown" adds one word to states with unrecorded amounts (R-RICH 50). Not achievable: R-RICH under 50 with 6-9 subjects without the 5-row cap; R-EMPTY/F-MIN/F-PARTIAL stay below 35 by design DD8 (the limit then is "at most 50").
Other tabs (Setup 288, Log, History, Insights) were never in the redesign scope; owner decision whether the user's "per page" means every tab. Default: the two visual screens only, stated in the summary.

## 4. 23-09: ribbon and label logic

Rule: the ribbon is a property of the product, not of the verdict. `tag(card) = "Experimental"` when real data, the card draws a forecast, and (verdict == KEEP-EXPERIMENTAL or `isBaselineProduct`). ADOPT on a baseline product is clamped to KEEP in `permission()` and `displayForecast()` (defence in depth; the registered block should never contain it). Per product: V-USE (F6): always Experimental on real data; headline/legend name it "Recent average". V-IMP (M2b): ADOPT shows no ribbon (per 20b 14), KEEP shows Experimental. Demo: unchanged (SYNTHETIC always; page tag by weakest verdict). Test: set `use` ADOPT on the rich fixture, expect the tag.

## 5. 23-13: what `--final` should pin
Add, all checked before anything is generated or read: (1) every file in the frozen `sha256_src` map (34 files, not only the 3 v5 ones); (2) a `results_v6/dev/freeze.json` written at freeze time with the sha256 of `docs/20b_V6_PREREGISTRATION.md` (cannot live inside 20b itself), of `starter/ai_class_log_v6_proposed.html`'s three `rcl6-*` scripts except the `rcl6-registered` block, and of `tests/golden_v6/golden_v6.json`; (3) a data manifest of `data_v6/eval` (sorted relative paths with sha256, hash of that list) written by `generate --v6 --final` and compared at analysis; this reads bytes only inside the guarded run; (4) refusal if `results_v6/final` already exists; (5) print all pins into the output header for docs/26. Order: 23-12 and any other `src/` edit first (with a disclosed amendment), then re-freeze, then run. Any fix round that edits `src/` must refresh the pins and say so; silent edits become impossible.

## 6. RCLApp.setVerdict hook
Keep the testing hook, make accidental use impossible: freeze `RCL6_FROZEN` and `RCL6_CONSTANTS`; the hook writes to an overlay `V6.testVerdict` that is honoured only when the page was opened with `?rcltest=1` (tests add it), and while active every screen shows a persistent banner "Test setting, not a registered verdict" (6 words, test mode only). Registered verdicts stay solely in `rcl6-registered`. Alternative (cheaper, default if the owner wants no change): document in 22b that console access is out of scope. Effort S, 1 h.

## 7. Flat-forecast presentation
The frozen products are flat by construction (F6 = Beta(1,1) + last 6 weeks; M2b = decay-weighted mean with half-life 12 weeks, so "Next 8" is nearly "Next 4"). Honest presentation: call it what it is. Chart A: headline "If recent weeks continue" (4 words) and legend "Recent average" instead of "Forecast"; a direct label at the line end "Last 6 weeks, carried forward" only in the tap chip and table (not visible words). Band: tap chip and (i) sheet say "Likely range: where the next 4 weeks will probably land, 8 times in 10; it is the range of the 4-week share, not of one week." Chart B: rows "Next 4 weeks / Next 8 weeks" with table caption "Past ratings, newer weeks count more" (replaces "recent weeks, carried forward", which overstates recency for a 12-week half-life, tester section 6). (i) sheet line: "This is not a prediction of AI's effect. It repeats what was logged recently." Optional (owner): when Next 8 equals Next 4 to the rounded percent, show one row "Next 4 and 8 weeks" (saves clutter, -2 words). Word effect: F-RICH +2.

## 8. Verdict-state matrix (shipped behaviour, `matrix_shipped.json`; expected copy is in section 2)

Shipped (strict words, no selector). `U`=usage verdict, `I`=ratings verdict, fresh rich data:
| U \ I | unset | DROP | KEEP | ADOPT |
|---|---|---|---|---|
| unset / DROP | F-HISTORY, A hist, B hist | same | F-HISTORY "No forecast yet" + Experimental tag, A hist, **B forecast** (BUG) | same without tag, **B forecast** (BUG) |
| KEEP | F-RICH Experimental, A fc, B hist | same | F-RICH Experimental, both fc | both fc, Experimental |
| ADOPT | **no tag** (23-09) A fc, B hist | same | Experimental (from imp), both fc | **no tag**, both fc |
Stale, thin, no data: F-HISTORY for unset/DROP usage (even when imp KEEP: ratings progress hidden, acceptable only after the fix shows B as WAIT), F-MIN for KEEP/ADOPT usage in every column; partial: usage allowed + imp KEEP/ADOPT gives F-PARTIAL, imp unset/DROP gives F-RICH with B history; demo: always F-DEMO, both forecasts, tag "Illustration, model not validated" unless both verdicts KEEP/ADOPT. After the fix the same table is produced by the headline function of section 2 (e.g. unset/DROP x KEEP fresh: "Ratings forecast from recent weeks", A history, B forecast + Experimental).

## 9. Ordered fix list
1. 23-01 per-chart state and headline (M, owner decision: none; default as section 2, reversible).
2. 23-09 ribbon clamp (S) together with 1.
3. 23-02 strict count and cut list; owner decision on R-DEMO 52 vs icon-only (default 52, documented) (S).
4. 23-03 Unknown row and aria (S).
5. 23-14 copy, 23-11 title/lang, 23-04/05 label and tick fixes (S each, total 1.5 h).
6. Flat-forecast copy (S, needs owner nod on "If recent weeks continue").
7. 23-15 clock rule (S).
8. 23-10 hook gating (S, owner may choose "document only").
9. 23-13 guard pins and freeze file (S-M), then re-freeze, then the registered run.
10. 23-12 after the run, with disclosed hash refresh (S). 23-06, 23-08: no change.
Owner decisions (defaults are reversible): R-DEMO 52 vs icon-only; scope of "per page" (two screens vs all tabs); hook gating vs documentation; headline wording; deferring 23-12 past the run.
