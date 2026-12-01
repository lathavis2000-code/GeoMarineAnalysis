# AI ResilientClassLog: longitudinal pilot plan with real data (draft)

**Status: draft proposal. Nothing here has been run, approved or agreed with any school, district or ethics board. All sizes, thresholds and dates are planning figures to be agreed with those parties first. Every result so far (docs 06, 10c, 11c, 16) comes from synthetic data we generated ourselves. The v5 forecasting models failed their pre-registered tests on that synthetic data (all four targets DROP-FORECAST, docs/16), so nothing in this plan assumes forecasts will work. It is designed to find out.**

Builds on: `docs/12_VALIDATION_PLAN.md` (validation questions and outside evidence), `docs/14b_V5_PREREGISTRATION.md` (forecast scoring rules), `docs/16_V5_RESULTS.md`, `docs/17_V5_SUMMARY.md`.

## 1. What the pilot is for
Questions, in order of how safely they can be answered:
1. **Usable and complete?** Do teachers keep logging for a school year, and is the data good enough (completeness, drop-out, taps per session)?
2. **How much AI is used, and how does it change over time?** Descriptive trends by subject and grade band, including the effect of recorded school-rule changes.
3. **Do teacher impressions of "how it seemed" line up with independent outcome data** (class-level assessment results)? This is the first real test of whether the effect side of the app means anything.
4. **Can usage and effect be forecast better than simple baselines on real data?** A fresh, separately registered test. The synthetic result does not transfer either way.

It does **not** ask whether AI causes better or worse learning. Logs plus assessments show association. A causal question needs a comparison design (section 9, optional) and its own ethics review.

## 2. Design at a glance
A multi-school cohort of teachers logging weekly with the v5 app for one full school year, with class-level outcome data collected by the school, in three gated phases.

| Phase | Who | Length | Purpose | Gate to continue |
|---|---|---|---|---|
| 0. Setup and feasibility | 3-5 teachers, 1 school | 4 weeks | Install, consent flow, export and merge pipeline, taps per session, comprehension of the visuals | Data loads and merges with 0 loader errors; median logging effort acceptable to teachers; no privacy incident |
| 1. Baseline cohort | about 30 teachers, 3 or more schools | 12-14 weeks (one term) | Completeness, drop-out, descriptive trends, first agreement with assessments, inputs for a proper power calculation | At least about 70% of enrolled teachers still logging at 4 weeks; at least about 60% of expected class-weeks logged; assessment data arriving for most classes |
| 2. Full pilot | about 60-100 teachers, several schools and districts | at least 36-40 weeks (a full school year) | Registered tests of questions 2-4 on held-out classrooms | Pre-registered rules in section 6 |

Why these numbers: the synthetic experiment used 60 teachers x 3 classes x 40 weeks with 25% drop-out, and the forecast gates need at least 12 logged weeks and about 40 sessions per group (docs/14b). The figures above are **planning numbers, not a power calculation.** Phase 1 data feed a real calculation before Phase 2 is committed.

## 3. What gets collected
**From the app (teacher device, weekly export, no student identifiers):**
- the v5 22-column log: AI use, purposes, minutes saved, understanding impression, flags, task type, how much of the lesson students used AI, quiz/project result vs usual and its basis, and school-rule-change events;
- the optional class context file (class size, learning-plan share, district policy, testing pressure, prep deficit, device access), coded by class.

**From the school (class-level only, not from the app):**
- results on common assessments by unit or month (class averages and spread, no names), matched by subject and grade band;
- calendar facts: term dates, testing windows, AI-policy changes, major disruptions;
- optional: a short colleague observation rubric for a sample of lessons.

**From teachers:**
- a brief end-of-term check-in on each card shown by the app ("matches what I see: yes / partly / no") plus one free-text comment without student details;
- a short exit interview on burden, trust and clarity of the visuals.

**Principle:** the "result vs usual" chip is memory-based and self-reported, so it never counts as outcome evidence. Outside assessments do.

## 4. Pipeline
1. Teachers export weekly (22-column CSV and, once per term, the context CSV). The app's validator runs first.
2. A coordinator receives exports through the school-approved channel. Class names and teacher IDs are replaced by study codes before anything is merged. Notes are screened for names and removed if present.
3. The research loader reads all files and writes one merged, versioned dataset plus a load report (rows rejected, warnings). Nothing is hand-edited.
4. Assessment results are joined at class level by study code, with their dates.
5. Data are stored on school-approved systems with access limited to named analysts. Raw exports are deleted after the retention period agreed in consent.

## 5. Logging protocol (keep the burden low)
- Aim for every teaching day, but accept partial weeks. "No AI" is one tap.
- Teachers answer the new chips only when they are relevant. The design estimate is 0.4-0.7 extra taps per session.
- Teachers record AI-free sessions normally. If they run a deliberate AI-free comparison for a unit, they mark it, so it can be used as a comparison only if it was planned that way (see section 9).
- A fixed monthly reminder, not daily nudges, so reminders do not themselves change behaviour.
- Teachers can pause and resume. Gaps of 4 or more weeks restart the history for forecast gating, as the model rules say.

## 6. Analysis plan (to be registered before Phase 2 data are examined)
**General rules.** Write the plan, thresholds, exclusions and primary metrics before Phase 2 data arrive, and keep them unchanged. Split by classroom (and by school where possible), never by session. Tune only on Phase 1 data. Evaluate once on Phase 2 held-out classrooms. Report every failure with the same prominence as every success.

