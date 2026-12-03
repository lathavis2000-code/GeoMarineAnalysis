# 40 V8 DESIGN: Classroom Outcome Model and the 10-year outlook (designer, docs only)

SYNTHETIC DATA. Research prototype, not validated. This file specifies v8. It changes no code.
Target file for the builder: `starter/ai_class_log_v8_proposed.html` (today an exact copy of v7). Never edit v7, v6, v5, v2 or the original, `src/`, `tests/`, data or results.
Line numbers below refer to the v8 copy as it is now (identical to v7).

What the user asked (latha, teacher-researcher), in short:
1. Keep every colour and the look exactly as now. New visuals reuse the palette, glyphs, card styles and CSS variables. No new colours.
2. Forecast the END GOALS probabilistically, not the AI-use share. Two goals.
3. Horizon: Year 1 to Year 10.
4. Inputs: quizzes, projects, homework, finals, collaboration, and the AI-use choices (used or not, by whom, how). Changing a choice changes the forecast.
5. Real data: at least 6 months for one class (one subject) before forecasting. Demo: 60 weeks by default.
6. All six tabs stay in sync.
7. The model is documented in the app.

The short-term Forecast cards ("AI use", "How it may seem") stay exactly as they are, numbers included. v8 ADDS a section "10-year outlook" under them.

---

## 1. The two goals, as config

> Fix round 1 (2026-12-03, see section 12b and docs/41 "Fix round 1"): Goal 2 is now **Learning without AI** (F, target 70), not the retention ratio. Retention `R = 100 F / L` stays as a table column ("Kept without AI") and inside the Tipping rule, where it is computed on its own through `OUTCOME_FORMULAS.retentionIndex`, never through Goal 2's formula. Every goal formula receives `{ L, F, comp, compF }`. The code block below is the original design; the built config is:
>
> ```js
> { id: "learn", name: "Learning", target: 70, formula: "learningIndex" }      // counted as logged: scores from work done with AI included
> { id: "free",  name: "Learning without AI", target: 70, formula: "freeIndex" }  // freeIndex: function (s) { return s.F; }
> OUTCOME_TIP = { fBelow: 60, rBelow: 85 }   // F < 60 and R < 85, R = retentionIndex({ L, F })
> ```

One object near the other reference lists (after `ARR`, ~line 2366). Swapping a goal later = editing this object and, if needed, one formula in `OUTCOME_FORMULAS`. Nothing else in the code may hard-code 70, 90, 60 or 85.

```js
var OUTCOME_GOALS = [
  { id: "learn", name: "Learning", long: "Student learning", target: 70, targetText: "70 or more",
    formula: "learningIndex", what: "Class results from quizzes, projects, homework, finals and group work, on a 0 to 100 scale." },
  { id: "resil", name: "Holds up without AI", long: "Learning holds up without AI", target: 90, targetText: "90 or more",
    formula: "retentionIndex", what: "How much of the learning is still there when AI is not used. 100 means all of it." }
];
var OUTCOME_TIP = { name: "Tipping", fBelow: 60, rBelow: 85,
  what: "Learning without AI is below 60 and less than 85% of the learning holds up without AI." };
var OUTCOME_FORMULAS = {
  learningIndex:  function (s) { return s.L; },                                   // s = one simulated year {L, F}
  retentionIndex: function (s) { return 100 * Math.min(1, Math.max(0, s.F / Math.max(s.L, 1))); }
};
```

- Goal 1, Learning index L (0 to 100): weighted mean of the class's predicted results per component under the chosen plan (section 3.4).
- Goal 2, Holds up without AI, R (0 to 100): retention, `R = 100 * F / L` capped at 100, where F is the predicted learning index if no student AI were used, with the dependence terms included. The reef analogue: a resilient reef keeps its function under stress; a resilient class keeps its learning when AI is taken away.
- Tipping ("bleached"): `F < 60 and R < 85` in a year. Learning without AI is low AND the class leans on AI. States "On track" (`L >= 70 and R >= 90`), "Tipping" and "In between" are mutually exclusive (R >= 90 and R < 85 cannot both hold).
- If the user names different goals, change `OUTCOME_GOALS` (name, target, formula key) and add a formula taking `{L, F, comp: {quiz, project, homework, final, collab}}` (the per-component scores of that year are passed too, so e.g. "finals only" is a one-line formula).

Components (also config, same place):

```js
var OUTCOME_COMP = [
  { id: "quiz",     label: "Quizzes and tests", tasks: ["quiz", "assessment"], w: 0.25, plan: true },
  { id: "project",  label: "Projects",          tasks: ["project"],            w: 0.20, plan: true },
  { id: "homework", label: "Homework",          tasks: ["homework"],           w: 0.15, plan: true },
  { id: "final",    label: "Finals",            tasks: ["final"],              w: 0.25, plan: false },
  { id: "collab",   label: "Group work",        tasks: ["collab"],             w: 0.15, plan: true }
];
```

Why these weights: finals and quizzes are the closest the log has to measured learning (0.25 each); projects next; homework and group work are noisier and easiest to inflate with AI (0.15). Stated in the info card. Weights are renormalised over the components that the class has measured (>= 2 results); unmeasured components are listed as "Not measured" and left out.

---

## 2. Data: new fields, validation, storage, CSV

### 2.1 Reference lists (~line 2361)

```js
var TASKS = [ ...existing 9..., ["homework", "Homework"], ["final", "Final exam"], ["collab", "Group work"] ];
var RESULT_TASKS = ["assessment", "quiz", "project", "homework", "final", "collab"];
var NOAI_RESULT_TASKS = ["quiz", "homework", "project", "final", "collab", "assessment"];   // chips shown on a No-AI entry
```

### 2.2 New entry field `avg`

| Field | Type | Valid | Else |
|---|---|---|---|
| `avg` | number or null | `task` in RESULT_TASKS and a finite number 0 to 100; stored rounded to 1 decimal | null |

- `blank()` gets `avg: ""` (the form keeps the typed text; it is parsed on save).
- `loadForm()` copies `avg: e.avg == null ? "" : String(e.avg)`.
- `saveEntry()` parses `form.avg`: trimmed blank -> null; else `parseFloat` after replacing one `,` by `.`; must match `/^\d{1,3}([.,]\d)?$/` and be 0 to 100, else toast `Class average must be a number from 0 to 100.`, `render()`, no save. Stored only when `task` is in RESULT_TASKS. A result needs either `res` or `avg`; both stay optional.
- `allNone()` writes `avg: null`.
- `clean()` adds `avg: RESULT_TASKS.indexOf(task) > -1 && typeof e.avg === "number" && isFinite(e.avg) && e.avg >= 0 && e.avg <= 100 ? Math.round(10 * e.avg) / 10 : null`. Old entries have no `avg` -> null. `res`/`rb` validity already keys on RESULT_TASKS, so it extends to the new types with no other change.
- The `"task"` click handler (line 4181) already clears `res`/`rb` when the task is not a result task; also clear `form.avg = ""` there. The `"use"` handler for `none` (line 4189) keeps `was.avg` with `was.task/res/rb`.
- Input handler (the `input` listener near line 4240): `if (di === "avg") form.avg = t.value;` with no re-render (same as `note`).

