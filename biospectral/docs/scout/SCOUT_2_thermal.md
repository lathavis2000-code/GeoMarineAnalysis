# SCOUT 2: thermal transients and heat management

Status: gate passes, but novelty fails on the core capability. Snippet-only search (no full texts opened); "we could not find" = this search only.

## Physics-fit gate
- G1 (modes meaningful): PASS, with a caveat. Heat conduction is linear, purely overdamped: relaxation times tau_n = 1/lambda_n, no oscillation, so "modes" are exponential decay rates. Generalised problem is K u = lambda C u (C = rho*cp), so the toolkit's c-only operator must gain a mass-matrix field. Estimates tau_1 = L^2/(pi^2 alpha) (1D, own calculation; alpha handbook values ~): Cu 1.1e-4 m2/s, L=5 cm: 2.3 s; Al 9.7e-5, 5 cm: 2.6 s; Si die 8.8e-5, 1 cm: 0.115 s; polymer 1.2e-7, 1 cm: ~84 s; Li-ion cell alpha ~1e-6 to 1e-5 (assumed, unverified): ~2.5 s through a 5 mm thickness, ~400 s across a 20 cm in-plane span. Observable with thermocouple/IR cameras. Caveat: only the slowest 1-3 modes are visible after t > tau_2; higher-mode targeting is practically unobservable (same overdamping lesson as the gel idea).
- G2 (spectral targeting adds value over direct end-metric optimisation): WEAK. Transient end metrics (time-to-threshold, peak temperature, delay) can be optimised directly with adjoint/modal-reduced transient TO. Eigenvalues are only a cheap surrogate for response time, which is exactly how the prior art uses them. Localisation of slow modes has a plausible meaning (a hot-spot/buffer region that holds heat) but nobody needs the IPR; they need peak T or delay.
- G3 (inputs/validation): PASS. Conductivity and capacity are well characterised; cheap benchmarks (laser flash, IR-camera transient on 3D-printed/porous plates) exist.

## 1. Field snapshot
- Eigenvalue as transient-response proxy in topology optimisation is established: Hyun and Kim, level-set TO using the fundamental thermal eigenvalue, Int. J. Heat Mass Transfer 2021, https://www.sciencedirect.com/science/article/abs/pii/S0017931021004774 (snippet only).
- Earlier eigenvalue-maximising thermal metastructure for rapid dissipation, https://www.sciencedirect.com/science/article/abs/pii/S1359431118355443 (snippet only).
- Onodera and Yamada 2025, eigenvalue plus steady-state constraints for thermal and vibration effects, https://www.sciencedirect.com/science/article/pii/S0017931025004235 (snippet only).
- Lyapunov-equation transient TO for thermo-optic modulators, https://www.sciencedirect.com/science/article/abs/pii/S0017931019350161 (snippet only).
- Transient thermal cloaks via rescaled diffusion / heat-capacity profiles, https://arxiv.org/abs/1305.2871 and https://arxiv.org/pdf/1305.3197 (snippet only).
- PCM/latent-heat TO: https://pure-oai.bham.ac.uk/ws/files/54285881/IJHMT_PcmDiffusion_open.pdf (snippet only). Graded heat-conduction trapping: https://arxiv.org/pdf/2205.08781 (snippet only).

## 2. Prior art per capability
| Capability | Verdict | Note |
|---|---|---|
| Eigenvalue-targeted design (fundamental eigenvalue, target response time) | KNOWN | Hyun and Kim state target-period settings give different topologies; this is the core idea already. |
| Multiple eigenvalue targets / spectrum shaping | PARTIAL | We could not find thermal work shaping several eigenvalues simultaneously; but low value (see G1 caveat). |
| Mode localisation (IPR) of diffusion modes | None found for thermal TO | Found only phonon/Anderson work, a different regime. Little demand. |
| Diffusion reach / barrier under hard cap | Cloaks and shields known | Steady and transient cloaking cover barrier/delay. |
| Feasibility (trade-off) maps | PARTIAL | Eigenvalue vs steady-state constraint trade-offs appear in Onodera-Yamada (snippet). |
| Fair-null benchmarking | None found (weak evidence) | Thermal TO papers typically compare to uniform/baseline layouts; we saw no random-island nulls. |

## 3. Gap (safest claim)
We could not find work that benchmarks eigenvalue-surrogate thermal designs against equal-volume random and direct-search nulls, or that targets a multi-eigenvalue relaxation spectrum with a mode-localisation objective. It matters little: the first is a method-comparison note, the second has no identified user need.

## 4. Prototype modifications (days)
Add capacity field C(x,y) (generalised eigenproblem); Neumann/Robin BCs; compare eigenvalue-surrogate designs vs direct transient-metric adjoint (time-to-threshold) vs random islands at equal volume. 3-5 days.

## 5. Validation route
Laser-flash/IR transient on printed two-material plates; thermal-management groups (electronics, battery) hold the rigs. Unnamed; no contact claimed.

## 6. Kill test (1-2 days)
1D/2D plate with two materials at fixed volume fraction: compare time-to-threshold of (a) lambda_1-optimised, (b) direct-metric optimised, (c) 1000 random layouts. If (c)'s best or (b) matches (a) within ~5%, the spectral claim is dead. Prior from the acoustic prototype: likely to happen.

## 7. Scores (1-5)
Novelty 1; Gate-fit 3; Verifiability 4; Validation-ease 4; Impact 2; Time-to-first-result 4.

## 8. Recommendation
DROP as an application area (confidence about 75%). Eigenvalue-based transient thermal TO already exists, and the extra toolkit features (localisation, multi-eigenvalue) lack a thermal use case. Only salvage: a fair-null benchmarking note (low impact), run as the kill test.
