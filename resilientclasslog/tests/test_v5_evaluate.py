"""v5 evaluation machinery on tiny dev data: scoring, metrics, selection, verdict plumbing, CLI smoke (SYNTHETIC).
No registered seed is ever run here."""
import json
import os

import numpy as np
import pandas as pd
import pytest

from rcl import evaluate_v5 as E
from rcl import forecast_v5 as F
from rcl import synth_v5 as S
from rcl.cli import main


@pytest.fixture(scope="module")
def world():
    return E.world_from_generated(S.generate_world(6001, n_teachers=2))


@pytest.fixture(scope="module")
def stage(world):
    return E.run_stage([world], {20: (4, 8)}, B=8, c_list=(1.0, 1.5), do_g2=False, workers=1)


def test_loader_roundtrip_had_no_issues(world):
    assert world["n_issues"] == 0 and sorted(world["tables"]) == [0, 1]


def test_rows_have_all_models_and_sane_scores(stage):
    r = stage["rows"]
    assert set(r.model) == {"HLC", "RW2", "HOD", "FRD", "LIN-D", "Persist", "Trail", "LinTrend"}
    assert set(r.target) == {"U-A", "U-B", "E-IMP", "E-RES"} and set(r.h) == {4, 8}
    assert np.isfinite(r.ls).all() and (r.ls <= 1e-9).all()                 # log probabilities
    cand = r[r.c.notna()]
    assert set(cand.c) == {1.0, 1.5}
    assert (cand.lo95 <= cand.lo80 + 1e-12).all() and (cand.hi80 <= cand.hi95 + 1e-12).all()
    # inflation widens the interval
    a = cand[(cand.c == 1.0)].set_index(["teacher", "cell", "target", "h", "model"]).width80
    b = cand[(cand.c == 1.5)].set_index(["teacher", "cell", "target", "h", "model"]).width80
    assert (b >= a - 1e-9).all()
    # units need >= 8 logged weeks; dropout/empty blocks are reported, not silently dropped
    assert set(stage["lost"].reason) <= {"lt8weeks", "empty_block"}
    assert len(stage["doses"]) and set(stage["doses"].model) == {"HOD", "FRD", "LIN-D"}


def test_only_data_up_to_the_origin_is_used(world):
    # a forecast at origin o must not change when later weeks are altered
    tab = world["tables"][0]
    a = F.fit_usage(tab[tab.week <= 19], "HLC", "U-A", 19)
    tab2 = tab.copy()
    tab2.loc[tab2.week > 19, ["n", "y"]] = 7
    b = F.fit_usage(tab2[tab2.week <= 19], "HLC", "U-A", 19)
    assert np.array_equal(a.x, b.x)
    c = F.fit_usage(tab2, "HLC", "U-A", 19)                              # even when the later rows are present
    assert np.array_equal(a.x, c.x)


def test_cluster_bootstrap_and_registered_refusal():
    rng = np.random.default_rng(0)
    d = rng.normal(0.05, 0.3, 400)
    g = np.repeat(np.arange(40), 10)
    m, lo, hi = E.cluster_boot(d, g, n=500)
    assert lo < m < hi and abs(m - d.mean()) < 1e-12
    m2 = E.cluster_boot(d, g, n=500)
    assert m2 == (m, lo, hi)                                              # seed 6200 fixed
    assert E.check_registered([6001, 6099], False) == []
    for s in (6101, 6102, 6103, 6104, 6105, 6199):
        with pytest.raises(SystemExit):
            E.check_registered([s], False)
    assert E.check_registered([6101], True) == [6101]
    assert E.BOOT_SEED == 6200 and E.BOOT_N == 2000


def test_reliability_and_calibration_slope():
    n = 4000
    rng = np.random.default_rng(1)
    p = rng.uniform(0.05, 0.95, n)
    ev = rng.binomial(1, p)
    rows = pd.DataFrame(dict(target="U-A", model="HLC", h=4, c=1.0, pred_mean=p, y_evt=ev.astype(float), n_obs=1.0))
    r = E.reliability(rows, "U-A", "HLC", 4, 1.0)
    assert r["ece"] < 0.04 and 0.8 < r["slope"] < 1.2 and r["n"] == n and len(r["bins"]) == 5
    over = rows.assign(pred_mean=np.clip(0.5 + 2.0 * (p - 0.5), 0.01, 0.99))        # over-confident forecasts
    assert E.reliability(over, "U-A", "HLC", 4, 1.0)["slope"] < 0.7


