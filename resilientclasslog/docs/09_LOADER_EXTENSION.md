# 09 Loader extension: accept the v2 app's EXTENDED CSV

SYNTHETIC-data research prototype; the proposed v2 app is untested with teachers. This is a POST-REGISTRATION change to `src/` (the code fingerprint in `docs/05c_PREREGISTRATION_V2.md` no longer matches `src/rcl/ingest.py`). `05c` itself is untouched; the change adds an input path only, no rule, threshold, seed or result changed (proof below).

## What changed (`src/rcl/ingest.py` only)
- `read_ai_class_log` accepts the header `REAL_COLUMNS` (11) optionally followed by a leading part of `EXT_COLUMNS` = `session_id, task_type, arr_tags, assessment_mode, concern_resolved, tool_problem, schema_version` (each optional, in that order). Any other header still raises `HeaderError`.
- Validation of the new columns (bad session_id = row rejected, everything else = warning and the field is blanked, same convention as the existing optional fields):

| column | rule | issue code |
|---|---|---|
| session_id | positive integer (digits only) | `bad_session_id` (error, row rejected) |
| task_type | blank or lesson_prep, differentiation, practice, brainstorming, feedback, assessment, foundational_work | `bad_task_type` |
| arr_tags | `\|`-joined subset of ai_free_by_design, redesigned_assessment, tried_new_workflow; unknown tags dropped; parsed to a tuple | `bad_arr_tag` |
| assessment_mode | traditional/redesigned, only when task_type=assessment | `bad_assessment_mode`, `assessment_mode_without_assessment` |
| concern_resolved | yes/no, only when flag=good | `bad_concern_resolved`, `concern_resolved_without_good` |
| tool_problem | yes/no | `bad_tool_problem` |
| schema_version | free string, kept | none |

- Row key: 11-column file = class+date (first kept, as before). Extended file = class+date+session_id, so extra same-day sessions are KEPT; duplicates of the full key are dropped with `duplicate_class_date`. Rows are sorted by class, date (and session_id).
- Extended frame = the usual columns plus `session_id` (int), `task_type`, `arr_tags` (tuple), `assessment_mode`, `concern_resolved`, `tool_problem`, `schema_version` (strings, blank = ""). A partial-prefix header gets defaults for the missing ones. The 11-column frame has exactly the same columns as before.
- Formula guard: the leading apostrophe the app adds before `= + - @` is stripped from class names in the log (already done) AND now in the context file (`read_context`), so the join works. A name like `it's` is untouched.
- IEP share 0, 0.15, 0.4 (the app's none/some/many) are accepted by the existing 0-1 check; a test pins this.

## Tests (`tests/test_ingest_extended.py`, 7 new; total 50 pass)
valid extended file; header prefix variants and wrong order; bad values for every column; mixed sessions and the session key; 11-column backward compat (still dedupes per class+date, no new columns); apostrophe names in log, context and join plus IEP values; round trip on CSVs produced by the app itself.
Round-trip fixtures: `node app_tests/export_extended.mjs` seeds the v2 HTML in headless chromium (Playwright), clicks the real "Extended CSV" and "Context CSV" exports and writes `app_tests/fixtures/extended_log.csv` and `extended_context.csv` (3 classes, two names starting with `=`/`+`, a quoted comma name, 2 sessions on one day, all new fields). The test skips if the fixtures are absent. Existing tests (`tests/test_ingest.py`, the other 36) are unchanged and pass.

## Backward-compat proof
1. `PYTHONPATH=src python3 -m pytest -q`: 50 passed (43 old + 7 new).
2. `PYTHONPATH=src python3 -m rcl.cli analyze --results <temp dir> --no-figs` (seeds 3101-3105, null 3199, CSV-only and with-context) was re-run into a temp directory and diffed against `results_v2/`; result recorded below. `results_v2/` was not written.

Result: all 6 datasets x 2 runs (csv_only, with_context) reproduced; `diff -r` of every generated file (metrics.json, criteria_summary.*, arr_classification.csv, resilience_scores.csv, load_report.csv, portfolio and sensitivity tables) against `results_v2/` shows NO differences (byte-identical). Only the PNG figures were not regenerated (`--no-figs`); figure code is untouched and figures are drawn from these same tables. `git status results_v2` is clean.

## What the analysis still ignores
The pipeline (`pipeline_real.load_dataset`, `cli analyze`) still reads only the 11-column `ai_class_log.csv`; nothing was wired to the extended file and no `--use-extended` option was added (it would need new analysis decisions, not a loader change). `rcl.cli validate <file>` works on an extended file and reports the new-field issues. If an extended frame is passed to the existing analysis functions by hand, these fields are unused: `session_id` (extra same-day sessions would be counted as separate sessions by rules that assume one row per class+date, so do not feed them unreviewed), `task_type` (the portfolio uses purpose codes, not task type), `arr_tags` (ARR labels are still derived from flags/use, not self-tags), `assessment_mode`, `concern_resolved` (recovery is still derived from concern->good flag sequences), `tool_problem`, `schema_version`.

Other notes: the app's extended export does not blank minutes without teacher use or understanding without student use, so such rows load with the usual `minutes_without_teacher_use` / `understanding_without_students` warnings. Using any of the new fields in analysis needs a new pre-registration (05c section 4).
