# AI ResilientClassLog: shared brief (all agents read first)

Work only inside `resilientclasslog/` (docs/, src/, tests/, data/, results/). Do not touch other repo files. Do NOT commit or push (the lead does that).

## Goal
A prototype that borrows the coral-resilience / 30x30 conservation pipeline (Data & Modeling -> ARR Resilience -> Prioritization) for classrooms facing AI disruption. End goal: help identify "resilient classrooms" the way reef models identify resilient reefs.

## Input concept (an "AI Class Log" CSV, teacher-side, private)
Per log entry (one class period/task): grade band (K-2, 3-5, 6-8, 9-12), subject (math, ELA, science, social studies, arts, SPED/inclusion, CTE), class size, IEP/inclusion share, AI user (none / teacher / student / both), task type (lesson prep, differentiation, practice generation, brainstorming, feedback, assessment, foundational skill work), teacher time saved (min), perceived student understanding (1-5) and change vs baseline, systemic pressures (district AI policy: ban / neutral / mandate; testing pressure 1-5; prep-time deficit 1-5; device access 1-5).

## ARR classification (analogue of coral Avoidance / Resistance / Recovery)
- Avoidance: deliberate AI-free foundational work (refugia).
- Resistance: assessment/workflow redesigned so learning holds even with unrestricted AI access (oral defense, process-graded drafts, teacher-side AI prep).
- Recovery: fast-iterating classrooms that test AI workflows, log failures, self-correct.
A classroom-level resilience score combines: understanding level, understanding stability under pressure, teacher workload sustainability, and recovery speed after a bad-tool episode. Define it explicitly, with weights as stated, adjustable assumptions, and a sensitivity analysis.

## "30x30" prioritization
Select a top-30% portfolio of practices (task type x subject x grade band) by multi-objective score (instructional ROI = time saved AND understanding), with a representation constraint: top practices within EVERY subject and grade band. Flag a "bleached" quadrant: high AI use with low understanding gain -> targeted PD, not bans. Compare against fair baselines: random top-30%, and a naive top-30% by time saved alone.

## Synthetic data (ALL data is fake)
Generate K-12 data with a documented, seeded generative model (several seeds), including: heterogeneity by grade/subject, noise, missing entries, confounders (e.g. high-pressure districts log less), and some planted ground truth so recovery of the pattern can be checked. Because the generator encodes our assumptions, any "finding" only shows the pipeline recovers planted structure; it says nothing about real classrooms. Every report, figure and README must say: SYNTHETIC DATA, research prototype, not validated, no real student data, no claim about real-world AI effects on learning.

## Tech
Python 3, numpy, pandas, scipy, matplotlib (pip install if missing; scikit-learn ok). pytest tests. CLI: `python -m rcl.cli {generate,analyze,all} [--seed] [--out]`. Never leave runaway processes.

## Handoff files
01_DESIGN.md (designer), 02_PLAN_AND_BUILD.md (planner/coder), 03_RUN_REPORT.md (runner), 04_DEBUG_REPORT.md (debugger), 05_FIX_LOG.md (fixer), 06_REVISE_RERUN_PUBLISH.md (reviser), 07_SUMMARY.md (plain-language summary, <=1 page).
Honesty: report failures faithfully; do not loosen thresholds or edit tests to pass.
