# V6 in one page (plain-language summary)

**SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.**

## What was asked
Clearer, more visual screens with 35 to 50 words each; legends that match the charts; different colours for different subjects; no overlapping charts; a clear "minimum data" rule for forecasts; and a demo-data button when real data is thin. Plus a model that forecasts how much AI is used and how well it seems to work.

## What was built
- **Resilience screen:** labelled bars for AI in lessons (no pie, no hatch patterns), one colour per subject with the name on every bar, a clear "How it seemed" chart (Helped, Same, Got in the way with matching symbols) and a "By grade" chart that says "Need N more lessons" where data is thin.
- **Forecast screen:** two charts, each with a legend built from exactly what is drawn: AI use (Logged, Recent average, Likely range, Now) and How it may seem (Logged, Next 4 weeks, Next 8 weeks).
- **Minimum data:** progress bars in plain words ("6 more weeks"). Frozen rule from practice data: effect forecast needs 10 weeks logged, 15 lessons in the last 8 weeks and 15 rated lessons in the last 12 weeks, with a lesson logged this week or last.
- **Demo:** a "Try demo data" button makes a made-up teacher in memory only, with a red SYNTHETIC ribbon, never mixed with real data.
- **Checked:** words counted per screen, legend-to-mark matching both ways, no overlaps, contrast, colour-blind simulations, and every verdict combination (1,536 cases) with no contradictions. Strict word counts: Resilience 49 (52 in the demo), Forecast 39 to 45. The demo screen is 2 words over the 50 limit; the counting rule was not bent to hide it.

## The honest result (one pre-registered test on fresh made-up data)
| Forecast | Result |
|---|---|
| How helped / same / got in the way (4 and 8 weeks) | **Keep, experimental.** Gain over the best simple baseline is tiny (+0.005), in 5 of 5 worlds. Honest bands, no false alarms on the no-pattern world. |
| Share of lessons with student AI use | **4 weeks: keep (baseline product). 8 weeks: dropped.** The 4-week forecast is just "recent weeks carried forward". It cannot show skill. |
| "Most of the lesson" use | **Dropped.** It failed the no-pattern check and reliability. |

No trend arrows or "AI helps" claims are enabled. On real data the app draws a forecast only if its verdict allows it and the data minimum is met. Otherwise it shows what was logged.

## What this means
- You now have a clearer, more honest app. The forecasts that survive are simple, flat "recent average" forecasts with a likely range. They are **not** a prediction of AI's effect.
- The prediction goal is **only weakly met**. Whether any forecast helps real classrooms needs real data from a pilot.
- The test data come from our own generator, so results are partly circular.

## Decisions taken on your behalf (all logged in docs/25 and docs/20b, reversible)
Amendments A4 and A5 and an integrity freeze (made before the registered data were analysed), the flat recent-average product, a word limit applied to the two visual screens only, and a test hook hidden behind `#rcltest`.

## Not done / open
- Known edge-case bug 23-12 deferred until after the run (needs a disclosed hash refresh).
- Two accessibility and two colour-blind tests still fail by known limits (names carry subject identity).
- Heavy-use has no screen.

## Next step
A real pilot (see docs/18 and docs/19) with ethics approval.

Details: `docs/26_V6_RESULTS.md` (results), `docs/20b_V6_PREREGISTRATION.md` (rules), `docs/21_V6_DESIGN.md` (design), `docs/25_V6_FIX_LOG.md` (fixes), `docs/25b_V6_POST_RUN_NOTES.md` (final changes).
