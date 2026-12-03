# 43 V8 REVIEW: Classroom Outcome Model and the 10-year outlook (reviewer)

SYNTHETIC DATA. Research prototype, not validated. Reviewer only: no app edits, nothing committed.
Reviewed: `starter/ai_class_log_v8_proposed.html` (4,767 lines) against `docs/40_V8_OUTCOME_FORECAST_DESIGN.md` sections 1 to 12 and `docs/41_V8_BUILD_NOTES.md`, plus the diff against v7 (650 diff lines).
Line numbers are for the v8 file as it is now.

## Verdict: ship after fixes

The engineering is solid. The posterior math is correct; I checked it with my own simulation-based calibration (see "Re-run" below). Common random numbers, determinism, storage migration, CSV, escaping, ES5 and speed are all fine. Two things must change before a teacher sees it. First, the second goal ("Holds up without AI") is blind to the very risk it is named for. Second, a class with no class averages gets a Learning index pinned to the goal value. The recovery thresholds in section 12 also need re-wording: two of the replacements are honest, but two move the goalposts.

Must fix before ship: 1, 2, 5, 6. Should fix: 3, 4, 7. The rest are low.

## Re-run of the recovery check

`app_tests/v8_outlook_checks.mjs` on v8: 61 passed, 3 failed, the same as the builder's numbers (A8 seed 7050: pw-mean beta_hw_P3 5.26, pooled 9.31, g < 0 in 42/50, g coverage 20/50; A9 flat k 0.22 to 0.42). No console errors.

Independent checks (my script `/tmp/v8review/sbc.mjs`, not added to the repo). These use the demo's real design: the same sessions, result hosts, H and G, and 50 classrooms x 60 weeks. Every class average is overwritten with synthetic y = x·theta + N(0, 5²):

| scenario | what it tests | result |
|---|---|---|
| theta drawn from the stated prior, 4 reps x 50 classes, seeds 7050 and 1 (simulation-based calibration) | Is the closed-form posterior right? 80% ranges should cover about 80% | All 19 terms cover 0.76 to 0.855 (n = 200 each; binomial 95% band is 0.745 to 0.855). **The math is correct.** |
| fixed planted truth, all results with averages (no chips), 4 seeds | Is the per-class shortfall caused by the chips or by the prior? | Median found g is -5.2 to -8.3 (planted -15.6 to -25.2). Coverage per class: g 0.46 to 0.88, beta_homework P3 0.26 to 0.52, beta_project P3 0.18 to 0.26. All other terms are near 0.8. |

Reading: the model recovers planted effects **when the evidence is pooled** (pooled beta_hw_P3 8.6 to 9.3 against 10; pooled g within noise on 4 of 5 seeds). It correctly reports the **sign** of g per class (38 to 42 of 50 on most seeds; 31 on seed 42). Per class, the strong planted effects sit 1.3 to 1.7 prior sd away from the prior mean of 0. With 1 to 5 relevant results per class, shrinkage pulls them most of the way to 0, so the 80% ranges under-cover. This is expected behaviour of a correctly computed posterior under a tight prior, not a bug. The chips add only mild attenuation (median g -5.6 with chips against -8.3 without).

## Findings

### 1. HIGH. "Holds up without AI" (R = 100·F/L) cannot see dependence from everyday AI, and Tipping can never occur when graded work is AI-free
- `OUTCOME_FORMULAS.retentionIndex` (line 2412) plus `olStatic` (4247-4256) and the year step (4278). When every graded task is No AI or Teacher only, phi = 1 and S_c = F_c, so L = F in every path and R = 100 exactly, with a zero-width band, for all ten years. The everyday control does not change this. Measured on demo dm2 with Everyday = Students heavy and all tasks = No AI: Learning Year 10 drops 78.3 to 64.8, but Holds up stays 100 / 100 / 100 (q10 / q50 / q90) and Tipping is 0%. Tipping needs R < 85, so it is impossible under such a plan even when learning without AI falls below 60.
- What R actually measures is the gap between AI-assisted and AI-free graded results. It is not resilience. It also falls when AI genuinely helps on a task (beta > 0) and is capped when AI hurts.
- So yes, being trivially about 100 when a plan uses no student AI on graded work is not acceptable for a goal named "Holds up without AI". A plan with heavy daily AI and AI-free tests looks perfect on Goal 2.
- **Fix (recommended):** make Goal 2 absolute, as "Learning without AI", F >= 70. Keep R as a secondary column and inside the Tipping rule.
  - `OUTCOME_GOALS[1]` (2404-2405): `{ id: "free", name: "Learning without AI", target: 70, targetText: "70 or more", formula: "freeIndex", what: "Class results if students did not use AI, 0 to 100." }`.
  - Add `freeIndex: function (s) { return s.F; }` to `OUTCOME_FORMULAS`.
  - The model already computes F, and it responds to everyday AI (g·H and the drag lambda) and to guardrails.
