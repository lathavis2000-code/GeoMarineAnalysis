# data_v2/ (ALL SYNTHETIC)

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.

Fresh evaluation seeds 3101-3105 plus null 3199 (pre-registered in `docs/05c_PREREGISTRATION_V2.md`). Regenerate:
`PYTHONPATH=src python3 -m rcl.cli generate` (add `--k5-extension N` for a separately labelled K-5 file).

Per dataset directory:
- `ai_class_log.csv`: EXACT real AI Class Log export format (`date,class,grades,subject,ai_use,teacher_purposes,student_purposes,teacher_minutes_saved,student_understanding,flag,note`), grades 6-8 and 9-12 only. Class names start with `SYNTH`. This is the pipeline input; a real export can be dropped in its place.
- `ai_class_log_context_PROPOSED.csv`: `class` + `ctx_*` columns (class size, IEP share, district policy, testing pressure, prep deficit, device access). PROPOSED app additions, not collected by the real app; used only in the secondary with-context run.
- `truth_classrooms.csv`, `truth_practices.csv`, `meta.json`: planted ground truth, read only by `rcl.evaluate` after the analysis.
- `synthetic_k5_extension_log.csv` (+ `_truth.csv`), only when requested: K-2 / 3-5 rows, a synthetic extension that the real app does not have; the strict loader rejects them unless `allow_k5=True`.

The original v1 datasets remain in `data/` and their results in `results/`.
