# Q-FARM cross-seminar sandbox

```bash
pip install -r requirements.txt
streamlit run app.py
pytest tests
```

* `physics.py` – analytic Gaussian model + Monte-Carlo with common random numbers (no UI/QuTiP dependency).
* `knowledge_graph.py` – seminar nodes with evidence fields and explicit, attributed links.
* `app.py` – Streamlit UI only.
* `tests/` – physics invariants, QuTiP cross-check (skipped without qutip), schema checks.

Known limits: single-mode displacement sensing, so no sample-complexity separation is possible; the bridge is an
assumed pilot-tone lock, not Kollár's published protocol; node contents are unverified until `evidence` is filled in.
