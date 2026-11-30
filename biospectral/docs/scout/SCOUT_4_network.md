# SCOUT 4: network spread containment / localisation via graph Laplacian. DROPPED AT GATE (G2 fails)

Search date 2026-11-30. All items below are search-snippet or summary only; no full text opened. Wording: "we could not find" describes this search only. Searches: 7 (3 extended-ish), US-only engine.

## Gate

**G1 Modes meaningful: partial pass.** Graph Laplacian/adjacency are linear operators and the algebra is exact, but the physical dynamics usually are not in the linear eigenmode regime. Epidemic spread (SIS/SIR) is nonlinear; only the threshold ~ 1/lambda_max(A) is linear-spectral (snippet: "threshold is inversely proportional to the largest eigenvalue of the adjacency matrix", arXiv 1202.4411 and 2508.06332). Synchronisation and power-grid stability are linearised around a fixed point, but Braess-type effects (adding a line destabilises the grid; Witthaut & Timme 2012, https://iopscience.iop.org/article/10.1088/1367-2630/14/8/083036) show the Laplacian-eigenvalue picture is not the whole story. Timescales are not an overdamping problem here (no gel), but "eigenmodes observable" is not the question that practitioners ask; they ask threshold, lambda_2, cascade size.

**G2 Spectral targeting adds value over direct optimisation of the end metric: FAIL, clearly.** In this field the end metric IS an eigenvalue or a direct functional of one: lambda_max(A) (immunisation), lambda_2(L) (connectivity), lambda_N/lambda_2 (synchronisability). So "eigenvalue-targeted design" is not an intermediate surrogate; it is already the direct optimisation, and it is done with greedy/submodular, SDP and multiplicative-weights methods that carry guarantees (NetShield, https://faculty.cc.gatech.edu/~badityap/papers/netshield-tkde15.pdf; GreedyWalk, https://faculty.cc.gatech.edu/~badityap/papers/greedywalk-sdm15.pdf; algebraic connectivity by edge addition, Boyd group https://www-leland.stanford.edu/~boyd/papers/pdf/growing_fast_graphs.pdf and Manghiuc, Peng, Sun ESA 2020, https://drops.dagstuhl.de/opus/volltexte/2020/12936/). Our gradient-on-continuous-c(x,y) machinery has no comparative advantage on discrete edge sets, and the "reach under hard cap" (pore-size cap) has no graph counterpart that is not just a budget/matroid constraint, which is already treated (Medya et al., arXiv 1901.02156). The acoustic-prototype lesson (fair null or direct search matched the design) is the expected outcome here, with greedy as the null.

**G3 Inputs measurable, benchmark exists: pass** (SNAP/Konect graphs, IEEE test grids), but moot given G2.

## Prior art per capability (brief, for the record)

| Capability | Verdict | Closest found |
|---|---|---|
| Eigenvalue-targeted design | known | spectral-radius and lambda_2 optimisation above; "Functional control of network dynamics using designed Laplacian spectra", https://arxiv.org/pdf/1801.01573 (designs spectra to support/block localisation) |
| Mode localisation (IPR) on networks | known | Laplacian eigenvector localisation, https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5430689/ ; PEV localisation design via wheel-graph strategy, https://arxiv.org/pdf/2003.01151 ; reverse-engineering spectra to localised networks, https://arxiv.org/pdf/1810.00243 ; localisation and fragility, https://arxiv.org/pdf/2412.00252 ; localisation in epidemic metapopulations, https://arxiv.org/html/2504.05653 |
| Diffusion-reach / barrier under hard cap | partial | budgeted edge-removal containment (arXiv 1901.02156, 1702.05854, 2202.08296); not framed as a continuous diffusion-reach cap. We could not find a Laplacian/heat-kernel reach cap in this search, but that search was thin (one query returned nothing on heat kernel). |
| Feasibility map | partial | not found as a standard in this field; budget-vs-threshold curves are the nearest analogue |
| Fair-null benchmarking | partial/known | random-edge baselines appear in the cited papers (e.g. 2202.08296 evaluates against random subgraph expectations); the field routinely compares against degree/eigenvector-centrality and random removal |

## Residual niche (not pursued)
A feasibility map of reachable (lambda_max, IPR, budget) triples with fair nulls on spatially embedded networks is conceivably unaddressed, but it is a graph-theory exercise with no connection to the 2D solver's hard pore cap, and any claim would be weak ("we could not find") against a crowded, mature literature. Spatial/porous analogues are better scouted in the continuum domains (other scouts).

## Scores (1-5)
Novelty 1; Gate-fit 1; Verifiability 4; Validation-ease 4; Impact 2; Time-to-first-result 3.

## Recommendation
**Drop**, confidence high (~85%). Crowded field, end metric already is the eigenvalue, direct/greedy optimisation with guarantees is the null and is strong. Kill test would have been: greedy lambda_max reduction vs eigen-gradient on a 1000-node graph; expected tie or greedy win, so not run.
