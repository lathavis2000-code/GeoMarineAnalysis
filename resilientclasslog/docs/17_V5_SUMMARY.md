# V5 in one page: a visual AI Class Log with forecasts (plain-language summary)

**SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.**

## What was asked
Three things: a more visual interface (pictures before words), a model that predicts how much AI will be used in a teacher's classes and how well it seems to work, and a few new log questions to feed it.

## What we built
- **Two visual screens:** "Now" (how much AI is used, by subject and grade band, with charts) and "Forecast" (where usage and effect are heading, drawn as a band of likely values rather than one number).
- **New optional log questions:** one-tap answers on how much of the lesson students used AI, how it seemed to go, and how a quiz or project result compared with usual.
- **Two models:** an S-curve model for AI usage (slow start, rise, levelling off), and a dose-response model for effect (does more AI go with better or worse impressions?). Both give uncertainty bands and run on the teacher's own device.

## How it was checked
We planned first, then built, then had an independent tester try to break it. A debugger traced each problem to its cause, and a fixer repaired them (all decisions made on your behalf are logged in `docs/15d`). Finally we ran **one pre-registered test** on practice (fake) data. The pass/fail rules were written down before the run and not changed afterwards.

## The honest result
**All four forecast targets failed the pre-registered tests.**
- **Share of sessions with student AI use:** the gain over a simple "recent average" guess was +0.008 (4 weeks ahead), below the +0.02 needed, and not clearly different from zero. On data with no real trend, the model did worse than the simple guess (-0.032 against a limit of -0.01).
- **Share of "most of the lesson" use:** gain +0.019 at 4 weeks, again under +0.02; its probability checks (coverage and reliability) also failed.
- **Teacher impression of effect:** the best performer, with real skill over the simple guesses (+0.040 at 4 weeks, positive in all 5 fake worlds). But on no-effect data it falsely reported a dose-response pattern for 9 of 115 teachers (8%, limit 5%) and a false "helpful/in the way" label in 9 of 65 cells (14%, limit 10%).
- **Quiz/project result:** no usable skill (+0.012 at 4 weeks) and its forecast almost never had enough data to show (1 case out of 1,579).

So the app **shows what has been logged as charts and does not show forecasts**; the Forecast screen says "not available".

## What that means
The prediction goal is **not met yet**. Likely reasons: teacher impressions carry limited signal, the data per teacher is small (about 12 sessions per block), and our own generator may not resemble real classrooms. The near miss on impressions is partly circular, because our generator makes impressions depend on stable class and teacher traits.

## What we learned and what is reusable
- The visual interface and new log questions, which work without forecasts.
- Tested model code and the honest gating that switches forecasts off when they have not earned trust.
- A clear negative result: in this design, an S-curve forecast did not beat a simple recent average.

## What would be needed to try again
Real longitudinal logs from a pilot (many teachers, a full school year) with ethics approval; more informative inputs such as quiz results kept separate from impressions; different model families; or lowering the ambition to descriptive trends only.

## Main caveats
All data is synthetic. Impressions are not test scores. Results show association, not causation. Only 5 fake worlds of 60 teachers were used.

## Deeper docs
- `docs/13_V5_PLAN.md`: what was planned and how targets are defined.
- `docs/14_V5_DESIGN.md`: screens, charts and colours.
- `docs/14b_V5_PREREGISTRATION.md`: the pass/fail rules, fixed before the test.
- `docs/15b_V5_TEST_REPORT.md`: independent testing and defects found.
- `docs/15c_V5_DEBUG_REPORT.md`: root causes of those defects.
- `docs/15d_V5_FIX_LOG.md`: fixes, and decisions taken on the user's behalf.
- `docs/16_V5_RESULTS.md`: the full numbers of the single test.
- `docs/07_SUMMARY.md`: the earlier (v4) summary this builds on.
