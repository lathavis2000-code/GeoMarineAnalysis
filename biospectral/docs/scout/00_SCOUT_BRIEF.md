# Scout brief: unexplored application areas for the Laplacian inverse-design toolkit

Read first: biospectral/README.md, docs/08_NOVELTY.md, docs/options/OPT_1_acoustic.md, OPT_3_KILLCHECK.md, OPT_7_squeeze_sorting.md, docs/10_ACOUSTIC_TEST_REPORT.md.

Toolkit: 2D finite-volume solver for -div(c(x,y) grad u) = lambda u and diffusion/Helmholtz/forced-response variants; inverse design of the coefficient field c(x,y) (and domain geometry) to hit eigenvalue targets, localise modes (inverse participation ratio), or set diffusion reach under a hard cap; trade-off feasibility maps; fair-null benchmarking (random designs, equal-volume random islands, direct search).

Lessons that MUST drive the evaluation (earlier ideas died on these):
- Overdamping and timescale mismatch (gel/cell ideas).
- The designed result was matched or beaten by a fair random null or by optimiser-free direct search (acoustic prototype), so a method claim needs a fair null.
- Many parameters were unverifiable.

PHYSICS-FIT GATE (evaluate FIRST; if any gate fails clearly, stop and write a short 'dropped at gate' file):
 G1 Modes meaningful: linear regime, low enough damping that eigenmodes/relaxation times are physically observable and timescales match the application; give an order-of-magnitude check with numbers and sources.
 G2 Eigen/spectral targeting could plausibly add value over simple direct optimisation of the end metric (explain why, or say it cannot).
 G3 Inputs measurable/sourceable and a cheap validation or benchmark dataset exists.

If it passes the gate, then:
1. Field snapshot (5-8 lines, key papers with URLs).
2. Prior art per capability: eigenvalue-targeted design, mode localisation, diffusion-reach/barrier design, feasibility map, fair-null benchmarking. Verdict known / partial / none found.
3. The specific gap, one precise sentence that a note or paper could safely claim, and why it matters.
4. Prototype modifications needed (concrete, days).
5. Validation route (dataset or experiment; who).
6. Kill test (a quick calculation or check, 1-2 days, that would end it).
7. Scores 1-5: Novelty, Gate-fit, Verifiability, Validation-ease, Impact, Time-to-first-result.
8. Recommendation: pursue / pursue-with-changes / drop, with confidence.

Rules: skeptical domain expert. Use WebSearch (load via ToolSearch query "select:WebSearch"; extended mode for hard searches; no personal details in queries). Never invent citations or URLs; mark snippet-only items; never say novel/first/proven as fact, say "we could not find prior work". You may run small Python estimates in the scratchpad (numpy only). Do not modify any existing file outside docs/scout/. Do not commit or push. Write your file to docs/scout/SCOUT_<n>_<name>.md (~100 lines). Final chat report: 6 lines incl. gate result, score vector and recommendation.