- **Also required whatever goal is chosen:** `olSimulate` computes the Tipping test from the goal-2 formula (`Rs[y][j] = fR(...)`, line 4279, used at 4292). Swapping Goal 2 would silently turn Tipping into "F < 60 and goal2 < 85". Compute retention explicitly for Tipping: `var Rt = OUTCOME_FORMULAS.retentionIndex({L: LP, F: FP, comp: ...})`, store it in its own array, and test `Fs < fBelow && Rt < rBelow`. Then the docs/40 section 1 claim "swapping a goal = editing this object" is true.
- Alternative, if the designer keeps a ratio: R' = 100·F_plan / F_allNoAI on the same draws (cheap with common random numbers). But in this model task choices do not move F at all (see 3), so R' would then ignore the task controls. The absolute F is simpler and more honest.

### 2. HIGH. With no class averages, the Learning index is pinned at 70, which is the goal
- `olFit` line 4201: `refC` falls back to the class median, then to **70**. A chip is converted as ref ± 6 (line 4204). If a class logs only Better / Same / Worse, every level mu_c is about 70 by construction and P(L >= 70) is about 50%. That says nothing. Measured: dm2 with averages removed gives Learning about 70 (chips "same") or about 64 (all "worse"), against 78 with averages. A class whose real averages were 30 points lower showed 48, but only because it had averages. The gate (`OL_NEED`, 4118; `olGateItems`, 4298) does not require any averages, so a chip-only class reaches OL-READY and shows a "Chance of 70 or more".
- Chip-only components are relative to the class's own median even when other averages exist. That is acceptable for the AI differences, but not for the levels.
- **Fix:** add the gate item `avg: 8` ("N more results with a class average") to `OL_NEED` and `olGateItems`, with the progress text `N more results with a class average`. Also add the rule to "How this forecast works" item 14. Optionally, mark a component "Not measured" for the Learning index when it has fewer than 2 averages.

### 3. MEDIUM. Heavy student AI on graded tasks does not add to the recent heavy share or the long-run drag
- `olPlanVec` (4238-4246): `H_s` comes only from the Everyday control and the toggles. Setting Homework, Quizzes, Projects and Group work all to "Students, heavy" with Everyday "As logged" leaves g·H and lambda at the logged level. In reality those are heavy-AI lessons. The A4b check got its tipping only because it also set Everyday to heavy.
- **Fix:** `H = max(H_every, sum_c wN[c] * pi_c[3] * shareGraded)`, where `shareGraded` = (results / sessions) of the class. Or simply `max(H_every, sum_c wN[c]*pi_c[3])`. Then say in How item 9: "Heavy student AI on graded work counts as heavy AI use." If the designer prefers to keep them separate, say so in the How card: "Choices for graded work do not change the everyday AI share."

### 4. MEDIUM. Per-class findings are heavily shrunk, and the in-app claim about demo recovery is not true per class
- Demo 50x60: the median found g is -1.4 to -7.5 against planted -15.6 to -25.2. Per-class 80% ranges contain a strong planted effect only 20 to 50% of the time (see Re-run). "What your logs show" (4363-4373) and the model table therefore understate any planted dependence, and the long-run picture is driven mostly by the unlearned assumption A1.
- Info sheet line 4338: "On demo data it only shows that the model finds what was planted." This is false for one classroom.
- **Fix (text):** replace it with `On demo data it shows how much of what was planted one class's logs can find. Strong effects are often found smaller than planted.`
- **Fix (Researcher card, 4447-4450):** add the pooled line `Pooled over N classrooms: g found X (planted Y).` next to the per-class coverage line.
- Widening the beta and g prior sds (for example 10 and 25) is a legitimate designer choice only if it is argued on its own merits. "Effects of up to 10 points on homework are plausible" is such an argument, and the planted values say the designer believes it. It must not be made to pass the test. If it is made, re-run the original A8 unchanged.

