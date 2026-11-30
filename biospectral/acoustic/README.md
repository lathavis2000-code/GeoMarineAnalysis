# biospectral/acoustic: light acoustic prototype (research simulation, nondimensional, not validated against experiment)

2D scalar forced-Helmholtz transmission-loss test bench (PML, constant-eta loss) on top of the `bsp` stage-2 optimiser. Read `../docs/09_ACOUSTIC_NOTES.md` (section 0 = revised headline), `../docs/10_ACOUSTIC_TEST_REPORT.md` (verification) and `../docs/11_ACOUSTIC_FIX_AND_RELEASE.md` (fixes, verdict, go/no-go).

Summary of the evidence: the solver is verified. One soft island in a stiff matrix produces a roughly 20 dB stop-band peak and a band-mean TL several dB above a damped uniform slab. The eigenvalue/IPR-optimised design does not separate from equal-volume random soft islands (4/40 to 6/40 reach it at kappa = 10) or from an optimiser-free direct search on the TL (matched in 1 to 4 of 5 seeds with 60 to 300 candidates); at kappa = 3 it exceeds random islands and random search by about 1 dB but is not separable from translated copies of itself and fails the localisation criteria. Mode localisation (IPR) does not predict band TL within a design class. Nothing here supports a claim of a better barrier.

```
PYTHONPATH=src python -m acoustic.cli run --quick     # smoke test
PYTHONPATH=src python -m acoustic.cli run             # full study (about 24 min on 4 cores)
ADV_FULL=1 python -m pytest -q -rs                    # all tests including slow probes
```
