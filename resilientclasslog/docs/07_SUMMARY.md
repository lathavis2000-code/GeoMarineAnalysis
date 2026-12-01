# AI ResilientClassLog: a plain-language summary

**SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.**

## What it is
Conservation scientists find "resilient" coral reefs, the ones that avoid damage, resist it, or bounce back, and then protect the best 30% by 2030 (the "30x30" goal). This prototype borrows that approach for classrooms facing AI. It looks for classrooms that show:
- **Avoidance:** long stretches of deliberately AI-free work.
- **Resistance:** the teacher uses AI for prep, and students' learning stays steady.
- **Recovery:** a class flags a concern and then flags things going well again.

It also gives each class a resilience score and picks a "top 30%" portfolio of practices (a purpose, such as lesson planning, in a subject and grade band). It flags a "bleached" zone: heavy student AI use where teachers report worse understanding. The suggested response there is targeted professional development, not bans.

## What goes in
The real AI Class Log CSV export: 11 columns (date, class, grades 6-8 or 9-12, subject, who used AI, purposes, minutes saved, understanding, a good/concern flag, a short note). It is teacher-side and has no student identifiers. The tool checks the file and rejects bad rows. Everything else is worked out from those columns.

## What the fake-data tests showed
All data was made by a model we wrote, with a pattern planted in it. The tests only show whether the tool can find what we hid. Criteria were set in advance and never loosened. Five fake datasets plus one with no pattern:

- **Did well:** the "bleached" zone (84% of flags correct, 68% of planted cases found, no false alarms on the no-pattern data). The practice portfolio beat random picks in all 5 datasets. Rankings did not swing with different weightings.
- **Failed, plainly:**
  - **Sorting classes into Avoidance/Resistance/Recovery.** Score 0.33 against a 0.70 target. When it flags a class it is usually right, but it misses most of them.
  - **The resilience score.** It follows the planted "true resilience" only loosely (correlation as low as 0.36 against a 0.60 target).
  - **Portfolio overlap with the ideal picks:** 0.44 against 0.50.
  - **No-pattern check:** 0.305 against a limit of 0.30, a very narrow miss.
- **Weak:** the portfolio is only barely better than simply ranking by minutes saved. The app records minutes only for teacher use and understanding only for student use, so each practice is scored on one measure.
- Adding extra class details (class size, policy and so on) helped a little (0.33 to 0.44) but did not fix the sorting.

An earlier version also failed on the sorting and the score. The code and the fake-data generator were tuned together on practice datasets, so finding planted patterns is partly circular.

## What it does not show
Nothing about real classrooms. It does not show that AI helps or harms learning, that any teacher is good or bad, or that the labels mean anything in practice. Understanding in the log is a teacher's impression, not a measure of learning.

## Proposed app changes (not made; the app owner decides)
- Add one-time, coarse class tags (class size, IEP share, district policy, testing pressure, prep time, device access). Keep them optional and class-level.
- Add optional tags for AI-free-by-design, redesigned assessment and "tried a new workflow", plus a "resolved the earlier concern?" question.
- Record both minutes saved and understanding for every AI session, add a task type, and allow more than one session per class per day.

## Next steps for a real pilot
1. Recruit **3-5 teachers** for **2-3 weeks** of normal logging. This is a feasibility check (does the data load, is it usable, how much effort), not a test of effects.
2. Collect **anonymised CSV exports** and merge them into one file. Remove or code class names and check notes for names. Run the validator first.
3. Expect thin data: the tool compares classes with peers and needs roughly 100 classrooms to be trustworthy. A pilot of this size can only test the workflow, and the labels should not be taken as findings.
4. **Ethics and privacy:** get ethics and school or district approval before collecting anything. Use informed, voluntary consent, with the option to withdraw. Keep data on school-approved storage and keep the logs free of student identifiers. Never use results to evaluate teachers or students, or as grounds for bans.
5. Edit the hard-coded "SYNTHETIC" labels before showing any real-data output.

Full numbers: `docs/06_REVISE_RERUN_PUBLISH.md`. App proposals: `docs/05b_APP_CHANGES_PROPOSED.md`.
