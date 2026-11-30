import hashlib
import json
import os

import numpy as np
import pytest

from bsp import cli, spectral, fv, stage2, tradeoff
from bsp.grid import Grid


def h(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def test_stage2_same_seed_same_array():
    b = stage2.default_bounds(10.0)
    r = []
    for _ in range(2):
        prob = stage2.Stage2Problem(20, b, stage2.uniform_targets(20, b), 0, 1e-2)
        out = stage2.optimise(prob, 7, maxiter=8, betas=(4.0,))
        r.append(h(out["c"]))
    assert r[0] == r[1]


def test_sweep_same_seed_same_hash():
    a = tradeoff.to_csv_text(tradeoff.run_sweep(n_samples=30, n_explore=5, seed=11))
    b = tradeoff.to_csv_text(tradeoff.run_sweep(n_samples=30, n_explore=5, seed=11))
    assert hashlib.sha256(a.encode()).hexdigest() == hashlib.sha256(b.encode()).hexdigest()


@pytest.mark.parametrize("cmd", ["scale", "stage1b", "stage1", "stage2", "stage3"])
def test_cli_smoke_tiny(cmd, tmp_path):
    out = str(tmp_path / "res")
    cli.main([cmd, "--quick", "--out", out])
    sub = {"scale": "scale_check"}.get(cmd, cmd)
    d = os.path.join(out, sub)
    assert os.path.exists(os.path.join(d, "run_meta.json"))
    meta = json.load(open(os.path.join(d, "run_meta.json")))
    assert "parameters unverified" in meta["label"]
    pngs = [f for f in os.listdir(d) if f.endswith(".png")]
    assert pngs
