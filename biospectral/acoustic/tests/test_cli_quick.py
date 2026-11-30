import json
import os

from acoustic import cli


def test_cli_quick_end_to_end(tmp_path):
    s = cli.main(["run", "--quick", "--out", str(tmp_path), "--jobs", "2"])
    out = tmp_path / "quick"
    for f in ("summary.json", "band_metrics.csv", "spectra.npz", "verification.json", "fig_tl_curves_kappa10.png",
              "fig_distributions_kappa3.png", "fig_ipr_vs_tl.png", "fig_verification.png"):
        assert os.path.exists(out / f), f
    d = json.load(open(out / "summary.json"))
    assert d["kappas_run"] == [3.0, 10.0] and "not validated against experiment" in d["label"]
    assert s["runtime_s"] < 180        # quick mode budget: 3 minutes
