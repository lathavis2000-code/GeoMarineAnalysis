"""Golden JSON for the JS port regenerates bit-for-bit and has the expected content (SYNTHETIC)."""
import json
import os
import subprocess
import sys

import numpy as np
import pytest

from rcl import forecast_v6 as F

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
GOLD = os.path.join(ROOT, "tests", "golden_v6", "golden_v6.json")


@pytest.fixture(scope="module")
def gold():
    return json.load(open(GOLD))


def test_golden_content(gold):
    assert "SYNTHETIC" in gold["disclaimer"]
    assert gold["FC6"]["CLAIM"]["perms"] == 4999 and gold["frozen"]["rule"]["F_weeks"] == 2
    assert len(gold["cases"]) >= 6 and any("m3" in c for c in gold["cases"])
    for c in gold["cases"]:
        A = np.array(c["A"], float)
        for tg, t in c["targets"].items():
            for k, e in t["models"].items():
                assert abs(e["pmf_event_n_exp_sum"] - 1) < 1e-9
                m, h, phi = k.split("|")
                if phi != "inf":
                    assert sum(e["capped"]) <= float(phi) + 1e-9
            # the closed forms re-derived from the stored inputs
            cnt = F.target_counts(F.pooled(A), tg)
            o = c["o"]
            a = F.m1_alpha(cnt, o - 1, 6.0, 6.0)
            assert np.allclose(a, t["models"]["M1|4|inf"]["alpha"])
            for h in ("4", "8"):
                u = t["unlocked"][h]
                ok, _ = F.unlocked(A, o, tg, int(h), gold["frozen"]["rule"]["rule"])
                assert ok == u["ok"]
                if not u["ok"]:
                    for v in ("ADOPT", "KEEP-EXPERIMENTAL", "DROP-FORECAST"):
                        assert t["display"][f"{v}|{h}"] is None                    # closed gate never shows a forecast
                assert t["display"][f"DROP-FORECAST|{h}"] is None
                assert t["display"][f"DROP-FORECAST|{h}|synthetic"]["tag"] == "illustration, model not validated"
    r = gold["rng"]["mulberry32"]["12345"]
    g = F.Mulberry32(12345)
    assert r == [g.random() for _ in r]
    assert gold["rng"]["stream"]["7"] == F.mulberry_stream(7, 25).tolist()


def test_golden_regenerates_bit_for_bit(tmp_path):
    env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"))
    keep = open(GOLD, "rb").read()
    try:
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "v6_golden.py")], check=True, env=env, capture_output=True,
                       timeout=900)
        assert open(GOLD, "rb").read() == keep
    finally:
        open(GOLD, "wb").write(keep)
