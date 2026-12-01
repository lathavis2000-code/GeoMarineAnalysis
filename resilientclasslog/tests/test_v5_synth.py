"""v5 generator: determinism, truth files, null world, loader round trip, registered-seed refusal (SYNTHETIC)."""
import hashlib
import os

import numpy as np
import pandas as pd
import pytest

from rcl import synth_v5 as S
from rcl.cli import main
from rcl.ingest import FULL_COLUMNS_V5, read_ai_class_log, weekly_table


def _digest(root):
    h = hashlib.sha256()
    for d, _, fs in sorted(os.walk(root)):
        for f in sorted(fs):
            h.update(f.encode()); h.update(open(os.path.join(d, f), "rb").read())
    return h.hexdigest()


def test_determinism_byte_identity_and_seed_sensitivity(tmp_path):
    S.write_world(str(tmp_path / "a"), S.generate_world(6001, n_teachers=4))
    S.write_world(str(tmp_path / "b"), S.generate_world(6001, n_teachers=4))
    S.write_world(str(tmp_path / "c"), S.generate_world(6002, n_teachers=4))
    assert _digest(tmp_path / "a") == _digest(tmp_path / "b") != _digest(tmp_path / "c")
    # a teacher does not depend on how many teachers are generated
    w4, w6 = S.generate_world(6001, n_teachers=4), S.generate_world(6001, n_teachers=6)
    assert w4["sessions"][2].equals(w6["sessions"][2])


def test_files_columns_and_loader_roundtrip(tmp_path):
    w = S.generate_world(6001, n_teachers=5)
    d = S.write_world(str(tmp_path), w)
    assert sorted(os.listdir(d)) == ["meta.json", "teachers", "truth_classes.csv", "truth_classweeks.csv", "truth_teachers.csv"]
    cw = pd.read_csv(os.path.join(d, "truth_classweeks.csv"))
    for c in ("p_ai", "pi_little", "pi_half", "pi_most", "imp_help", "imp_same", "imp_hind", "lat_help", "res_better", "res_worse"):
        assert c in cw.columns
    assert np.allclose(cw[["imp_hind", "imp_same", "imp_help"]].sum(axis=1), 1) and np.allclose(cw[["pi_little", "pi_half", "pi_most"]].sum(axis=1), 1)
    assert len(cw) == 5 * 3 * 40
    cl = pd.read_csv(os.path.join(d, "truth_classes.csv"))
    assert set(cl.usage_family) <= set(S.USAGE_FAMILIES) and set(cl.dose_family) <= set(S.DOSE_FAMILIES)
    for tid in range(5):
        p = os.path.join(d, "teachers", f"T{tid:03d}.csv")
        assert open(p).readline().strip().split(",") == FULL_COLUMNS_V5
        df, rep = read_ai_class_log(p)
        assert len(rep.issues) == 0 and len(df) == len(w["sessions"][tid])
        t = weekly_table(df)
        assert t.n.sum() == len(df)
        wk = set(df.week_index + 1)                      # first log in school week 1 for every teacher in practice
        assert 18 not in wk and 19 not in wk             # break weeks


def test_policy_recording_matches_truth():
    w = S.generate_world(6003, n_teachers=30)
    th = w["teachers"].set_index("teacher")
    for tid, df in w["sessions"].items():
        n = int((df.policy_change != "").sum())
        rec = bool(th.at[tid, "event_recorded"])
        assert n <= 1 and n <= int(rec)
        if rec and n == 0:                                   # recorded events are lost only if the teacher had stopped
            assert th.at[tid, "drop_week"] <= th.at[tid, "event_week"]
        if n:
            assert df[df.policy_change != ""].policy_change.iloc[0] == th.at[tid, "event_rule"]


def test_null_world_is_flat_and_effect_free():
    w = S.generate_world(6099, null=True, n_teachers=6)
    cw, cl = w["classweeks"], w["classes"]
    assert (cl.usage_family == "flat").all() and (cl.dose_family == "flat").all() and (cl.shock_applied == False).all()  # noqa: E712
    g = cw.groupby("class")
    assert (g.p_ai.std() < 1e-12).all()
    assert (g.lat_help.std() < 1e-12).all() and np.allclose(cl[["f_little", "f_half", "f_most"]].to_numpy(), 0)
    assert w["teachers"].event.sum() == 0
    # teacher bias is small in the null world (sd 0.15)
    assert w["teachers"].bias.abs().max() < 0.6


def test_structured_world_has_nonlinear_truth_families():
    w = S.generate_world(6001, n_teachers=60)
    cl = w["classes"]
    assert {"double_bump", "cliff"} <= set(cl.usage_family) | set(cl.dose_family)
    assert set(cl.usage_family) == set(S.USAGE_FAMILIES) and set(cl.dose_family) == set(S.DOSE_FAMILIES)
    fr = cl.usage_family.value_counts(normalize=True)
    assert 0.4 < fr["scurve"] < 0.6
    # known dose-response numbers
    assert S.dose_response("hill", np.array([0.0, 0.85])).round(3).tolist() == [0.0, 1.067]
    assert S.dose_response("cliff", np.array([0.15, 0.5, 0.85])).tolist() == [0.0, 0.8, 0.8]
    # truth P(helped) really depends on the dose family in structured worlds
    assert cl[cl.dose_family == "flat"][["f_little", "f_half", "f_most"]].abs().to_numpy().max() == 0


def test_cli_refuses_registered_seeds_without_final(tmp_path):
    for seed in (6101, 6105, 6199):
        with pytest.raises(SystemExit):
            main(["generate", "--v5", "--seed", str(seed), "--out", str(tmp_path / "x")])
    with pytest.raises(SystemExit):
        main(["generate", "--v5", "--seed", "6001", "--null-seed", "6199", "--out", str(tmp_path / "x")])
    with pytest.raises(SystemExit):
        main(["analyze", "--v5", "--seed", "6102", "--out", str(tmp_path / "x")])
    assert not os.path.exists(tmp_path / "x")
    main(["generate", "--v5", "--seed", "6001", "--null-seed", "6099", "--n-teachers", "3", "--out", str(tmp_path / "ok")])
    assert os.path.exists(tmp_path / "ok" / "seed_6001" / "teachers" / "T002.csv")
    assert "SYNTHETIC" in open(tmp_path / "ok" / "DISCLAIMER.txt").read()
