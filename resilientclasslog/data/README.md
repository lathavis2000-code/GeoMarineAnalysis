# data/ (ALL SYNTHETIC)

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.

Regenerate: `PYTHONPATH=src python3 -m rcl.cli generate --out data` (seeds 11,22,33,44,55 plus null_seed_99).

Per dataset directory: `ai_class_log.csv` (pipeline input), `truth_classrooms.csv` and `truth_practices.csv` (planted ground truth; read only by `rcl.evaluate`), `meta.json`. `null_seed_99` has no planted structure and is used to check the pipeline does not invent any. See `docs/01_DESIGN.md` for the generative model.