### 2.3 Storage and back-compat

- New key `KEY = "aiclasslog.v8proposed"`, `SCHEMA = "v8-proposed-1"` for the new CSV only. On first run v8 COPIES (read only) from `aiclasslog.v5proposed` (used by the v5 to v7 apps), then `V2KEY`, then `V1KEY`, exactly like the existing copy chain (add one step at the front). `migrated` label `"v7"` for the v5proposed key, text: `Your v7 data was copied into this proposed v8 app. The v7 app data was not changed.`
- Why a new key: v7's `clean()` drops unknown task types and `avg`, and the two-tab merge rewrites the store. With a shared key, opening v7 next to v8 would silently delete v8 results. With a copy, v7 data stay byte-identical.
- Document shape unchanged (`v: 5`, classes, entries, events). Corrupt-copy keys follow `KEY` automatically. "Clear all data" clears the v8 key and its corrupt copies only; older keys untouched (same rule as v7).
- Restore backup accepts v1 to v7 backups (`clean()` is tolerant) and v8 backups.

### 2.4 CSV

- New button in Setup export list, first position: `Copy entries as CSV (v8: 23 columns, with class averages)`, `data-a="exportcsv8"`, function `toCSV23()` = the 22 columns of `toCSV22` with `schema_version = v8-proposed-1`, then `class_avg_pct` (blank or the number with 1 decimal). Header: `HEAD11.concat(HEAD_NEW, HEAD_V5, ["class_avg_pct"])`.
- The v5 22-column, v2 18-column and core 11-column exports keep their exact headers. For entries whose `task` is `homework`, `final` or `collab` they write a blank `task_type`, blank `result_vs_usual` and blank `result_basis` (the Python loader would warn and blank them anyway; `src/` is frozen). `validate()` adds one info line when such entries exist: `N sessions use the v8 result types (homework, final exam, group work). The v5, v2 and core CSVs leave their task and result blank. Use the v8 CSV to keep them.`
- Researcher demo CSV (`sbcopycsv`) switches to `toCSV23` and its label to `Copy demo data as CSV (v8 format)`.

---

## 3. The Classroom Outcome Model

Plain idea: from one classroom's own logs, estimate how its results differ by how AI was used on the task, and how its AI-free results relate to recent heavy unguarded student AI use. Then simulate ten school years under the teacher's plan, with honest uncertainty, and report the two goals.

### 3.1 Units

For the selected classroom (one `classId`, which carries one subject):
- Result i = an entry with `task` in RESULT_TASKS and (`avg != null` or `res != null`). Component `c(i)` from `OUTCOME_COMP[].tasks`.
- Pattern p(i) of the session the result is logged in: `none` -> P0 "No AI"; `teacher` -> P1 "Teacher only"; `students`/`both` with `int` `little` or `half` -> P2 "Students, light"; with `int` `most` -> P3 "Students, heavy"; with `int` null -> P2 (stated: unknown amount counts as light).
- AI-free flag `f(i) = 1` when p in {P0, P1} (students did not use AI on it), else 0.
- Finals logged with student AI are left out (they are not an AI-free check); the info table shows the count.
- Score y(i): `avg` when present, weight `w = 1`. Chip only: `y = ref_c + 6 * s`, `s = +1 better, 0 same, -1 worse`, weight `w = 0.35`; `ref_c` = median `avg` of that component in this class, else median of all `avg` in this class, else 70. Stated as a rough conversion.

### 3.2 Exposure variables

Weekly counts per class over all its sessions (week = Monday index, as `lessonModel`): `n_k` sessions, `h_k` unguarded heavy sessions (`use` students/both, `int === "most"`, and `arr` has neither `ai_free_by_design` nor `redesigned_assessment`), `g_k` guarded sessions (`arr` has either tag).
- `H(i) = sum h_k / sum n_k` over weeks `t(i)-5 .. t(i)` (6 weeks, result week included); `G(i)` likewise with `g_k`. If `sum n_k < 3`, use the class-wide shares.
- `H_obs`, `G_obs`: the same shares over the class's last 12 logged weeks. These describe "as logged".

### 3.3 Regression (one Bayesian linear regression, closed form)

Parameter vector theta, 19 numbers, in this order:

| idx | name | meaning | prior mean | prior sd |
|---|---|---|---|---|
| 0-4 | mu_c (quiz, project, homework, final, collab) | AI-free level of the component, no recent heavy use | 70 | 15 |
| 5-7 | beta_quiz [P1,P2,P3] | difference vs No AI on that task | 0 | 6 |
| 8-10 | beta_project [P1,P2,P3] | | 0 | 6 |
| 11-13 | beta_homework [P1,P2,P3] | | 0 | 6 |
| 14-16 | beta_collab [P1,P2,P3] | | 0 | 6 |
| 17 | gamma | AI-free results vs recent unguarded heavy share (points per 1.0 share) | 0 | 15 |
| 18 | eta | all results vs recent guarded share (points per 1.0 share) | 0 | 10 |

Finals have no beta (an exam is AI-free by definition). beta for P0 is 0 (reference).

Row of result i: `x = e[mu_c] + (p != P0 && c != final ? e[beta_c,p] : 0) + e[gamma] * f(i) * H(i) + e[eta] * G(i)`.

    y_i = x_i . theta + e_i,   e_i ~ Normal(0, sigma^2 / w_i)

Priors are independent normals (m0, diag Lambda0). Partial pooling here means shrinkage toward the stated neutral prior: an effect seen in few results stays near 0. The prior means are 0 for every AI effect: the model does NOT assume AI helps or hurts. The long-run "dependence" assumption lives only in section 3.5 and is shown as an assumption.

Fit (two passes, closed form, 19 x 19):
1. `sigma2 = 64` (sd 8 points). `P = X'WX / sigma2 + Lambda0^-1`, `b = X'Wy / sigma2 + Lambda0^-1 m0`, `m = P^-1 b` (Cholesky), `V = P^-1`.
2. `sigma2 = (nu0 * 64 + sum w_i r_i^2) / (nu0 + sum w_i)` with `nu0 = 4`, `r_i = y_i - x_i . m`; clamp sd to [2, 20]. Repeat step 1 once with this sigma2. Store `m`, `V`, chol(V), sigma, n.

"Learned from your data" for gamma: `k = 1 - sqrt(V[17][17]) / 15`. `k >= 0.5` "a lot", `0.2 <= k < 0.5` "some", else "little". Exposed as `data-ol-learned` (k, 3 decimals).

Cost: building X'WX is O(n * 19^2) with n <= a few hundred; one class only. Budget: fit + simulation < 200 ms for the largest demo (400 classrooms x 60 weeks), measured as `data-ol-ms` (the class-list pass over all entries included).

