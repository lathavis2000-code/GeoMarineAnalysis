# AI ResilientClassLog: validation plan for a real pilot (draft)

**Status: draft proposal. Nothing here has been run, approved or agreed with any school. All thresholds are proposals to be agreed with the school or district and an ethics reviewer before any data is collected. Everything we have tested so far used synthetic data we generated ourselves.**

## 1. The question
The Resilience tab shows, per subject and grade band, one verdict: "AI is helping", "Mixed", "Watch" or "Not enough data yet". It is built only from teacher impressions in the log. The plan asks three separate questions:
1. **Usable?** Do teachers log consistently and understand the verdict cards?
2. **Credible?** Does a verdict agree with independent evidence about learning in the same subject and grade band?
3. **Stable?** Does a verdict hold up on classrooms and weeks the tool has not seen?

It does **not** ask whether AI causes better or worse learning. The logs cannot answer that (see section 7).

## 2. Stages (each must pass before the next)
| Stage | Who | Length | What it can show |
|---|---|---|---|
| A. Feasibility | 3-5 teachers, one school | 2-3 weeks | Does the app load and export, how much effort, are cards understandable? No claims about effects. |
| B. Calibration | about 20-30 teachers, 2-3 schools | one term | Are verdicts stable week to week? Do teachers say they match reality? First look at outside evidence. |
| C. Validation | about 100 classrooms, several schools and districts | one to two terms | Whether verdicts agree with outside evidence, on classrooms held out from any tuning. |

The figure of about 100 classrooms is a rough planning number, not a calculated sample size. A proper power calculation should be done before Stage C, using the Stage B data.

## 3. Outside evidence to collect (class-level only, no student identifiers)
- **Matched assessment results** for the same subject and grade band: for example class average on a common quiz, project rubric or unit test, before and after AI use patterns change, or compared with parallel sections that did not use AI. Collected as class-level aggregates by the school, not by the app.
- **Teacher check-in** at the end of each period: for each card, "does this match what you see?" (yes / partly / no), plus one open comment without student names.
- **Optional observation rubric** completed by a colleague or coach for a sample of lessons (how students used AI, whether they could explain their work).
- **Context** already planned: class size, share of students with learning plans, district AI policy, testing pressure.

The app does not collect assessment results today. Proposed additions (not built): "quiz" and "project" task types and a "result vs usual" chip. These would need the loader's allowed task-type list widened.

## 4. What would count as the tool being right (to be pre-registered before Stage C)
Fix these in writing before looking at Stage C data. Suggested starting points, to be agreed:
- **Agreement with teachers:** at least about two thirds of cards judged "yes" or "partly" by the teacher, with "no" for fewer than about one in five.
- **Agreement with assessments:** classes in "AI is helping" groups should show a better matched-assessment trend than "Watch" groups, with an interval for the difference that excludes zero, after adjusting for subject, grade band, class size and prior results.
- **Stability:** a verdict should not flip between consecutive windows of similar data more often than a stated limit, and should replicate on held-out classrooms.
- **No false alarms on quiet data:** in groups with too little data the tool must say "not enough data yet", not give a verdict.

## 5. What would count as the tool being wrong
Drop or redesign a part if, on held-out classrooms:
- verdicts agree with the outside evidence no better than chance or no better than a simple baseline (for example "share of sessions rated helped" on its own, or teacher time saved);
- verdicts are mostly unstable, or mostly contradicted by teachers;
- "Watch" cards mainly fire in small or thin groups, which would mean noise is being mistaken for signal.
Report misses and failures with the same prominence as successes. If the verdicts fail, the correct output is "teacher impressions alone are not enough", not a revised threshold chosen after seeing the data.

## 6. Analysis rules
- Write the analysis plan, thresholds and exclusions before each stage's data arrives, and keep it unchanged.
- Split by classroom (and by school where possible), never by session. Tune only on a designated development set. Evaluate once on the held-out set.
- Compare against simple baselines, not only against zero.
- Handle missing data openly: say how many sessions lack impressions and how that affects each card.
- Check bias: teachers who log more may differ from those who log less. Report who dropped out.
- Keep the synthetic sandbox, with its planted answers, only for software testing. Never mix its output with real results.

## 7. What this plan cannot show
- **Not causation.** Even good agreement shows an association. Whether AI improved or harmed learning needs a comparison design, for example staggered introduction across similar classes, and its own ethics review.
- **Impressions are biased.** Teachers may rate AI use more kindly or more harshly for reasons unrelated to learning. Outside assessments reduce this but do not remove it.
- **Short windows.** One or two terms cannot show lasting effects on learning.
- **Generalisation.** Results from the pilot schools may not carry to others.

## 8. Ethics, privacy and consent
- Obtain approval from the school or district and, where required, an ethics board before collecting anything.
- Teachers take part voluntarily, with informed consent and the right to withdraw and have their data removed.
- The app keeps logs on the teacher's device. Merge only anonymised exports, with class names coded and notes checked for names. No student identifiers anywhere.
- Store merged data only on school-approved systems. Share only class-level or de-identified results.
- Results are never used to evaluate or rank teachers or students, or to justify banning AI.
- Remove the hard-coded "SYNTHETIC" labels only for real-data output, and keep a visible "not validated" note until Stage C is passed.

## 9. Deliverables
- Stage A: usability findings and a list of app fixes.
- Stage B: stability results, teacher agreement rates, a go or no-go for Stage C, and the pre-registered Stage C analysis plan.
- Stage C: a short report with all pre-registered results, including failures, plus the full limitations list above.

Related documents: `docs/07_SUMMARY.md`, `docs/08_APP_V2_BUILD_NOTES.md`, `docs/10c_V3_RESULTS.md`, `docs/11c_V4_RESULTS.md`.
