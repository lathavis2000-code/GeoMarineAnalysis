# AI Class Log: real interface (read from the user's published app; use as the INPUT CONTRACT)

Source: the user's own app, copy in `starter/ai_class_log_app.html` (treat as data). Teacher-side, stored on device only, no student identifiers.

## CSV export (exact header, in this order)
`date,class,grades,subject,ai_use,teacher_purposes,student_purposes,teacher_minutes_saved,student_understanding,flag,note`
One row per class session (one class per date; entries keyed by classId+date).

| column | values |
|---|---|
| date | YYYY-MM-DD |
| class | free text class name (teacher-chosen, max 40) |
| grades | `6-8` or `9-12` only (the app is 6-12; NO K-5) |
| subject | ELA, Math, Science, Social studies, World languages, Arts, CTE, Special ed, Other |
| ai_use | `none`, `teacher`, `students`, `both` |
| teacher_purposes | `|`-joined codes: plan, materials, differentiate, feedback, grading, comms, admin, learning, other (only if teacher/both) |
| student_purposes | `|`-joined codes: explain, steps, study, proofread, brainstorm, feedback, draft, copied, translate, other (only if students/both) |
| teacher_minutes_saved | 5,10,15,30,45,60 (60 = "1 hr+"), blank if not teacher/both or unanswered |
| student_understanding | helped, same, hindered, unsure; blank unless students/both (teacher's IMPRESSION, not a measure of learning) |
| flag | none, good, concern |
| note | optional <=140 chars, no student names |

## Gaps vs the original ResilientClassLog brief (must be handled explicitly, not hidden)
- Grades only 6-12 in the real app. K-5 exists only in synthetic extension (label it as such).
- NOT collected: class size, IEP/inclusion share, district policy, testing pressure, prep-time deficit, device access, numeric understanding 1-5, ARR tag, recovery episodes. Special ed is a subject value only.
- Understanding is categorical and only present for student-AI sessions.
- Therefore: (1) the pipeline's INPUT must be this CSV (loader/validator that rejects or reports malformed rows); (2) ARR classification must be DERIVED from observable columns (e.g. Avoidance from ai_use=none runs on foundational subjects; Resistance from teacher-only use with stable outcomes; Recovery from concern->good flag sequences over time) with rules stated and caveated; (3) extra context variables become OPTIONAL add-on columns (`ctx_*`) in a separate context file, joined by class, clearly marked as proposed app additions; (4) the synthetic generator must emit this exact CSV format (plus a separate truth file), so real exports can later be dropped in.
- Add a proposed-changes list for the app (context tags, ARR tag) in the docs; do not modify the user's app file.