### 5. HIGH (process). Section 12 replacements: two are honest, two move the goalposts
- **A8a, pooled beta_homework P3 (honest, keep).** The original "precision-weighted mean of 50 shrunk posteriors" counts the prior 50 times. It sits near 5 by construction, so it was a badly specified test, not a model failure. The likelihood-combining estimate is a valid recovery test. My all-averages run confirms it; the remaining 0.7 to 1.4 shortfall is chip attenuation and the approximation of using marginals.
- **A8b, g < 0 in >= 40/50 (unchanged, fine).**
- **A8c, pooled g within 2 x 1.28 sd (acceptable but loose).** It was chosen after seeing the data, and the band is about 99%, not 80%. Re-label it "within a 99% band". Keep it as a report line, not a gate.
- **A8d, per-class g coverage >= 20/50 (goalpost-moving: reject).** The threshold equals the measured value (20) at the only seed checked. Drop it as a pass/fail gate and report coverage for all seeds.
- **A9 revised (k < 0.5) (not a test: reject).** It passes trivially and cannot fail in any plausible world. The builder's diagnosis is right: the flat world is not flat in H, so k cannot separate worlds. **Remove A9** and say so. Also correct docs/40 section 6 line 262 ("flat: steady, so gamma is mostly the prior and ... says 'little'"), which is false.
- **Replace them with two honest tests** (`app_tests/v8_outlook_checks.mjs` lines 88-104):
  - **A8-SBC (calibration):** draw theta from the stated prior for 4 reps x 50 classrooms on the 50x60 demo design, overwrite averages with x·theta + N(0, 5²), refit. Each of the 19 terms' 80% coverage must be in [0.72, 0.88]. Measured 0.76 to 0.855: pass. This tests the posterior honestly and cannot be tuned.
  - **A8-power (fixed truth, report only):** per-class coverage and median found value for g, beta_hw_P3 and beta_project_P3 on 5 seeds, printed and documented as the expected shrinkage.

### 6. MEDIUM. Copy that breaks the no-causal-words rule, plus two unclear lines
- Line 4337: "Associations, not causes." Replace with **`Patterns in your logs, not proof of what AI does.`**
- Line 4412: "Dependence effect learned from your data: some." Replace with **`Link between heavy AI weeks and later AI-free results, learned from your logs: some.`** The current line also sits under a chart whose long-run decline comes from the unlearned assumption A1. The new wording keeps the two apart.
- Line 4426: "Tipping: low learning without AI." This is incomplete; the rule also needs R < 85. Use `Tipping: low learning without AI, and much of the learning needs AI.` (adjust it if finding 1 changes the rule).
- Line 4370: "... points lower per half of lessons". Use `... points lower when half of the recent lessons had heavy unguarded AI`.
- "Effect" stays only as the table column in card 5, as the design allows.

### 7. MEDIUM. The goal formula does not receive the per-component scores
- docs/40 section 1 promises formulas get `{L, F, comp: {...}}`, so that "finals only" is a one-line change. `olSimulate` passes only `{L, F}` (4279, and `aR.push(fR({L: LA, F: FA}))`).
- **Fix:** have `olStatic` return per-component S_c and F_c, carry the year's common shift (om + eps − drag) into a `comp` object, and pass it in. Or remove the promise from docs/40 section 1.

### 8. LOW. Band honesty
- Learning: the 80% band widens from about 9 to about 15 points (Year 1 to Year 10) on 4 seeds. It widens honestly within the stated assumptions: random walk sd 1.5, cohort sd 3, drag a ~ U(0,4).
- Holds up: the band shrinks toward the 100 cap and has zero width for AI-free graded plans (finding 1). Finding 1 fixes this.
- Add "under these assumptions" to the table caption, for example `Most likely and likely range (8 in 10), under the stated assumptions.`

