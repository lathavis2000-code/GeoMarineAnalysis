# 05c PRE-REGISTRATION V2 (written BEFORE the fresh evaluation seeds were generated or analysed)

SYNTHETIC DATA. Research prototype, not validated. No real student data. No claim about real-world AI effects on learning.

Timestamp: 2026-11-30T23:55Z. Code fingerprint at registration: sha256 over all `src/**/*.py` (sorted) begins `19a5f79c07039904`. Any later change to `src/` must be logged in `docs/06_*` and flagged as post-registration.

## 1. What is fixed here
- **Evaluation seeds (fresh, never generated or analysed before):** structured 3101, 3102, 3103, 3104, 3105; null 3199. Dataset dirs `data_v2/seed_<n>/`, `data_v2/null_seed_3199/`. The old seeds 11-55/99 (`data/`, `results/`), the debugger's held-out seeds 101-120/201-210/301-320 and the v2 development seeds 9001-9003, 9098, 9099 are NOT evaluation seeds. The development seeds were used to calibrate generator and rule parameters (see 05_FIX_LOG); after that the parameters were frozen. The fresh seeds were generated only after this file existed and have not been analysed at the time of writing.
- **Primary analysis = CSV-only** (only the 11 real columns). **Secondary analysis = with the optional context file** (proposed app additions). The primary run is the one against which C1-C7 are judged.
- **Original criteria C1-C7 are unchanged.** Definitions, thresholds and aggregation are exactly `docs/01_DESIGN.md` section 7, computed by the same `evaluate.seed_criteria` / `aggregate` / `null_criteria` code (only a `keys` argument and a truth-policy lookup were added, neither changes a threshold). On the v1 data they were reported as FAILED for C1, C2 and C4 (docs/03). That result stands and is the reference; it is not re-labelled.
- **Mapping of the C-criteria onto the v2 interface** (what the same numbers now mean): C1 F1s use the v2 rules; C2 uses the composite score as defined (weights 0.35/0.25/0.20/0.20); C4 "naive time-only" is the raw mean teacher-minutes ranking (it can only rank teacher-purpose cells); C5 recall/precision are computed over testable cells against `true_bleached` of the v2 truth; C6 split-half and null rates as before. C7 = pytest passes and the disclaimer is in every report/figure/README.

## 2. SECONDARY criteria (new, labelled S1-S4; never a replacement for C1-C7)
Thresholds were written down before the fresh seeds were analysed.
- **S1 like-for-like portfolio (constrained vs constrained):** pipeline gain captured >= `time_only_constrained` gain in >= 4 of 5 seeds.
- **S2 adjusted understanding tracks the latent factor:** mean over seeds of Spearman(U_adj, theta) >= 0.60 AND min over seeds >= 0.50. (U_adj = grade/subject-adjusted understanding component; it is the only score component the debugger found to carry theta.)
- **S3 context file adds value:** mean over seeds of [Spearman(U_adj, theta) with context minus without] >= 0.02.
- **S4 stricter null control:** on the null dataset, every ARR label flag rate <= 0.05 (C6 allows 0.10).
Reported but with NO pass/fail: per-seed numbers, with-context versus CSV-only differences on every C metric, avoidance restricted to non-ban truth, bleached recall over all (not only testable) cells.

## 3. Honest expectation recorded in advance
On the development seeds (9001-9003) the CSV-only ARR macro-F1 was about 0.2-0.5 and with context about 0.4-0.6, precision high and recall low; Spearman(score, theta) about 0.5; bleached precision about 0.9 and recall about 0.7-0.9. So the expectation is **C1 FAIL again, C2 FAIL again (composite), C5 plausibly PASS, C4 uncertain, S2 uncertain**. If the fresh seeds do the same, that is the result; no criterion, rule or parameter is to be changed to fix it. A fix after seeing these seeds requires new seeds and a new pre-registration.

## 4. Rules NOT to touch before evaluating
`ARRParamsReal` (alpha 0.05; run_len 4; 999 permutations; peer groups by grade band, plus policy only with context), `ResParamsReal`, `PrioParamsReal` (bleached: r_hat >= 0.30 and shrunk with/without contrast <= -0.25, student purposes only), default weights, K = ceil(0.30 x 306) = 92 cells.
