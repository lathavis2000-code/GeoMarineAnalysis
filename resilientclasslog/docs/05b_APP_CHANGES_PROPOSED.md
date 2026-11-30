# 05b PROPOSED CHANGES TO THE AI CLASS LOG APP (proposals only; `starter/ai_class_log_app.html` was NOT edited)

SYNTHETIC-data research prototype. These are suggestions to make the pipeline's inputs observable; each is optional and needs the app owner's decision (privacy, teacher burden). Nothing here has been tested with teachers.

Principle: keep the app teacher-side, on-device, no student identifiers. Prefer one-time per-class setup tags over per-session fields.

## 1. Per-class context tags (set once, joined to the export by class name; today emulated by `ctx_*` file)
| proposed field | values | used for |
|---|---|---|
| ctx_class_size | integer or band | adjust understanding, workload |
| ctx_iep_share | none / some / many (or %) | adjust understanding (largest confounder besides pressure) |
| ctx_district_policy | ban / neutral / mandate / unsure | peer group for avoidance (ban-district misreporting), policy-aware reading |
| ctx_testing_pressure | 1-5 | pressure-adjusted understanding, stability |
| ctx_prep_deficit | 1-5 | workload sustainability |
| ctx_device_access | 1-5 | adoption confound |
Export either as extra `ctx_*` columns at the end of the existing CSV (header stays a superset of today's) or as a second CSV keyed by `class`. The loader already accepts the second form.

## 2. ARR support
- **ARR tag per session (optional chips):** `ai_free_by_design` (deliberate AI-free foundational work), `redesigned_assessment` (oral defense, process-graded draft, in-class), `tried_new_workflow`. Today avoidance is inferred from none-runs, resistance from teacher-only use, and recovery from flags; deliberate vs. forced AI-free (ban) cannot be told apart, and trial rate is unobservable.
- **Link a concern to its follow-up:** when a `good` flag is set after a `concern`, offer "resolved the earlier concern?" (yes/no). Gives recovery speed without guessing from sequences.
- **Episode field (optional):** "tool problem that hurt learning" yes/no, which would replace concern flags as the episode marker.

## 3. Measurement gaps found while mapping the pipeline
- Minutes saved only for teacher use, understanding only for student use: **record both for every AI session** (minutes saved by the teacher, understanding impression for the teacher-prepared activity too) so per-practice ROI can use time AND understanding.
- Understanding is a 4-level impression: consider a 5-level scale or a short "compared with usual" item; keep the "impression, not a measure" warning.
- Add a **task type** field (lesson prep, differentiation, practice, brainstorming, feedback, assessment, foundational work); purpose codes only partly substitute.
- Add an **assessment mode** chip (traditional / redesigned) on assessment sessions.
- Allow a **session id** or time-of-day so more than one session per class per day can be kept (today class+date is the key and later entries overwrite).

## 4. Export and validation
- Include a `version` or schema marker row/column so the loader can reject silently changed headers.
- Export `grades` value for K-5 only if the app ever expands; today the loader rejects it.
- Keep the app's formula-injection guard (leading apostrophe); the loader strips it.
- Provide a "validate before export" button using the same checks as `rcl.ingest` (class name length, minutes in the allowed set).

## 5. Privacy
Context tags are class-level and coarse; avoid free text in them. Do not add student counts below a small-cell threshold. Any real-data use needs ethics/privacy review; this prototype has none.