def test_select_rule_prefers_primary_within_margin_and_smallest_c():
    def mk(c, cov, scores):
        return [dict(target=t, model=m, c=c, cov80=bool(i < cov * 100), ls=s) for t, d in scores.items()
                for m, s in d.items() for i in range(100)] if False else None
    rows = []
    for c, cov in ((1.0, 0.5), (1.25, 0.8), (1.5, 0.9), (2.0, 0.95)):
        for t, ms in E.TARGET_MODELS.items():
            for m in ms:
                ls = {"HLC": -1.0, "RW2": -0.997, "HOD": -1.0, "FRD": -0.9, "LIN-D": -0.996}[m]
                for i in range(100):
                    rows.append(dict(target=t, model=m, c=c, cov80=bool(i < cov * 100), ls=ls))
    sel = E.select(pd.DataFrame(rows))
    assert sel["c"] == 1.25                                               # smallest c with coverage >= 0.78
    assert sel["models"]["U-A"] == "HLC"                                  # RW2 only 0.003 better: keep the primary
    assert sel["models"]["E-IMP"] == "FRD"                                # FRD 0.1 better than HOD: switch


def test_confirm_plumbing_with_fake_rows():
    rng = np.random.default_rng(2)
    rows = []
    for w in range(5):
        for tid in range(8):
            for h in (4, 8):
                for tgt, cand in (("U-A", "HLC"), ("U-B", "HLC"), ("E-IMP", "HOD"), ("E-RES", "HOD")):
                    for cell in ("a", "b"):
                        base = dict(world=f"seed_{w}", teacher=tid, origin=28, cell=cell, target=tgt, h=h, n_obs=5.0, y_evt=2.0,
                                    p_true=0.4, net_true=0.0, g1=True, h_ok=True, g4=True, g2gain=0.05, g2n=3)
                        z = rng.normal(0, 0.3)
                        for m, mu in ((cand, -1.0), ("Persist", -1.2), ("Trail", -1.15), ("LinTrend", -1.3)):
                            r = dict(base, model=m, c=1.0 if m == cand else np.nan, ls=mu + z + rng.normal(0, 0.05), pred_mean=0.4,
                                     claim="steady", label="unclear")
                            if m == cand:
                                r.update(cov80=bool(rng.random() < 0.8), cov95=bool(rng.random() < 0.95), width80=0.2)
                            rows.append(r)
    rows = pd.DataFrame(rows)
    sel = dict(c=1.0, models={"U-A": "HLC", "U-B": "HLC", "E-IMP": "HOD", "E-RES": "HOD"})
    out = E.confirm(rows, pd.DataFrame(), pd.DataFrame(), sel, rows.assign(world="null"), pd.DataFrame())
    ua = out["U-A"]
    assert ua["skill_h4"]["best"] == "Trail" and abs(ua["skill_h4"]["d"] - 0.15) < 0.05 and ua["skill_h4"]["lo"] > 0
    assert ua["P1"] and ua["P2"] and ua["P3"] is True and ua["wins_h4"] == 5
    assert out["verdict"]["U-A"] in ("ADOPT", "KEEP-EXPERIMENTAL")
    assert out["null"]["U-A"]["N1"] and out["null"]["U-A"]["N4"]


def test_cli_smoke_select_only(tmp_path):
    data, res = str(tmp_path / "d"), str(tmp_path / "r")
    main(["generate", "--v5", "--seed", "6001", "--null-seed", "-1", "--n-teachers", "2", "--out", data])
    main(["analyze", "--v5", "--seed", "6001", "--null-seed", "-1", "--select", "--max-teachers", "1", "--boot-draws", "6",
          "--out", data, "--results", res])
    s = json.load(open(os.path.join(res, "summary.json")))
    assert "SYNTHETIC" in s["disclaimer"] and s["selection"]["c"] in (1.0, 1.25, 1.5, 2.0)
    assert s["n_loader_issues"] == 0 and os.path.exists(os.path.join(res, "selection_rows.csv.gz"))
    with pytest.raises(SystemExit):
        main(["analyze", "--v5", "--seed", "6101", "--select", "--out", data, "--results", res])