### 9. LOW. Chip conversion ignores the "Compared with" basis and pools AI results into "usual"
- Line 4204. `rb = "ai_free"` ("better than AI-free work") is treated like "better than usual", and `refC` is the median of all averages of that kind, AI-assisted ones included.
- **Fix:** document this in How item 4 ("Compared with is not used yet"). A later version could use `rb = ai_free` to inform beta directly.

### 10. LOW. Second-pass sigma ignores degrees of freedom
- Line 4227 divides by `4 + sum w`, not `4 + sum w − p_eff`, so it is slightly low. The calibration results show no practical effect. No change is needed; add a code comment.

### 11. LOW. Quantile indices
- Line 4285: q10 = v[99] and q90 = v[899] are asymmetric by one draw. This is as designed and negligible. Optional: use `v[100]`, i.e. `Math.round(p*(N-1))`.

### 12. LOW. Plan selects truncate at 390 px
- This was flagged by the builder. Accept it, or allow a fourth CSS rule `@media (max-width: 480px) { .olplan .grid2 { grid-template-columns: 1fr; } }` (layout only, no colour).

### 13. LOW. v7 test suites need the storage key switched
- The app is correct here (design 2.3). Record the `aiclasslog.v5proposed` to `aiclasslog.v8proposed` substitution in the test report as an A27 exception.

## Checked and OK

- **Regression:** 19-term design row, priors (70/15, 0/6, 0/15, 0/10), P = X'WX/s² + Λ0⁻¹, b, Cholesky solve, V by unit-vector solves and then symmetrised, two passes with nu0 = 4 and sd clamped to [2, 20]. All match docs/40 3.3, and calibration confirms them. k = 1 − sd/15 is in [0, 1).
- **Monte Carlo:** theta = m + chol(V)·z; draw order fixed (19 normals, 3 uniforms, then z1, z2, z3 per year). The seed `fnv1a32("v8|outlook|"+sd.id+"|"+classId)` has no plan in it. The as-logged comparison uses the same draws. A2: 22 of 22 plan changes move Year 10, and going back restores it byte-exactly. A7 holds after a reload.
- **Builder deviation 1** (`Lbar = Fbar + (L* − F*)`) is a sound correction: it makes "no student AI means F = L" hold in Years 1 to 10, as docs/40 intended. Finding 1 is about what that identity then implies for the goal.
- **pOn / pMid / pTip:** mutually exclusive (R >= 90 against R < 85). The counts in Chances by year are clamped at >= 0.
- **Edge cases:** no results of a kind gives weight 0 and that kind is listed as Not measured. Zero variance hits the sd floor of 2. Cholesky is always positive definite because of the prior. One class works. 400 classrooms: the list is capped at 50, first outlook 20 ms, plan change 8 ms (33 ms wall). No NaN path found: `olIsResult` requires a finite avg or a valid chip.
- **Requirements:** Years 1 to 10 are each in the table and in data-y1..y10. Inputs: the five kinds of result plus Everyday and two guardrail toggles. The outlook responds to selections. Gate: 26-week span, 20 weeks, 12 results, 3 kinds, 3 AI-free results, plus 28-day freshness for real data. The demo defaults to 60 weeks and goes through the same gate (A13). Tabs stay in sync through `DS.active()`. The memo is keyed by `DS.dv` with `planKey` in the simulation name. `DS.ver` is deliberately not in the key so a plan change keeps the short-term memo; this matches docs/40 3.6. A14 and A15 pass. Colour literals are identical to v7 (123 each); the 3 new CSS rules use only `var()`. Resilience is unchanged and the short-term numbers equal v7 (A16).
- **Code:** no `let`, `const`, arrow functions, template literals, `includes` or `find` in the diff, so it is ES5. No `console.log` or `debugger`.
  - Migration: first run copies from the v5proposed key exactly once; I verified that the v7 value stays byte-identical and that later v7 edits are not re-copied.
  - `clean()` back-compat: A19 passes.
  - CSV: the 23-column export is correct; the v5, v2 and core exports blank the v8 task types.
  - XSS: I tested a class name of `<img onerror>"'` on all six tabs. Nothing executed and no element was injected; the select options, Researcher caption and tips are all escaped.
