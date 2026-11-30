# Application-option evaluation: shared brief

Prototype (read biospectral/README.md, docs/07_RELEASE.md, docs/08_NOVELTY.md first): classical PDE + eigenvalue inverse-design toolkit. Capabilities: (S1) diffusion/binding/decay design of a spatial coefficient field c(x,y) hitting a target reach with a hard pore-size cap; (S1b) trade-off map (blocking vs transport/viability) swept over parameter ranges, sensitivity analysis; (S2) eigenvalue-targeted design of -div(c grad u)=lambda u with mode localization (IPR) vs random-disorder baselines; scale check mapping eigenvalues to Hz; (S3) degradation-driven erosion. Known honest findings: localization optimisation helps only at moderate contrast (kappa=10 yes; 3 no; 100 beaten by random disorder); pore size did not affect transport when gel mesh dominated; all bio parameters unverified.

Options: 1 acoustic/vibration barriers; 2 size-selective filters/membranes; 3 antibacterial barriers (wound dressings, implant coatings); 4 controlled drug release; 5 tissue-regeneration scaffolds; 6 original cancer-cell migration barrier.

Rules for every option agent: be a skeptical domain expert. Use WebSearch (load via ToolSearch query "select:WebSearch"; extended mode for hard searches; no personal details in queries). Never invent citations/URLs; mark snippet-only items. Do not say novel/first/proven as fact; say "we could not find prior work". Do not commit or push. Do not modify files outside docs/options/. Write your file /home/user/GeoMarineAnalysis/biospectral/docs/options/OPT_<n>_<name>.md using exactly these sections:
1. Field snapshot (state of the art, 5-10 lines, key players/papers with URLs)
2. Prior art closest to our toolkit (per capability S1/S1b/S2/S3; verdict known/partial/none found)
3. Genuine gap: the specific novel contribution a paper/patent could safely claim (one precise sentence) and why it matters
4. Required modifications to the prototype (concrete: physics, scales, parameters, new modules; effort estimate in days)
5. Parameter verifiability (can inputs be measured/sourced reliably? list the 5 most critical and their confidence)
6. Validation route (cheapest credible experiment or benchmark/dataset; who could do it)
7. Impact & applications (who benefits; downstream uses; commercial/regulatory friction)
8. Risks (kill criteria: what finding would show it is not worth pursuing)
9. Scores 1-5 with one-line reasons: Novelty, Fit-with-prototype, Verifiability, Validation-ease, Impact, Time-to-first-result
10. Recommendation: pursue / pursue-with-changes / drop, with confidence
Keep to ~150 lines. Final chat report: 6 lines incl. the score vector.
