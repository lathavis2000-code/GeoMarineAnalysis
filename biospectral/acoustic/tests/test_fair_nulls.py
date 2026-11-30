"""Tests of the fair-null / direct-search additions (fixes for D1, D2, D3, D4, D8) and of the written conclusions."""
import json
import os
import re

import numpy as np
import pytest

import acoustic
from acoustic import analysis, designs, search

ROOT = os.path.abspath(os.path.join(os.path.dirname(acoustic.__file__), "..", ".."))
FULL = os.path.join(ROOT, "results", "full")
DOCS = os.path.abspath(os.path.join(ROOT, "..", "docs"))
have_results = os.path.exists(os.path.join(FULL, "spectra.npz")) and "fair_nulls" in open(os.path.join(FULL, "summary.json")).read()


def test_island_null_is_equal_volume_and_same_structure():
    g = designs.make_grid(32)
    ms = 0.7179
    ens = designs.random_island_ensemble(g, 10.0, ms, n=8)
    for r in ens:
        assert abs(r["s"].mean() - ms) < 1e-9
        assert r["s"].min() < 0.05 and r["s"].max() > 0.95        # soft island (s ~ 0) in stiff matrix (s ~ 1)
        assert r["params"]["s_in"] == 0.0
    assert len({tuple(np.round(r["s"].ravel()[:50], 6)) for r in ens}) == 8     # different positions / sizes
    again = designs.random_island_ensemble(g, 10.0, ms, n=8)
    assert all(np.array_equal(a["s"], b["s"]) for a, b in zip(ens, again))       # deterministic


def test_translated_null_keeps_area_and_moves_island():
    g = designs.make_grid(32)
    s = designs.island_field((32, 42), 0.5, 0.65, 0.3, 0.3, 0.0, 0.7)
    tr = designs.translate_ensemble(g, 10.0, s, n=10)
    for r in tr:
        assert abs(r["s"].mean() - s.mean()) <= 0.005 + 1e-12
        assert r["shift"] != (0, 0) and not np.array_equal(r["s"], s)


def test_direct_search_candidates_deterministic_and_budget_prefix():
    g = designs.make_grid(32)
    for fam in search.FAMILIES:
        a = search.candidate(10, g, 0.7, 5, 17, fam)[0]
        b = search.candidate(10, g, 0.7, 5, 17, fam)[0]
        assert np.array_equal(a, b) and abs(a.mean() - 0.7) < 1e-6
        assert not np.array_equal(a, search.candidate(10, g, 0.7, 5, 18, fam)[0])
    sc = np.array([1., 5., 2., 9., 3., 4.])
    assert search.select(sc, (3, 6)) == {3: 1, 6: 3}                  # best of the FIRST B candidates


def test_null_compare_and_verdict_logic():
    rng = np.random.default_rng(0)
    des = np.array([6.0, 6.1, 6.2])
    low = rng.normal(3, .3, 40)
    nc = analysis.null_compare(des, low)
    assert nc["designed_separable"] and nc["n_null_ge_designed_median"] == 0 and abs(nc["rank_p"] - 2 / 41) < 1e-12
    hi = np.r_[low[:35], 6.5, 6.4, 6.3, 6.2, 6.15]
    nh = analysis.null_compare(des, hi)
    assert not nh["designed_separable"] and nh["n_null_ge_designed_median"] == 5
    s_low = analysis.search_compare(des, [5.0, 5.5, 5.9])
    s_hi = analysis.search_compare(des, [5.0, 7.5, 5.9])
    assert s_low["designed_above_all_search_runs"] and not s_hi["designed_above_all_search_runs"] and s_hi["n_search_ge_designed_median"] == 1
    v = analysis.fair_verdict(nc, nc, dict(B60=s_low, B300=s_low))
    assert v["designed_exceeds_fair_nulls"]
    assert not analysis.fair_verdict(nc, nc, dict(B60=s_low, B300=s_hi))["designed_exceeds_fair_nulls"]
    assert not analysis.fair_verdict(nh, nc, dict(B60=s_low))["designed_exceeds_fair_nulls"]


def test_cluster_designs_counts_distinct_designs():
    base = np.random.default_rng(1).random((8, 8)) + 1
    f = [base, base * 1.001, base + 0.0001, np.random.default_rng(2).random((8, 8)) + 1]
    cl = analysis.cluster_designs(f)
    assert len(cl) == 2 and cl[0] == [0, 1, 2] and cl[1] == [3]


def test_old_flags_carry_caveat():
    r = analysis.compare([3, 3.1, 3.2], np.random.default_rng(0).normal(1, .2, 40), 1.0)
    assert "fair_nulls" in r["caveat"] and "one distinct design" in r["caveat"].replace("~1", "one")


@pytest.mark.skipif(not have_results, reason="no saved full results with fair nulls")
def test_saved_fair_null_numbers_recomputed_from_spectra():
    d = np.load(os.path.join(FULL, "spectra.npz"))
    S = json.load(open(os.path.join(FULL, "summary.json")))
    for kap in (3, 10):
        for eta in (0.01, 0.05, 0.1):
            g = lambda pre: np.array([d[k].mean() for k in d.files if k.startswith(f"k{kap}|{pre}") and k.endswith(f"|eta{eta:g}|TL")])
            o = np.median(g("opt_s"))
            f = S["results"][f"kappa{kap}"]["stats"][f"{eta:g}"]["fair_nulls"]
            for pre, key in (("isl_", "island_null"), ("trn_", "translated_null")):
                v = g(pre)
                assert len(v) == 40
                assert abs(np.median(v) - f[key]["median"]) < 1e-9 and f[key]["n_null_ge_designed_median"] == int(np.sum(v >= o))
            for fam in ("island", "field"):
                for b in (60, 300):
                    v = g(f"ds{fam[0]}{b}_s")
                    e = f["direct_search"][f"{fam}_B{b}"]
                    assert len(v) == 5 and abs(np.median(v) - e["median"]) < 1e-9
                    assert e["n_search_ge_designed_median"] == int(np.sum(v >= o))
            assert f["verdict"]["designed_exceeds_fair_nulls"] is False       # honest negative: recorded, not hidden


@pytest.mark.skipif(not have_results, reason="no saved full results with fair nulls")
def test_notes_and_release_doc_wording_and_headline_numbers():
    notes = open(os.path.join(DOCS, "09_ACOUSTIC_NOTES.md")).read()
    rel = os.path.join(DOCS, "11_ACOUSTIC_FIX_AND_RELEASE.md")
    if not os.path.exists(rel):
        pytest.skip("release doc not written yet")
    rel = open(rel).read()
    for t in (notes, rel):
        assert "not validated against experiment" in t
        assert not re.search(r"\bnovel\b|\bproven\b|\bproves?\b|\bfirst\b|first-ever|state[- ]of[- ]the[- ]art|\bbeats?\b|\boutperform", t, re.I)
    S = json.load(open(os.path.join(FULL, "summary.json")))
    f = S["results"]["kappa10"]["stats"]["0.05"]["fair_nulls"]
    for needle in (f"{f['island_null']['median']:.2f}", f"{f['island_null']['max']:.2f}", f"{f['island_null']['designed_median']:.2f}",
                   f"{f['direct_search']['island_B60']['median']:.2f}", f"{f['direct_search']['island_B300']['median']:.2f}",
                   f"{f['direct_search']['field_B60']['median']:.2f}", f"{f['direct_search']['field_B300']['median']:.2f}"):
        assert needle in notes and needle in rel, needle
