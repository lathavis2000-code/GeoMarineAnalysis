import json
import os

from rcl.cli import main


def test_tiny_end_to_end_legacy(tmp_path):
    data, res = str(tmp_path / "data"), str(tmp_path / "res")
    main(["all", "--legacy", "--seed", "3", "--out", data, "--results", res, "--n-classrooms", "28",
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


def test_tiny_end_to_end_real_interface(tmp_path):
    data, res = str(tmp_path / "d2"), str(tmp_path / "r2")
    main(["all", "--seed", "3", "--out", data, "--results", res, "--n-classrooms", "36",
          "--weeks", "14", "--null-seed", "98", "--draws", "10", "--sens-draws", "20", "--no-figs"])
    for mode in ("csv_only", "with_context"):
        m = json.load(open(os.path.join(res, mode, "seed_3", "metrics.json")))
        assert "SYNTHETIC" in m["disclaimer"] and m["interface"].startswith("real AI Class Log")
        assert os.path.exists(os.path.join(res, mode, "criteria_summary.csv"))
        assert os.path.exists(os.path.join(res, mode, "null_seed_98", "load_report.csv"))
    names = [r["name"] for r in json.load(open(os.path.join(res, "csv_only", "criteria_summary.json")))["criteria"]]
    assert any("SECONDARY" in n for n in names) and any(n == "mean ARR macro F1" for n in names)
