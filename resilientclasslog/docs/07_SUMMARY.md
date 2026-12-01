# AI ResilientClassLog: a plain-language summary (updated after v4)

**SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.**

## What it is
Conservation scientists look for "resilient" coral reefs, the ones that avoid damage, resist it, or bounce back, and then protect the best 30% by 2030 ("30x30"). This prototype borrows that idea as a design metaphor for classrooms facing AI. It is not the coral study's method: the coral paper (a preprint we read in full) trains machine-learning models on about 45,000 field surveys and solves a spatial optimisation. We have no real-data model; our rules are our own.

The prototype looks for classrooms that show:
- **Avoidance:** deliberate stretches of AI-free work.
- **Resistance:** the teacher uses AI for prep and students' understanding stays steady.
- **Recovery:** a class flags a concern, then later things going well again.

It also tries to flag a "bleached" zone (heavy student AI use with weaker understanding, answered with support, never bans) and to shortlist a top-30% set of practices (a purpose, such as lesson planning, in a subject and grade band).

## What goes in, and the app
Input is the AI Class Log CSV export: 11 columns (date, class, grades 6-8 or 9-12, subject, who used AI, purposes, minutes saved, understanding impression, good/concern flag, note). Teacher-side, no student identifiers.

We built a **proposed v2 of the app** (not tested with teachers) with optional class context tags, resilience chips, minutes and understanding for every AI session, task type, and several sessions per class per day. The loader reads its extended export. The v2 app also has a **Resilience tab** that runs on the device and shows only the two parts that passed testing (a watch list and a practice shortlist), plus a clearly labelled **testing sandbox** that makes 100 fake classrooms in memory and prints what the tab finds against what was planted.

## What the fake-data tests showed
All data came from a generator we wrote, with patterns planted in it, so every test is partly circular. Criteria were fixed in advance and never loosened. Four rounds:

- **Round 1-2 (the 11 columns only):** the watch list worked (84% of flags correct, 68% of planted cases found, nothing on the no-pattern data) and the shortlist beat a random pick. Sorting classes into Avoidance/Resistance/Recovery failed (score 0.33 vs 0.70) and the resilience score tracked the planted truth only loosely (0.36 vs 0.60).
- **Round 3 (adding the new app fields):** class sorting improved a lot (+0.40) and the score a little (+0.10), and this held across tagging rates. The sorting gain depends on teachers using the chips. The score gain comes from the non-chip fields. The shortlist did not improve. The original pass targets still failed narrowly.
- **Round 4 (new shortlist method):** a per-group optimiser with an evidence gate and uncertainty penalty. It matched the truly best practices much better (overlap 0.47 vs 0.36 for the old method, near the estimated ceiling of 0.47) and selected nothing on the no-pattern data. But on classrooms it had not seen, it was no better than simply ranking by minutes saved (and less stable), and it still misses the original 0.50 target. Verdict: experimental, not ready for the app.

## What it does not show
Nothing about real classrooms: not that AI helps or harms learning, not that any teacher is good or bad, not that the labels mean anything in practice. Understanding is a teacher's impression, not a measure of learning. Gains in the fake-data tests depend on assumptions we made up, including how often teachers would tag things correctly.

## Where it stands
- Worth keeping for further work: the watch list, the paired minutes-and-understanding fields, and (conditionally) the Avoidance and Resistance labels.
- Experimental: Recovery, the resilience score, the v4 shortlist.
- Dropped for now: the v3 shortlist.

## Next steps for a real pilot
1. **3-5 teachers, 2-3 weeks** of normal logging: a feasibility check (does it load, is it usable, how much effort), not a test of effects.
2. Merge **anonymised exports**. Code class names, check notes for names, run the validator first.
3. Expect thin data. Trustworthy comparison needs roughly 100 classrooms; a small pilot can only test the workflow, and its labels should not be read as findings.
4. **Ethics and privacy:** approval from the school or district first, informed voluntary consent with the right to withdraw, school-approved storage, no student identifiers, and never use results to evaluate teachers or students or to justify bans.
5. Edit the hard-coded "SYNTHETIC" labels before showing any real-data output.

Full numbers: `docs/06_REVISE_RERUN_PUBLISH.md` (round 2), `docs/10c_V3_RESULTS.md` (round 3), `docs/11c_V4_RESULTS.md` (round 4). App: `docs/08_APP_V2_BUILD_NOTES.md`, `docs/05b_APP_CHANGES_PROPOSED.md`.