**Descriptive (question 2):** weekly usage by subject and grade band, student-use intensity mix, with uncertainty bands. No forecast claims.

**Agreement with outside evidence (question 3), registered primary test:**
- Hypothesis: classes whose impressions are net "helped" show a better matched-assessment trend than classes whose impressions are net "got in the way", after adjusting for subject, grade band, class size, learning-plan share and prior results.
- Success needs an interval for the difference that excludes zero on held-out classrooms, and agreement with teacher check-ins of about two thirds or more ("yes" or "partly").
- Baselines to beat: the simple share of "helped" ratings alone, and teacher time saved alone.

**Forecasts (question 4), fresh registration:**
- Models and gates as built and frozen in v5 (S-curve for usage, ordinal dose-response model for effect), with the registered amendments, unless Phase 1 shows a reason to change them. Any change is written down before Phase 2 data are examined.
- Rolling-origin backtests at 4 and 8 weeks ahead on held-out classrooms. Primary score: exact discrete log score against the three registered baselines (persistence, trailing mean, linear trend), with a teacher-cluster bootstrap interval.
- Pass margin: a gain of at least +0.02 nats over the best baseline with the interval's lower bound above zero, as in the synthetic registration. Also report 80% and 95% coverage, reliability and CRPS.
- Negative controls: (a) permute weeks within each teacher and confirm no forecast "skill" appears; (b) check no effect or trend is claimed where there is none (the check the synthetic effect model failed).
- Verdict per target: adopt, keep experimental or drop forecast. Dropping a forecast is an acceptable and expected possible outcome.

## 7. Timeline (school-year calendar, adjustable)
| When | What |
|---|---|
| Before term 1 | Ethics and district approvals, consent materials, data-sharing agreement, teacher recruitment |
| Weeks 1-4 | Phase 0 with 3-5 teachers; fix the app and pipeline issues it finds |
| Term 1 | Phase 1 cohort logging; first assessments collected |
| End of term 1 | Phase 1 review: completeness, drop-out, descriptive trends, power calculation, go/no-go for Phase 2, registration of the Phase 2 analysis plan |
| Terms 2-3 (and 4 if available) | Phase 2 logging with monthly data checks (completeness only, no outcome analysis) |
| After the last assessment window | Single registered analysis, then a short report |

## 8. Ethics, privacy and governance
- Approval from each school or district and, where required, an ethics board, before collecting anything.
- Voluntary participation, informed consent, the right to withdraw at any time and have data removed, in plain language.
- Logs stay on the teacher's device until the teacher exports them. No student names, IDs or free-text about individuals. Class-level data only, with small-cell suppression where a group is small.
- Results are never used to evaluate, rank or discipline teachers or students, or to justify banning or mandating AI. Teachers see their own results first.
- A named data steward, a written retention and deletion rule, and an incident procedure for any suspected data exposure.
- The synthetic sandbox stays separate and labelled. The hard-coded "SYNTHETIC" labels must be replaced for real data, with a visible "not validated" note until the registered tests are passed.

## 9. Optional comparison design (separate approval)
To approach cause, not just association, a later stage could introduce the planned AI-free comparison systematically, for example staggered or alternating units across similar classes. This changes what teachers do, so it needs its own ethics review, school buy-in and a separate registered plan. It is out of scope for the plan above.

## 10. Risks and mitigations
| Risk | Mitigation |
|---|---|
| Teacher drop-out above the assumed 25% | Short sessions, monthly reminders, drop-out analysis, replacement recruitment in Phase 1 only |
| Logging bias (enthusiasts log more) | Report who dropped out and who logs most; weight or restrict, as pre-registered |
| Impression bias | Outside assessments are the validation target; impressions are never treated as outcomes |
| Chip fatigue or inaccurate tagging | Track chip use over time; the synthetic tests showed gains depend on how often chips are used, so measure it |
| AI-policy changes mid-year | Record events in Setup; the model supports a rule-change shock |
| Seasonality, testing windows | Calendar variables; do not forecast across known disruptions without noting it |
| Thin data per group | Gates already hide forecasts where data are insufficient |
| Assessment data late or inconsistent | Agree formats and dates with schools in advance; use only matched, common assessments |
| Hawthorne effect from being studied | Note as a limitation; avoid feedback loops during Phase 2 |

## 11. What happens next, by outcome
- **Forecasts pass:** keep them as experimental, with the gates, in the app. Plan a second year or a second cohort to confirm.
- **Forecasts fail again:** keep the descriptive charts and the watch list, drop forecasting, and report the negative result.
- **Impressions do not track assessments:** the effect side of the app needs a different input, such as direct quiz results, before it is trusted.
- **Logging is not sustainable:** simplify the app and re-run Phase 0 and 1.

## 12. Open decisions for the owner
1. Which schools or districts, and who is the study sponsor and ethics lead.
2. Whether class-level assessments can be obtained and on what schedule.
3. How to obtain the real power calculation after Phase 1 and who signs off the registration.
4. Whether to include the optional comparison design (section 9) at all.
5. Whether teachers receive their own results during the pilot, and when, so as not to bias later logging.
6. Data retention length, storage location and who may access the merged dataset.
