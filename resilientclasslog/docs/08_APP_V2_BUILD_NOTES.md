# 08 AI Class Log v2 (proposed) build notes

PROPOSED v2, untested with teachers, research prototype. File: `starter/ai_class_log_v2_proposed.html`, a copy of `starter/ai_class_log_app.html` (original not edited). Implements `docs/05b_APP_CHANGES_PROPOSED.md`. Still single-file, phone-first, on-device (localStorage), no student identifiers, no network calls.

## What changed
- **Banner** "PROPOSED v2, untested with teachers, research prototype" on every tab. Google Fonts links removed (original made network requests for fonts; v2 uses system fonts, so the look differs slightly).
- **Storage / migration:** new key `aiclasslog.v2proposed`. On first run, v1 data (`aiclasslog.v1`) is read and copied in; the v1 key is never written or removed (tested). Old v1 backups restore fine (tested); missing new fields default sensibly.
- **Class context (Setup, per class, collapsible, optional, no free text):** class size integer 1-80, IEP share (none/some/many), district AI policy (ban/neutral/mandate/unsure), testing pressure 1-5, prep-time deficit 1-5, device access 1-5.
- **ARR:** chips `ai_free_by_design`, `redesigned_assessment`, `tried_new_workflow` per session (shown before the use buttons, so "No AI" stays one tap). Saving a `good` flag when the latest earlier flag for that class was `concern` shows "Resolved the earlier concern?" Yes/No/Skip. Optional "tool problem hurt learning" Yes/No.
- **Measurement:** minutes saved AND understanding impression asked for every AI session (teacher, students, both), with the "impression, not a measure of learning" note kept. Task type (lesson_prep, differentiation, practice, brainstorming, feedback, assessment, foundational_work); assessment mode (traditional/redesigned) appears when task is assessment. Several sessions per class per day via a session number (`sid`, 1..n; "Session n" chips and "+ Another session").
- **Exports (Setup):**
  1. Extended CSV: original 11 columns in original order, then `session_id,task_type,arr_tags,assessment_mode,concern_resolved,tool_problem,schema_version` (`v2-proposed-1`).
  2. Core 11-column CSV (loader-compatible, see gap below).
  3. Context CSV, header exactly `class,ctx_class_size,ctx_iep_share,ctx_district_policy,ctx_testing_pressure,ctx_prep_deficit,ctx_device_access`.
  4. Full JSON backup. Formula-injection guard (leading apostrophe) kept on text cells.
- **Validate before export:** "Check data before export" button, also run automatically before every CSV export; errors block the export. Mirrors `rcl.ingest`: valid date, non-blank class (>40 chars warns), grades 6-8/9-12, subject list, ai_use, flag, note <=140, purpose codes, minutes in {5,10,15,30,45,60}, understanding values, duplicate class names, class-name guard problem, orphan log rows, context ranges.

## Loader compatibility (checked against the real `rcl.ingest`, src/ not edited)
- **Extended CSV is rejected**: `read_ai_class_log` requires the header to equal the 11 columns exactly and raises `HeaderError` on trailing columns. To ingest v2 data the loader would need to accept the 11 columns as a prefix and ignore/parse the 7 new ones (a src change, left to the owner).
- **Core CSV loads cleanly** (0 warnings, 0 rejected in the test). Core differences by design: only the first session per class+date is written (loader dedupes on class+date and would otherwise log errors; the UI states how many were left out); minutes blanked when no teacher use and understanding blanked when no student use (loader would drop them with warnings). New fields (task, ARR tags, resolution, tool problem, assessment mode, extra sessions) are therefore NOT available to the pipeline until the loader is extended.
- **Context CSV loads through `read_context`** with no issues. Mappings forced by the loader: IEP share must be numeric 0-1, so none=0, some=0.15, many=0.4 (my choice of midpoints, needs the research team's sign-off); policy `unsure` exports blank (loader accepts only ban/neutral/mandate); class size integer only (no band, loader range 1-80).
- Gap: a class name starting with `= + - @` gets an apostrophe in both files; the log loader strips it but `read_context` does not, so the join misses. Validator warns; workaround is renaming the class.

## Test results (Playwright/chromium, 390px viewport, file:// load)
- Loaded with seeded v1 data: migrated, v1 key byte-identical afterwards. Pasted v1 backup restored (2 entries). Wipe then restore of a v2 backup (3 entries).
- Added 2 classes with context; logged: session 1 concern (both, assessment/redesigned, tool problem yes), session 2 same class same day good, resolve prompt appeared, answered yes; no-AI with ai_free_by_design on a second class.
- Exported all three CSVs; core and context pass the real loader; extended raises HeaderError as described. Invalid restored data (grades K-2) blocks export with an error message.
- No console errors, no page errors, zero non-file network requests, no horizontal scroll at 390px; screenshots viewed for Log, Setup (an unstyled number input was found and fixed).

## Known gaps
- Not tested on real phones/browsers beyond chromium; clipboard copy falls back to a select-all textarea.
- Understanding is still 4-level (05b suggested considering 5-level); not changed.
- Insights only lightly updated (minutes/understanding now over all AI sessions, task-type bars); ARR/context are not summarised there.
- Resolve question is asked only on save of a new/edited good-flag session; "latest earlier flag" is by date then session number, not time of day.
- Context is per class, not per term; renaming a class after logging breaks the name join (validator warns about orphans).
- Added UI burden (tags, task type, two measures per session) is unmeasured; no accessibility audit.

## Still requires ethics / teacher testing
Ethics/privacy review before any real-data use (even coarse class-level context such as class size and IEP share can be re-identifying in small schools; consider small-cell rules); teacher usability and burden testing; teacher interpretation of the new chips and the concern-resolution question; owner decision on the IEP numeric mapping; loader extension decision; whether per-session minutes/understanding for all AI use is acceptable and valid.
