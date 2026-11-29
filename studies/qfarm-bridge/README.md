# Q-FARM cross-seminar sandbox

```bash
pip install -r requirements.txt
streamlit run app.py
pytest tests
```

* `physics.py` – squeezed-probe displacement sensing under LO phase drift (analytic + Monte-Carlo with common
  random numbers), with a generic pilot-tone lock as the "bridge".
* `pdh.py` – three-tone Pound-Drever-Hall readout after Adisa, Lee, Cox & Kollár,
  [arXiv:2512.03138](https://arxiv.org/abs/2512.03138): error signal, common/differential-mode phase errors, scissors
  phase, single-shot readout under phase errors, synthetic-PDH SNR. Equation numbers are cited in comments.
  The last section is an **extension that is not in the paper** (squeezed tones under heterodyne vs homodyne).
* `knowledge_graph.py` – seminar/paper nodes with verbatim evidence quotes and explicit, attributed links.
* `app.py` – Streamlit UI only.
* `tests/` – physics invariants, paper-claim checks, QuTiP cross-check (skipped without qutip), schema checks.

## What the paper does and does not say
* It uses **three** tones (carrier + two sidebands), read by simultaneous heterodyne detection.
* PDH is immune to common-mode phase error and sensitive to differential-mode error (suppressed by f_m/f_0);
  the scissors phase is immune to both.
* The synthetic implementation shows **no SNR gain** (noise enters before the beat is formed); a gain needs a
  cryogenic square-law detector.
* It never mentions squeezing, entanglement or learning. Any link to Liang Jiang's work is this project's
  inference. Derived here: heterodyne squeezing gain is capped at 3 dB (`pdh.squeezing_gain`).

## Known limits
* Reflection coefficient (`coupling = 1`, all-pass) and noise level are assumptions; the paper does not fix them.
* With `2χ = κ` and an all-pass reflection the scissors phase wraps to zero state separation (2 × π ≡ 0), so the
  defaults use χ = κ/4.
* The paper's arithmetic: 400° in 2 h gives 154 µHz with 7200 s; the printed denominator "7600" would give 146 µHz.
* Single-mode displacement sensing cannot show Jiang's sample-complexity separation.
* The "Kollár talk" node is unverified; the paper does not mention Floquet modulation or topological pumping.
