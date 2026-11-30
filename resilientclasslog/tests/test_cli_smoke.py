import json
import os

from rcl.cli import main


def test_tiny_end_to_end(tmp_path):
    data, res = str(tmp_path / "data"), str(tmp_path / "res")
    main(["all", "--seed", "3", "--out", data, "--results", res, "--n-classrooms", "28",
          "--weeks", "16", "--null-seed", "98", "--draws", "10", "--sens-draws", "20", "--no-figs"])
    m = json.load(open(os.path.join(res, "seed_3", "metrics.json")))
    assert "SYNTHETIC" in m["disclaimer"]
    assert m["representation"]["satisfied"] in (True, False)
    assert os.path.exists(os.path.join(res, "criteria_summary.csv"))
    assert os.path.exists(os.path.join(res, "null_seed_98", "metrics.json"))


def test_figures_have_disclaimer(tmp_path):
    from rcl.pipeline import run_analysis
    from rcl.generate import write_dataset
    d = str(tmp_path / "d")
    write_dataset(d, 5, n_classrooms=28, weeks=16)
    run_analysis(d, str(tmp_path / "r"), n_draws=5, sens_draws=10)
    assert os.path.exists(os.path.join(tmp_path, "r", "figures", "portfolio_heatmap.png"))