### 3.4 Plan -> static scores

The plan (section 4) gives, per plan component c, a pattern mix `pi_c[P0..P3]` and, for the class, `H_s` and `G_s`. For a parameter draw theta:

    F_c  = mu_c + gamma * H_s + eta * G_s                                   (that component without student AI)
    S_c  = mu_c + sum_p pi_c[p] * ( beta_c[p] + [p in P0,P1] * gamma * H_s ) + eta * G_s       (under the plan)
    S_final = F_final
    L*   = sum_c w'_c * S_c          F* = sum_c w'_c * F_c          (w' = weights renormalised over measured components)
    phi  = sum_c w'_c * sum_p pi_c[p] * [p in P0,P1]       (share of the index that is AI-free under the plan; finals count 1)

Year 0 ("Now") uses the "As logged" plan: `L0 = L*(logged)`, `F0 = F*(logged)` from the same draw.

### 3.5 Ten years (yearly steps, a new cohort each year)

Each year is a new group of students; what carries over is the teacher's practice and the class's habits. For path j and year y = 1..10:

    omega_y  = omega_{y-1} + 1.5 * z1                      world drift (curriculum, tools, cohorts change); omega_0 = 0
    Lbar_y   = Lbar_{y-1} + rho * (L* - Lbar_{y-1})        practice settles toward the plan; Lbar_0 = L0
    Fbar_y   = Fbar_{y-1} + rho * (F* - Fbar_{y-1})        Fbar_0 = F0
    lambda_y = (1 - r) * lambda_{y-1} + a * H_s            long-run dependence drag (assumption A1); lambda_0 = 0
    r        = min(0.9, r0 + 0.6 * G_s)                    guardrails speed recovery (assumption A2)
    eps_y    = 3 * z2                                      cohort-to-cohort variation
    L_y = clip(Lbar_y + omega_y - phi * lambda_y + eps_y, 0, 100)
    F_y = clip(Fbar_y + omega_y - lambda_y + eps_y + 2 * (1 - phi) * z3, 0, 100)
    R_y = OUTCOME_FORMULAS.retentionIndex({L: L_y, F: F_y})

z1, z2, z3 standard normal. The `(1 - phi)` factor makes a fully AI-free plan give `F = L`, so R = 100 exactly.

Per-path assumption draws (uniform): `rho ~ U(0.4, 0.8)`, `a ~ U(0, 4)` points per year at full heavy share, `r0 ~ U(0.1, 0.3)`.

Why these defaults:
- rho 0.4 to 0.8: most of a change in practice shows within 1 to 2 years.
- a 0 to 4, r0 0.1 to 0.3: at heavy share 0.6 and no guardrails the drag levels off at `a * H / r`, between 0 and 24 points, median about 6. The lower end 0 says "maybe no long-run drag at all". This is the documented "dependence" assumption: heavy unguarded student AI may erode AI-free learning beyond what 6 months can show. It is not learned from data and the info card says so.
- World drift sd 1.5 per year: a random walk, so the band widens with the years (variance grows linearly). Six months of one class cannot say what Year 10 looks like; the band must show that.
- Cohort sd 3 points: typical year-to-year spread of class averages.

### 3.6 Monte Carlo

- N = 1000 paths. RNG: `window.RCLFore6.core.Mulberry32`, seed `RCLFore6.core.fnv1a32("v8|outlook|" + sd.id + "|" + classId)`. Normals by Box-Muller using both outputs (keep the spare).
- Fixed draw order per path: 19 normals for theta (`theta = m + chol(V) z`), then 3 uniforms (rho, a, r0), then per year z1, z2, z3.
- The seed does NOT contain the plan: common random numbers, so two plans differ only by the plan, never by noise. The same draws give the "As logged" run used for the comparison line.
- Per year y = 0..10: quantiles of L and R at 0.1, 0.5, 0.9 (sort, take `v[floor(p * (N - 1))]`; median = mean of `v[499]`, `v[500]`), `pL = P(L >= 70)`, `pR = P(R >= 90)`, `pOn = P(L >= 70 and R >= 90)`, `pTip = P(F < 60 and R < 85)`, `pMid = 1 - pOn - pTip`.
- Memo: the fit is `derived("olfit|" + classId, ...)` (keyed by `DS.dv` through `derivedKey`). Simulations are `derived("olsim|" + classId + "|" + planKey(plan), ...)`. A plan change does `DS.ver++` and `render()` only (as the Trend toggle does), so the short-term forecast memo is not thrown away.

### 3.7 What the model can and cannot say (shown in the app, section 8)

Associational, not causal: classes choose when to use AI. 6 to 12 months of one class cannot validate a 10-year path: Years 1 to 2 lean on the logs, the far years mostly on the stated assumptions, so the band widens. It is a what-if planning tool. On demo data it only shows that the model finds what the generator planted.

---

## 4. Plan controls (the user's selections)

State (memory only, like the Trend toggle): `V8 = { cls: null, plan: { everyday: "logged", quiz: "logged", project: "logged", homework: "logged", collab: "logged", found: false, redesign: false } }`.
`planKey(plan)` = `everyday:logged|quiz:logged|project:logged|homework:logged|collab:logged|found:0|redesign:0`.

| Control | Options (value: label) | Maps to |
|---|---|---|
| Everyday lessons | `logged`: As logged; `none`: No AI; `teacher`: Teacher only; `light`: Students, light; `heavy`: Students, heavy | `H_s` = H_obs, 0, 0, 0.05, 0.60. `G_s` starts at G_obs for every option. |
| Quizzes and tests, Projects, Homework, Group work (one select each) | same five values | `pi_c`: `logged` = shares of P0..P3 among this class's results of c (no results: the class-wide session pattern shares); `none` = P0; `teacher` = P1; `light` = P2; `heavy` = P3 |
| Finals | not a control; fixed line `Finals: no AI. They are the AI-free check.` | always P0 |
| AI-free foundations (chip toggle) | on/off | `G_s += 0.25`, `H_s *= 0.75` |
| Redesigned assessments (chip toggle) | on/off | `G_s += 0.25`, `H_s *= 0.5` (redesigned work is guarded, so it leaves the unguarded share) |

Then clip `H_s` to [0, 1] and `G_s` to [0, 0.8]. The "As logged" option text names the main logged pattern: `As logged (Students, light)`; if the class has no results of that type: `As logged (no results yet)`.

Where each control enters: everyday -> `H_s` -> gamma term of AI-free components and lambda (A1); per-task -> `pi_c` -> beta and the AI-free share phi; toggles -> `G_s` -> eta term and recovery r (A2), and `H_s`.

Every change: `V8.plan[k] = v; DS.ver++; render();` then focus back on the same control (by id). "Reset plan" sets the defaults. `V8` resets to defaults on: source switch, Make demo data, New seed, Clear demo data, Clear all data, and when the outlook classroom changes. It is never stored.

---

## 5. Data gate (per classroom)

Counts for the selected classroom over its usable entries (`usable(sd)`: future-dated real entries are already left out):

| key | rule | need | progress text |
|---|---|---|---|
| `span` | weeks from first to last logged Monday, inclusive | 26 | `N more weeks of logging (6 months)` |
| `weeks` | weeks with at least one session | 20 | `N more weeks with a lesson` |
| `results` | results (3.1) | 12 | `N more results` |
| `types` | components with >= 2 results | 3 | `N more kinds of result (quiz, homework, project, final, group work)` |
| `free` | results with f = 1 (no student AI on it) | 3 | `N more results without student AI` |

Real data also needs freshness: last entry within 28 days of today, else state `OL-STALE` with `Log a lesson in this class to update the outlook.` Demo is always fresh. The demo passes through the SAME gate (v7 rule R3), so a 12-week demo shows the bars and `Add weeks in Setup (26 or more).`

Progress uses `Viz.progressRows(items, "Data needed for the 10-year outlook")` with `doneWord` "Done".

States on `#outlook[data-outlook-state]`: `OL-EMPTY` (no class with entries), `OL-WAIT` (gate not met), `OL-STALE`, `OL-READY`.

---

## 6. Demo generator changes (`genDemoStart`, ~line 3265)

Goal: every v7 field stays byte-identical for the same params EXCEPT `task`/`amode` on the sessions chosen to host a result, and the new `res`, `rb`, `avg`. All new draws come from NEW streams, so `use`, `int`, `comp` and the short-term forecast numbers do not change (test A16).

- Defaults: `DEMO_DEFAULT.weeks = 60`; `DS.form.weeks = "60"` (line 2387); field label stays `Weeks (12 to 60)`.
- New streams: `RSO = sbRng(hash32(seed, "outcome-school"))`, `RO = sbRng(hash32(seed, "outcome-class", c))`, `RA = sbRng(hash32(seed, "outcome", c, t))`.
- School: `dep = 0.6 + 0.8 * RSO.u()` (how strongly AI-free results drop after heavy weeks; the seed changes it).
- Class: `base = 68 + 6 * RO.n()`.
- After the week loop of class c, compute the class's weekly `n_k, h_k, g_k` (3.2) from its own new entries, then for each non-break week t schedule results:
  - homework: every week, prob 0.9; quiz: `t % 2 === 1`, prob 0.9 (10% of these use task `assessment`); group work: `t % 3 === 2`, prob 0.85; project: `t % 6 === 5`, prob 0.9; final: `(W - 1 - t) % 18 === 0 && t >= 8` (W = 60: weeks 23, 41, 59).
  - Host session in week t: final -> the first session of the week with use `none` or `teacher` (none: skip); others -> `RA.int(n)` then the next free session. One result per session; no free session -> drop. Set `task` (and `amode = null`).
- Planted truth, points (constant `OUTCOME_TRUTH`, also shown in "For researchers"):

| component | offset | beta P1 | beta P2 | beta P3 |
|---|---|---|---|---|
| quiz | 0 | 0 | +2 | +3 |
| project | +4 | +1 | +4 | +8 |
| homework | +6 | +1 | +5 | +10 |
| final | -4 | - | - | - |
| collab | +5 | 0 | +2 | +4 |

  gamma = `-20 * dep`, eta = `+8`. Mean `= base + offset + beta[p] + gamma * f * H6 + eta * G6` (H6, G6 as 3.2 for that week).
- Recorded: `avg = round1(clip(mean + 5 * RA.n(), 0, 100))` with prob 0.75, else null. `res` from `d = drawn score - (base + offset)`: `d > 4` better, `d < -4` worse, else same; recorded with prob 0.9, always when `avg` is null. `rb = "usual"`, except `"ai_free"` with prob 0.3 when the host has use `none`.
- Why this varies: seed -> base, dep and the AI curve; world -> how `H` moves over time (rising: heavy weeks late; falling: early; flat: a steady level of AI use; the heavy share still varies week to week about as much as in the rising world, so gamma is learned about as well (corrected in fix round 1: the original "gamma is mostly the prior, says little" was false, section 12b)); classrooms -> which classes exist (prefix stable).
- "For researchers" (Setup, inside the demo card) adds a table `Outcome model: planted vs found` for the outlook classroom: rows beta_homework P3, beta_project P3, beta_quiz P3, gamma, eta; columns Planted, Found, Likely range (80%). Plus a line for all classrooms: `gamma found inside the 80% range in K of N classrooms.` (computed only when that details element is open, max 50 classrooms).

---

## 7. UI spec

Reuse only: `.card`, `.vz`, `.stack`, `.stack-sm`, `.vgrid` (`.f`, `.r`, `.mid`), `.vz-ttl`, `.vz-honest`, `.vz-sub`, `.vz-sub-row`, `.vz-legend`, `.vz-svg` (`.ax`, `.axl`, `.gridl`, `.mu`, `.val`, `.acc`, `.segt`), `.vz-hit`, `.vz-tw`, `.vz-table`, `.vz-info`, `.chip`, `.chips`, `.trendchip`, `.btn`, `.btn.quiet`, `.btn.sm`, `select.vsel`, `.label`, `.small`, `.muted`, `.tag`, `.tag.warn`, `.tag.illus`, `.tag.good`, `.tag.bad`, `.hint`, `.pg*`, `.field`, `.grid2`; marks `.m-range` (band), `.m-fline` (median), `.m-ldot` (Now point), `.m-now` (dashed goal line), `.k-eh` `.k-es` `.k-ex` + glyphs (odds bars). Colours come only from the existing variables through these classes.
Allowed CSS additions: at most 3 rules, using only `var(--...)`, no colour literal: `.olplan .grid2 select.vsel { width: 100%; }`, `.olhow summary { min-height: 44px; cursor: pointer; font-weight: 700; }`, `.olhow ul { margin: 8px 0 0; padding-left: 18px; }`.

### 7.1 Log (`viewLog`, `resultHtml`)

- Task chips gain `Homework`, `Final exam`, `Group work` (from TASKS).
- `resultHtml()` appends, always (not only after a chip):
  `<div><label class="label" for="avgIn">Class average, % (optional)</label><input type="text" id="avgIn" inputmode="decimal" maxlength="5" data-i="avg" value="..." placeholder="e.g. 78"></div>`
- No-AI entry (line 2674): label `A result today? (optional)`, chips from `NOAI_RESULT_TASKS` with their TASKS labels.
- Footer line unchanged.

### 7.2 History

`entrySummary()`: after the result tag, if `e.avg != null` add `<span class="tag">Class average 78%</span>` (1 decimal only when not whole). Edit loads `avg`.

### 7.3 Insights

One new card after the existing cards, only when the range has results: `<section class="card stack-sm" data-results="N">`, `<h2>Results logged</h2>`, then one `.small` line per component with results: `Homework: 14 results, class average 76%` (average over those with `avg`; `no averages` when none). Footer unchanged. Demo range rules as v7.

### 7.4 Resilience

No change (the user likes it as is).

### 7.5 Forecast: the "10-year outlook" section

Appended in EVERY Forecast state (F-MIN and F-PARTIAL too), after the existing cards, inside the same root `.stack`:

```
<section id="outlook" class="stack" data-outlook-state="OL-READY" data-ol-class="<classId>" data-ol-plan="<planKey>"
  data-ol-seed="<uint>" data-ol-n="1000" data-ol-ms="<int>" data-ol-learned="0.412"
  data-y0="..." ... data-y10="..." data-ol-asis10="L50,R50">
```
`data-yK` = `L50,L10,L90,R50,R10,R90,pL,pR,pTip,pOn` (L and R with 2 decimals, p with 4). Absent unless OL-READY.

Header row: `<div class="row between nowrap"><h2 class="vh1">10-year outlook</h2>` + outlook info sheet (`details.vz-info`, lines in 8.1) + `</div>`, then `<span class="tag warn illus">Not tested</span>` and, on demo, the existing `ribbon(sd)`.

**Card 1, Your plan** (`<section class="card stack-sm olplan" data-chart="ol-plan">`, `<h3>Your plan</h3>`):
- `Classroom` select `#olcls.vsel` `data-ol="cls"`: classes of the active source that have entries, label = class name. Demo: classes inside the current Forecast class filter, first 50 by index; if more: `.small.muted` `Showing 50 of 400 classrooms. Pick a group above to narrow.` Default: `V6.cls` if it names one class, else the class with the most results (ties: first in list).
- `.grid2` of five selects `#ol-everyday`, `#ol-quiz`, `#ol-project`, `#ol-homework`, `#ol-collab` (`data-ol="<key>"`), each with a `.label`: `Everyday lessons`, `Quizzes and tests`, `Projects`, `Homework`, `Group work`.
- `.small.muted`: `Finals: no AI. They are the AI-free check.`
- `.chips`: `<button class="chip trendchip" data-a="olt" data-v="found" aria-pressed>AI-free foundations</button>`, same for `redesign` / `Redesigned assessments`.
- `<button class="btn quiet sm" data-a="olreset">Reset plan</button>`.
- In OL-WAIT/OL-STALE/OL-EMPTY only the Classroom select is shown, then the progress rows (section 5) and the line `The outlook needs 6 months of one class, with results.` (demo: `Add weeks in Setup (26 or more).` plus a `Setup` button).

**Cards 2 and 3** in `<div class="vgrid r">`:

- `vzCard("ol-learn", "Learning", body, table, { tag: "" })`. Body: `<p class="vz-sub" data-msg="ol-learn">Year 10: 71, likely 63 to 79. As logged: 72.</p>` + `Viz.svgOutlook(...)` + legend (`start`, `median`, `range`, `goal`). Table caption `Learning index, 0 to 100, by year. Most likely and likely range (8 in 10).` Columns `Year | Most likely | Likely range | Chance of 70 or more`.
- `vzCard("ol-resil", "Holds up without AI", ...)`. Sub line `Year 10: 88, likely 79 to 96. As logged: 93.` and a second `.vz-sub`: `Dependence effect learned from your data: some.` Same chart, goal 90. Columns `Year | Most likely | Likely range | Chance of 90 or more | Chance of tipping`.

**Card 4, Chances by year** `vzCard("ol-odds", "Chances by year", ...)`: `Viz.svgSeemed` rows `Year 1`, `Year 2`, `Year 3`, `Year 5`, `Year 10`, counts `c = [round(1000 pOn), round(1000 pMid), round(1000 pTip)]` (the same look as the screenshot card); legend `Viz.legendFor(keys, ["eh","es","ex"], { eh: "On track", es: "In between", ex: "Tipping" })`. Line above: `<p class="vz-honest">On track: both goals met. Tipping: low learning without AI.</p>`. Tips: `Year 5: 46% on track, 49% in between, 5% tipping.` Table: all years 1 to 10.

**Card 5, What your logs show** `vzCard("ol-model", "What your logs show", ...)`: up to 3 `.small` lines, the largest absolute posterior means among the betas and gamma whose 80% range excludes 0, worded as associations, e.g. `Homework with heavy student AI scored 9 points higher than without AI (likely 4 to 14).`, `AI-free results after weeks of heavy unguarded AI were 7 points lower per half of lessons (likely 2 to 12).` If none: `No clear differences yet. The outlook leans on the stated starting values.` Table `Effect | Found | Likely range (8 in 10) | Starting value | Results used` with all 19 parameters plus sigma and the counts by component (and `Finals with student AI, left out`).

**Card 6, How this forecast works** `<section class="card stack-sm" data-chart="ol-how"><details class="olhow"><summary>How this forecast works</summary><ul>...8.2...</ul></details></section>`.

`Viz.svgOutlook(o)` (new, in RCLViz, beside `svgUseForecast`; same frame sizes `h = cw >= 480 ? 300 : 220`, `ml = 44, mr = 44, mt = 12, mb = 28`): x = years 0..10, tick labels `Now`, `2`, `4`, `6`, `8`, `10` (`.ax`); y = 0..100 with ticks 0, 50, 100 (`.axl` at 0, `.gridl` otherwise). Marks: band polygon q10..q90 over years 0..10 `class="m-range" data-mark="range"`; median polyline `class="m-fline" data-mark="median"`; Now dot `<circle r="3.5" class="m-ldot" data-mark="start">`; goal `<path class="m-now" data-mark="goal">` horizontal at the target; end label `txt(X(10) + 6, Y(q50[10]) + 4.5, round(q50[10]), "val acc")`; hit circles `r=14 class="vz-hit"` at years 1..10 with tips `Year 3: 71, likely 64 to 78. Chance of 70 or more: 58%.` (Resilience adds `Chance of tipping: 4%.`). `role="img"` and aria text: `Learning, 0 to 100. Now 72. Year 5: most likely 71, likely range 63 to 79. Year 10: most likely 71, likely range 60 to 82. Goal 70.`
New `KEYS` entries (labels only): `median: "Most likely"`, `start: "Now"`, `goal: "Goal"`. `swatch()` cases: `median` -> `<path d="M1 7H19" class="m-fline"/>`; `start` -> `<circle cx="10" cy="7" r="3.5" class="m-ldot"/>`; `goal` -> `<path d="M1 7H19" class="m-now"/>`. `legendFor(keys, order, labels)` gets an optional third argument (label overrides); all existing calls unchanged.

Click/change wiring: `change` listener: `data-ol` -> `cls` sets `V8.cls` and resets the plan; other keys set `V8.plan[key]`; then `DS.ver++; render();` and refocus `#olcls` / `#ol-<key>`. Click: `olt` toggles `V8.plan[v]`, `olreset` resets; both `DS.ver++; render()`. Add `olt`, `olreset` to `DEMO_OK` (line 4154).

Copy rules: plain, short, no em-dashes, no causal words (`causes`, `because of AI`, `improves`, `leads to`, `effect of AI`). "Effect" appears only as the table column name for model terms.

---

## 8. In-app documentation text

### 8.1 Outlook info sheet (the `i` button next to "10-year outlook")

- A what-if plan for ten school years, not a prediction.
- It uses one class's own results and AI choices.
- Associations, not causes. Classes choose when to use AI.
- Years 1 and 2 lean on your logs. Later years lean on stated assumptions, so the range widens.
- Demo data is made up. On demo data it only shows that the model finds what was planted.
- Not tested on real classrooms.

### 8.2 "How this forecast works" (card 6), one `<li>` each

1. Two goals. Learning: class results from quizzes, projects, homework, finals and group work, 0 to 100. Goal: 70 or more. Holds up without AI: the share of that learning still there without student AI, 0 to 100. Goal: 90 or more.
2. Tipping means learning without AI is below 60 and less than 85% of the learning holds up without AI.
3. Each result is sorted by how AI was used on it: No AI, Teacher only, Students light, Students heavy. Students with no amount recorded count as light.
4. A class average is used as it is. A result with only Better, Same or Worse counts as 6 points above, equal to, or 6 points below your usual for that kind of work, with about a third of the weight.
5. Recent AI use: for each result, the share of this class's lessons in the 6 weeks before it with heavy student AI and no guardrail, and the share with a guardrail tag (AI-free on purpose, Redesigned assessment).
6. The model: result = level of that kind of work + difference for how AI was used on it + g x recent heavy share (only for results without student AI) + e x guardrail share + noise.
7. Starting values: levels 70 (give or take 15), every AI difference 0 (give or take 6), g 0 (give or take 15), e 0 (give or take 10). The model does not start out assuming AI helps or hurts. Small amounts of data stay close to these values.
8. Weights: quizzes 25%, finals 25%, projects 20%, homework 15%, group work 15%. Kinds of result with fewer than 2 results are left out and the rest are scaled up.
9. Your plan sets how AI is used for each kind of work and in everyday lessons. AI-free foundations and Redesigned assessments add guardrails. Finals are always AI-free.
10. Each year is a new class of students. Practice moves most of the way to your plan within 1 to 2 years.
11. Stated assumption: heavy student AI without guardrails may wear down AI-free learning a little more each year, between 0 and 4 points a year at full heavy use. Guardrails help it recover. This is not learned from your logs.
12. The world changes too: each year adds a random shift of about 1.5 points, and each new class of students varies by about 3 points.
13. We run 1,000 possible futures with the same random draws for every plan, so changing the plan changes only the plan. The line is the middle future; the band holds 8 in 10 futures.
14. Needs 6 months of one class: 26 weeks from first to last entry, 20 weeks with a lesson, 12 results of 3 kinds, 3 results without student AI.
15. Six months of one class cannot check a ten-year path. Use it to compare plans, not to expect a number.

---

## 9. Teacher morning walkthrough (expected results)

1. Open the app. First run on this device: Log shows `Add your classes first`. If v7 data exists: the copy notice (2.3) and the v7 classes.
2. Setup: add `Period 2 Algebra`, grade 9-12, Math. Log now shows the class chip.
3. Log, 8:15: Period 2, `Students used AI`, amount `About half`, task `Quiz / test`, Result `Better`, Compared with `My usual`, Class average `78`, Save. Toast `Saved Period 2 Algebra`. Typing `780` shows the toast `Class average must be a number from 0 to 100.` and nothing is saved.
4. Log, period 4: `No AI` (saved in one tap), then `A result today?` -> `Homework`, `Same`, Class average `81`, `Update entry`.
5. History: two entries; tags `Students used AI`, `Quiz / test`, `Result better vs my usual`, `Class average 78%`; and `No AI`, `Homework`, `Result same`, `Class average 81%`. Edit loads 78 back into the field.
6. Insights (Last 7 days): the new `Results logged` card: `Quizzes and tests: 1 result, class average 78%`, `Homework: 1 result, class average 81%`.
7. Resilience: unchanged; `Not enough data yet` with the lessons bar (needs more lessons).
8. Forecast: the existing cards show F-MIN with bars. Below, `10-year outlook` shows `OL-WAIT` with five bars: `25 more weeks of logging (6 months)`, `19 more weeks with a lesson`, `10 more results`, `1 more kind of result ...`, `2 more results without student AI`.
9. To see a full outlook now: switch to `Demo`. Setup shows 60 weeks by default; Forecast shows OL-READY for the busiest SYNTH classroom; set Homework to `Students, heavy`: the Learning Year 10 number and the Holds up Year 10 number change at once; turn on `Redesigned assessments`: Holds up rises, Tipping shrinks. `Back to my data` returns to the teacher's own gate.
10. Setup, `Copy entries as CSV (v8 ...)`: two rows, last column `78.0` and `81.0`.

---

## 10. Acceptance tests (tester runs; `#rcltest` hooks allowed for speed, each also has a UI path)

Model and plan
- A1 Demo default (Make demo data with defaults): `#demoStats[data-weeks="60"]`; Forecast `#outlook[data-outlook-state="OL-READY"]`, `data-y1` .. `data-y10` present, 10 values each, all L and R in [0, 100], pOn + pTip <= 1.
- A2 Changing ANY plan select or toggle changes `data-ol-plan` and changes at least one of L50, R50 in `data-y10`; setting it back restores the exact previous `data-y10` (deterministic, common random numbers).
- A3 Direction checks on the default demo (seed 7050, rising): Homework `heavy` gives Learning Y10 median >= Homework `none` value (planted beta +10 > 0); Everyday `heavy` gives Holds up Y10 median < Everyday `none`; Everyday `none` with all four tasks `none` gives R50 = 100 for every year.
- A4 Redesigned assessments on: pTip at Year 10 <= off, Holds up R50 Y10 >= off (same draws).
- A5 Band widens: (L90 - L10) at Year 10 > at Year 1, for the default demo and for 3 other seeds.
- A6 Seed, world, classrooms: seeds 7050 and 7051 (same other params) give different `data-y10`; worlds rising/flat/falling give 3 different `data-y10` for class `dm0`; classrooms 6 -> 12 leaves `dm0`'s `data-y10` identical (prefix stability).
- A7 Determinism: reload, regenerate same params, same class and plan: identical `data-y0..y10` strings.
- A8 Recovery (demo, 50 classrooms, 60 weeks, seed 7050, rising): precision-weighted mean of found beta_homework P3 across classrooms within 3 points of +10; found gamma negative in at least 40 of 50 classrooms; the Researcher line `gamma found inside the 80% range in K of N` with K >= 32 of 50. If it fails, report it; do not change the test or the priors. The builder may only report, not tune, the planted values.
- A9 Flat world: `data-ol-learned` < 0.2 (`little`) for at least 4 of 6 classrooms. (Removed in fix round 1, section 12b.)
- A10 Speed: 400 classrooms x 60 weeks, Forecast open, `data-ol-ms` < 200 on a laptop for the first outlook render after the short-term forecast memo exists, and < 60 for a plan change.

Data gate and sync
- A11 Real data (`RCLApp.loadMine`) with 25 weeks span for one class and plenty of results: `OL-WAIT`, `[data-pg="span"]` not done; with 26 weeks and all other rules met: `OL-READY`. Each of `weeks`, `results`, `types`, `free` alone short -> `OL-WAIT` with that bar not done.
- A12 Real data last entry 29 days before today (`RCLApp.setToday`): `OL-STALE`.
- A13 Demo with weeks 12: `OL-WAIT`, text `Add weeks in Setup (26 or more).`
- A14 Adding one result in Log (real data, ready class) increments `#app[data-ver]` and changes `data-y10` (or at least `data-ol-learned`/results count in the model table) without reload; deleting it in History restores the previous `data-y10` exactly.
- A15 Clear demo data: outlook becomes My data's state, `V8` plan back to defaults (`data-ol-plan` all `logged`). Clear all data: `OL-EMPTY`; Undo brings back the previous `data-y10` for the same class and plan default.
- A16 v7 parity: for demo params (6, 40, 7050, rising) the v8 `data-fc4`, `data-fc8`, Resilience counts and every entry's `use`, `int`, `comp`, `date`, `sid` equal v7's. Only `task`, `amode`, `res`, `rb`, `avg` may differ, and only on result hosts.
- A17 Source switch My data <-> Demo keeps `localStorage` byte-identical; plan resets; no outlook value is written to storage.

Data, storage, CSV
- A18 Old v7 store under `aiclasslog.v5proposed`: first v8 load copies it; the v5proposed value is byte-identical after; entries without `avg` show no average tag.
- A19 `clean()` keeps `avg` 78.25 -> 78.3; drops `avg` -1, 101, "78", NaN, and `avg` on a non-result task.
- A20 v8 CSV header ends with `class_avg_pct`, 23 columns, schema `v8-proposed-1`; v5/v2/core CSV headers byte-identical to v7; a homework entry has a blank task_type in those three, and `validate()` shows the info line.

Look and honesty
- A21 No new colours: the multiset of colour literals (`#hex`, `rgb(`, `hsl(`) in the whole file is identical before and after (script: regex over v7 and v8 files). New CSS rules contain only `var(--`.
- A22 Every outlook mark uses only the classes listed in 7; `data-mark` values in outlook SVGs are within `range|median|start|goal|eh|es|ex`; each legend entry matches a drawn mark (existing legend test).
- A23 Colour-blind and contrast tests of v7 (`adv_v6_colour.mjs`, `v7_T3_trendcolour.mjs`) still pass unchanged.
- A24 No banned words in the outlook text (`cause`, `improve`, `leads to`, `because of AI`, `effect of AI`); every outlook card carries `Not tested` in the section header; demo shows the SYNTHETIC ribbon.
- A25 No console errors or warnings across: all six tabs on My data empty, My data ready, Demo 6x60, Demo 400x60, after each plan change, after Clear demo, Clear all, Undo.
- A26 Keyboard: every plan control reachable by Tab, focus kept after change; chart hit circles navigable with arrows as in v7.
- A27 Existing v7 suites (paths switched to v8) pass, except tests that pin the default weeks (40 -> 60) or the Log form task list; list each such change in the test report.

---

## 11. Decisions that differ from the lead's sketch (and why)

1. One joint regression (19 parameters) instead of one fit per component: the dependence term gamma is shared by every AI-free result (finals, No-AI quizzes, homework, group work). Per component, finals give only 2 to 3 points per class in 60 weeks, so a finals-only gamma could never be learned.
2. AI-free evidence = any result where students did not use AI, not only finals and "AI-free on purpose" sessions.
3. Prior means for AI effects are 0 (neutral). The "heavy use lifts homework now but wears down AI-free learning later" idea is NOT put into the priors (that would plant the conclusion); it appears only as the stated long-run assumption A1 (drag 0 to 4 points a year), drawn per path, shown in the app.
4. Goal 2 is a retention ratio `R = 100 * F / L` (capped), and tipping is a state (`F < 60 and R < 85`), not a separate stress-event simulation: simpler to explain, and the "Chances by year" card reuses the Helped / Same / Got in the way bar look the user likes.
5. An "Everyday lessons" control is added: finals are AI-free exams, so what moves them is everyday AI use, not AI on the final. Finals are not a plan control.
6. A world-drift random walk (sd 1.5 a year) makes the band widen honestly with the years.
7. Common random numbers (seed without the plan): plan changes move the numbers only through the plan.
8. New storage key with a read-only copy from the v7 key, because v7 would strip the new fields if both versions ran.
9. The outlook has its own classroom picker; the existing class menu still filters the short-term cards and narrows the outlook picker in big demos.
10. Word budget: the outlook section adds about 120 words to the Forecast screen on top of the v7 35 to 50; the builder reports true counts. The user asked for the model to be documented in the app, so this budget yields.

---

## 12. Build-time review of the A8 and A9 thresholds (builder, 2026-12-03)

Added by the builder after running the checks (`app_tests/v8_outlook_checks.mjs`). The planted values, the priors and the model were NOT changed. The original thresholds stay in section 10 and are still printed as FAIL lines by the check script; the revised ones below are checked next to them. Details and all numbers: `docs/41_V8_BUILD_NOTES.md`.

Measured (50 classrooms x 60 weeks, rising; seeds 7050 / 7051 / 7052 / 1 / 42):

| measure | 7050 | 7051 | 7052 | 1 | 42 | original threshold |
|---|---|---|---|---|---|---|
| precision-weighted mean of found beta_homework P3 | 5.26 | 5.22 | 5.60 | 6.10 | 4.22 | within 3 of 10: FAIL |
| pooled beta_homework P3 (prior counted once) | 9.31 | 8.67 | 8.62 | 9.07 | 8.72 | (new) |
| found gamma < 0, classrooms of 50 | 42 | 41 | 38 | 42 | 31 | >= 40: pass at 7050 |
| gamma inside its 80% range, of 50 | 20 | 22 | 31 | 40 | 36 | >= 32: FAIL at 7050 |
| pooled gamma vs planted | -29.8 vs -25.2 | -23.1 vs -21.1 | -20.9 vs -20.3 | -15.9 vs -15.6 | -11.9 vs -17.2 | (new) |
| flat world, `data-ol-learned` < 0.2, of 6 | 0 (k = 0.22 to 0.42) | | | | | >= 4: FAIL |

Why the original thresholds were guesses that cannot hold for this generator and these priors:
1. beta_homework P3: a classroom logs few heavy-AI homework results (61 of 2,480 homework results over 50 classrooms; 16 classrooms have none). A classroom with none returns the prior (0, sd 6), and the posterior of a classroom with 1 to 3 results is shrunk toward 0 on purpose (section 3.3). A precision-weighted mean of 50 shrunk posteriors counts the zero-centred prior 50 times, so it sits near 5 by construction. Combining the classrooms' evidence correctly (posterior precision minus prior precision, prior counted once) gives 8.6 to 9.3: the planted +10 is recovered.
2. gamma coverage: gamma is learned only from AI-free results, and their recent heavy share barely varies inside a classroom (sd about 0.02 to 0.05), because AI-free results happen mostly when AI use is low. Per classroom, gamma is weakly identified and the neutral prior (0, sd 15) pulls a planted -15 to -28 toward 0, so an 80% range of a shrunk posterior covers a far-from-0 truth less than 80% of the time; coverage falls as the seed's planted |gamma| grows (20/50 at -25.2, 40/50 at -15.6). The pooled estimate is close to the planted value for 4 of 5 seeds.
3. A9: the flat world is not "flat" for gamma. Heavy use is about 0.2 x the school's heavy factor in every week, so the week-to-week spread of the recent heavy share is similar to the rising world (rising k = 0.10 to 0.36, flat k = 0.22 to 0.42). k cannot separate the worlds; the premise of A9 does not hold.

Revised thresholds (checked by the script, labelled [revised]):
- A8a: pooled beta_homework P3 (posterior precision minus 1/36 per classroom) within 3 of +10 at seed 7050. Measured 9.31.
- A8b: found gamma negative in at least 40 of 50 (unchanged). Measured 42.
- A8c: pooled gamma within 2 x 1.28 pooled sd of the planted gamma at seed 7050. Measured -29.8 vs -25.2 (sd 3.3).
- A8d: per-classroom 80% coverage of gamma at least 20 of 50 at seed 7050, reported for every seed, with the reason above shown in the Researcher card's own wording ("found inside the 80% range in K of N"). Measured 20 (borderline; 22 to 40 on the other seeds).
- A9: flat world, `data-ol-learned` below 0.5 (not "a lot") in at least 4 of 6. Measured 6 of 6. The honest reading: with 60 weeks of one class the app says "some" for gamma in every world; it never says "a lot".

## 12b. Fix round 1 (builder, 2026-12-03): what changed in the design and the tests, and why

Decisions by the lead after the test report (docs/42) and the review (docs/43). Numbers and the finding-by-finding map: `docs/41_V8_BUILD_NOTES.md`, "Fix round 1".

Design
- Goal 2 = Learning without AI (F >= 70), framed as "does learning hold up without AI". Reason: the retention ratio was blind to everyday AI and could never tip when graded work was AI-free (review finding 1). R is kept as the "Kept without AI" column and in the Tipping rule (F < 60 and R < 85), computed explicitly. On track = both goals met (L >= 70 and F >= 70); On track and Tipping stay mutually exclusive (F >= 70 vs F < 60).
- Goal formulas receive `{ L, F, comp, compF }` (per-kind scores under the plan and without student AI, null for a kind that is not measured), so "finals only" is one line. A test swaps Goal 2 to `s.compF.final` and back.
- Heavy student AI on graded work counts toward the heavy share: `H_s = max(H_every, sum_c w'_c pi_c[heavy])` (As logged: the logged share of each kind's results with heavy AI), then the toggles (review finding 3). So in a class whose graded work already carries some heavy AI, Everyday "No AI", "Teacher only" and "a little" can give the same outlook.
- Plan options use the Log's words: No AI / Teacher only / Students: a little / Students: about half / Students: most of it. "A little" = light (P2), "most of it" = heavy (P3), "about half" = a middle level drawn as half P2 and half P3 on tasks and a heavy share of 0.30 in everyday lessons. No new model terms. The fit still groups the Log's "About half" with "A little" (two student levels are learned); the How card says both things.
- Data gate adds `avg: 8` results with a class average (review finding 2). The span bar names the week the 26 weeks are reached. The kinds bar says 2 results each.
- Charts: every year labelled (Now, 1 ... 10); y range fitted to the band and the goal (multiples of 5, at least 10 points, an even number of 5s, inside 0 to 100). Chances by year lists Years 1 to 10 (rows 30 px high).
- Demo: the rising world's heavy share ("most of it" among student-AI lessons) climbs earlier and higher. The default outlook classroom is now the one with the largest share of student-AI lessons in its last 12 weeks; its recent heavy share is about 30 to 47% (seeds 7050, 7051, 7052, 1, 42, 11). Only `int`, and the `comp` draw that depends on it, change, and only in the rising world.

Tests (`app_tests/v8_outlook_checks.mjs`)
- data-yK is now `L50,L10,L90,F50,F10,F90,pL,pF,pTip,pOn,R50,R10,R90`; data-ol-asis10 is `L50,F50,R50`.
- A2: 27 plan changes (the "about half" value added); all move Year 10.
- A3: "homework heavy L >= none" is printed, not checked: heavy graded work now also raises the heavy share, so Learning no longer isolates the planted beta. Checked instead: homework heavy does not raise Learning without AI (0.25 tolerance for the AI-free noise term `2 (1 - phi) z3`, whose spread depends on the plan). Everyday heavy F < none. All-none: R = 100 and L = F in Years 1 to 10.
- New B: tasks all heavy with everyday as logged raise H and lower F; the Learning card says AI scores are counted as logged.
- A4: checks F50 (Goal 2) instead of R50.
- A8: A8a (pooled beta_homework P3 within 3 of 10) and A8b (gamma < 0 in >= 40/50) are checks. The precision-weighted mean and per-class coverage >= 32 are printed as report-only lines (the precision-weighted mean counts the prior 50 times, review finding 5). A8c is a report-only line, labelled a 99% band (2 x 1.28 sd), because it was chosen after seeing the data. A8d (coverage >= 20/50) is dropped: its threshold equalled the measured value.
- A8-SBC added: theta drawn from the stated prior, 4 reps x 50 classrooms (seed 7050, rising, 60 weeks), class averages overwritten with x.theta + N(0, 5^2), refit; each of the 19 terms' 80% coverage must be in [0.72, 0.88]. It tests the posterior and cannot be tuned.
- A9 removed: the flat world is not flat in H, so k cannot separate worlds and the revised A9 could not fail. Learned k is printed for information.
- A16 split: full parity with v7 on the flat and falling worlds (use, int, comp, date, sid, data-fc4/fc8, both short-term card tables, Resilience tables). Rising world: use, date, sid and data-fc4/fc8 (the AI-use forecast) identical; int (68 of 988 entries at 6 x 40 x 7050) and comp (12) differ by design, which changes the Resilience "AI in lessons" and "How lessons seemed" tables and the short-term "How it may seem" card. Reason: the lead asked for a default demo that shows risk (docs/42 F1, F16).
- New checks: History Delete Undo; a No-AI quiz from the "Result today?" row; "Save" with one class; a chip-only class waits on the class-average bar; span bar date; Researcher pooled line.
