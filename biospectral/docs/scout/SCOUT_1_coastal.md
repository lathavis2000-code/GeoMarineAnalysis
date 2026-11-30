# SCOUT 1: harbour, bay and coastal-basin resonance

Status: web-search based (snippet-level; no full texts read). Items marked [snippet] were not opened. Nothing here is verified against primary full text.

## Gate

- G1 (modes meaningful): PASS. Linear long-wave regime (tsunami/meteotsunami/infragravity, amplitudes << depth in the basin). Long-wave equation for surface elevation is -div(h grad eta) = (omega^2/g) eta, which is exactly the toolkit's operator with c(x,y) = depth h(x,y) and lambda = omega^2/g. Damping is moderate, not overdamped: my own order-of-magnitude (Helmholtz mode, A = 1 km^2, entrance b = 100 m, effective neck length 200 m, h = 10 m): omega^2 = g b h/(A l) = 4.9e-5 s^-2, T about 15 min; ka = omega b / sqrt(gh) about 0.07, radiation Q about 1/(ka)-scale, i.e. order 10 (my estimate, not sourced). Literature: Q is set by radiation for wide entrances and by friction for narrow ones (Miles and Munk 1961 single-mode model, as summarised in a DFO Canada report, https://publications.gc.ca/collections/collection_2025/mpo-dfo/Fs97-18-391-eng.pdf [snippet]). Timescales match tsunami/meteotsunami periods (minutes to about an hour). Caveat: the physical operator needs an open-boundary radiation condition, so true modes are complex (leaky); the self-adjoint real-lambda solver is only valid for closed or approximate (Robin/sponge) variants. This is a required prototype change, not a gate failure.
- G2 (eigen targeting adds value over direct optimisation): PARTIAL. The end metric (peak or average in-harbour amplitude under a forcing spectrum) can be optimised directly with a frequency-domain Helmholtz solve and adjoint, and has been (see prior art). Eigen targeting is only a cheap proxy. Evidence it is an unreliable proxy: Vela Luka dredging to 5 m raised maximum elevation (reported 20-30 percent, Reviews of Geophysics 2025 [snippet]) although the computed Q fell (Denamiel, Sepic, Vilibic, Pure Appl. Geophys. 2018, https://link.springer.com/article/10.1007/s00024-018-1862-5). So eigenvalue shift alone is not enough; forcing spectrum and Q both matter. Where it could add value: mode localisation (steering a mode's energy away from moorings/berths) and detuning from a known dominant period, which the amplitude objective hides.
- G3 (inputs/validation): PASS. Bathymetry (GEBCO, national charts), tide-gauge spectra for well-studied sites (Ciutadella, Vela Luka, Nagasaki Bay, Pohang, Crescent City), existing eigenmode-vs-gauge validations (e.g. Belibassakis, Oceanologia 66(4) 2024, https://oceanologia.eu/library/66_4/PDF/Belibassakis.pdf [snippet]). Physical-scale wave-tank tests also exist.

Gate result: pass with two conditions (radiation BC; amplitude objective must be the final metric).

## 1. Field snapshot

- Harbour resonance is a mature field: modal analysis with (modified) mild-slope or shallow-water FE/BEM models, validated against tide-gauge spectra (Rabinovich reviews; Coastal Wiki, https://www.coastalwiki.org/wiki/Harbor_resonance).
- Meteotsunami hot-spots (Ciutadella, Vela Luka, Nagasaki) are explained by external-forcing/inner-basin resonance; Q and amplification factor are standard descriptors (Reviews of Geophysics 2025, https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2024RG000867 [snippet]).
- Mitigation literature: porous breakwaters (https://www.sciencedirect.com/science/article/pii/S2666818126000240 [snippet]), trapezoidal breakwater (https://jksus.org/trapezoidal-breakwater-on-reducing-resonant-wave-amplitude-on-a-rectangular-basin/ [snippet]), Bragg periodic bed undulations (https://www.sciencedirect.com/science/article/abs/pii/S0029801823013070 [snippet]), layout changes (Pohang, small-craft harbours; ICCE paper https://icce-ojs-tamu.tdl.org/icce/article/download/8452/7259/33151 [snippet]).
- Optimisation papers exist: level-set shape optimisation of a breakwater to minimise basin-average wave height via Helmholtz (https://www.tandfonline.com/doi/full/10.1080/17415977.2015.1077522); adjoint shape derivative of Helmholtz for coastal protection (https://arxiv.org/pdf/2107.10038); 2026 solver-in-the-loop differentiable framework with SIMP-style breakwater density design (https://arxiv.org/pdf/2604.07129 [snippet]).

## 2. Prior art per capability

| Capability | Verdict | Note |
|---|---|---|
| Eigenvalue-targeted design of basin | partial | Breakwater shape optimisation targets amplitude at given forcing frequency, not eigenvalue placement. We could not find a harbour/bay paper with an explicit eigenvalue-shift objective; period shifting by length/dredging is described only as engineering heuristic (non-peer-reviewed calculator pages). Weak search evidence, 4-5 queries. |
| Mode localisation (IPR) | none found | No harbour paper found using IPR or localisation objectives. Bragg undulations are the nearest (wave-blocking, not mode design). |
| Diffusion-reach/barrier design | not applicable | Mapping is to energy barrier; Bragg/porous breakwater papers cover it. |
| Feasibility map (shift vs cost vs Q) | none found | Trade-off maps of period shift vs dredge volume not found. |
| Fair-null benchmarking | none found | The optimisation papers compare to baseline layouts; we saw no random-design or direct-search null (snippets only). |

## 3. The gap (claimable wording)

"We could not find prior work that targets harbour/basin eigenfrequencies or eigenmode localisation as an explicit design objective for bathymetry or breakwater layout, with trade-off maps against dredging volume and with fair random/direct-search nulls." Matters because period detuning is the stated engineering rationale for modifications, yet the Vela Luka result shows blind eigen/Q reasoning can increase amplitude, so a quantified method is useful.

Skeptic view: a domain reviewer will say the gap is thin. Amplitude-minimising shape optimisation already exists and is the right end metric; eigen targeting is a proxy, and the proxy demonstrably fails (Vela Luka). The contribution would be a diagnostic/feasibility tool, not a better optimiser. The acoustic-prototype lesson (direct search or random nulls matching designs) likely recurs.

## 4. Prototype modifications (days)

1. Map c = h(x,y), add Robin/Sommerfeld or sponge open boundary; complex eigenvalues via shift-invert or frequency sweep (2-3 d).
2. Forced response objective with a forcing spectrum plus Q (from complex eigenvalue) as co-objective (1-2 d).
3. Hard constraints: max dredge depth, fixed breakwater footprint, navigation channel mask (1 d).
4. Nulls: random bathymetry perturbations of equal volume, and direct search over breakwater length/gap (1 d).
5. Idealised test cases: rectangular basin with entrance (analytic Helmholtz/Miles-Munk), then a Vela Luka-like case.

## 5. Validation route

Reproduce published eigenperiods for rectangular/parabolic basins (analytic), then Vela Luka and Ciutadella with public bathymetry and published observed periods; reproduce the dredging-increases-amplitude result as a sanity check. Contacts: meteotsunami groups (Split/Zagreb, IMEDEA Mallorca), harbour hydrodynamics groups. Unverified: I did not obtain numeric periods or Q from the papers.

## 6. Kill test (1-2 days)

On the idealised basin, compute the true complex-mode amplitude response (frequency sweep with radiation BC). (a) If, for a realistic forcing band and Q about 5-15, eigenvalue-targeted designs do not beat equal-volume random bathymetry perturbations or direct amplitude minimisation, drop. (b) If Q is below about 3 (broad resonance, entrance radiation dominant), a 10 percent mode shift changes response by less than the forcing-band uncertainty; drop. (c) Check that the real-eigenvalue self-adjoint solver approximates the radiation-damped mode frequency within a few percent.

## 7. Scores (1-5)

Novelty 3, Gate-fit 4, Verifiability 4, Validation-ease 4, Impact 3, Time-to-first-result 4.

## 8. Recommendation

Pursue-with-changes, confidence low-moderate (about 40 percent). Frame as a design-diagnostic and feasibility-map tool with amplitude as the final metric, not as "eigen design beats optimisation". Note: repo name GeoMarineAnalysis (README: Google Earth Engine marine analysis scripts) is context only; this idea is unrelated to the GEE code beyond sharing bathymetry data sources.
