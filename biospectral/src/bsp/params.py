"""Parameter loading and dataclasses.

Values come from parameters.json (a copy of the JSON block in docs/03_PARAMETERS.md).
verified code "Y" -> verified=True; "P" (partial) and "N" (assumption) -> verified=False.
No parameter currently has code "Y", so every parameter used is counted as unverified.
"""
import json
import os
from dataclasses import dataclass, field

import numpy as np

LABEL = "research simulation, not a medical device, parameters unverified"
LIMITATIONS = ("Limitations: passive barrier only (no active cell remodelling); scalar anti-plane model "
               "(not full elasticity); homogenised pores (nm mesh and um pores not resolved on the grid).")

_HERE = os.path.dirname(os.path.abspath(__file__))

# constants chosen by the design (not in 03_PARAMETERS.md); always unverified
DESIGN_CONSTANTS = {
    "src_sigma_um": 10.0,
    "theta_b": 0.0,
    "pore_tail_factor": 1.0,
    "filter_radius_cells": 2.0,
    "reg_tv": 1e-3,
    "L_scaffold_um": 1000.0,
    "r_nutrient_nm": 0.2,
}


class ParamSet:
    def __init__(self, path=None):
        path = path or os.path.join(_HERE, "parameters.json")
        with open(path) as f:
            self.raw = json.load(f)
        self.used = set()

    def get(self, name, which="nominal"):
        if name in self.raw:
            self.used.add(name)
            return float(self.raw[name][which])
        if name in DESIGN_CONSTANTS:
            self.used.add(name)
            return float(DESIGN_CONSTANTS[name])
        raise KeyError(name)

    def range(self, name):
        self.used.add(name)
        r = self.raw[name]
        return float(r["low"]), float(r["high"])

    def verified(self, name):
        if name in self.raw:
            return self.raw[name]["verified"] == "Y"
        return False

    def n_unverified(self, used=None):
        used = self.used if used is None else used
        return sum(1 for u in used if not self.verified(u))

    def unverified_names(self, used=None):
        used = self.used if used is None else used
        return sorted(u for u in used if not self.verified(u))


PARAMS = ParamSet()


def n_unverified(used=None):
    return PARAMS.n_unverified(used)


def footer(extra=""):
    """Text carried on every plot and report."""
    n = PARAMS.n_unverified()
    return (f"{LABEL} | {n} unverified parameters read by this stage (count differs by stage; none verified)"
            + (f" | {extra}" if extra else ""))


def _finite(*xs):
    return all(np.isfinite(x) for x in xs)


def check_cap(pore_cap_um, d_sq_um, margin_um):
    """Hard rule: pore_cap <= d_nucleus_squeeze - squeeze_margin, with squeeze_margin STRICTLY > 0.

    A non-positive margin would let the cap reach or exceed the nuclear squeeze threshold (defect D1), so it is
    rejected here (and in derive_cap) rather than treated as an implicit assumption.
    """
    if not _finite(pore_cap_um, d_sq_um, margin_um):
        raise ValueError("pore cap, squeeze threshold and margin must be finite")
    if margin_um <= 0:
        raise ValueError(f"squeeze_margin_um must be > 0 (got {margin_um}); the cap must stay strictly below the squeeze threshold")
    if d_sq_um <= 0:
        raise ValueError(f"d_squeeze_um must be > 0 (got {d_sq_um})")
    if pore_cap_um <= 0:
        raise ValueError(f"pore_cap_um must be > 0 (got {pore_cap_um})")
    if pore_cap_um > d_sq_um - margin_um + 1e-12:
        raise ValueError(f"pore_cap_um={pore_cap_um} exceeds d_squeeze-margin={d_sq_um - margin_um}")
    return pore_cap_um


def derive_cap(d_sq_um, margin_um, pore_min_um=None):
    if not _finite(d_sq_um, margin_um):
        raise ValueError("d_squeeze and margin must be finite")
    if margin_um <= 0:
        raise ValueError(f"squeeze_margin_um must be > 0 (got {margin_um})")
    cap = d_sq_um - margin_um
    if cap <= 0:
        raise ValueError("derived pore cap is not positive")
    if pore_min_um is not None and cap <= pore_min_um:
        raise ValueError("derived pore cap is not above pore_min_um")
    return cap


@dataclass(frozen=True)
class MaterialParams:
    """Immutable (frozen) so the pore cap validated in __post_init__ cannot be changed afterwards (defect D3).
    Build a variant with a new instance; every construction re-runs check_cap."""
    d_squeeze_um: float = 3.0
    margin_um: float = 1.0
    pore_min_um: float = 1.0
    pore_cap_um: float = 2.0
    eps_min: float = 0.7
    eps_max: float = 0.9
    bruggeman_exp: float = 1.5
    xi_lo_nm: float = 3.4
    xi_hi_nm: float = 16.0
    pore_max_phys_um: float = 30.0
    verified: bool = False

    def __post_init__(self):
        check_cap(self.pore_cap_um, self.d_squeeze_um, self.margin_um)
        if not self.pore_min_um < self.pore_cap_um:
            raise ValueError("pore_min must be below pore_cap")

    @classmethod
    def from_params(cls, ps=None, **over):
        ps = ps or PARAMS
        d = dict(d_squeeze_um=ps.get("d_nucleus_squeeze_um"), margin_um=ps.get("squeeze_margin_um"),
                 pore_min_um=ps.get("pore_min_um"), eps_min=ps.get("eps_min"), eps_max=ps.get("eps_max"),
                 bruggeman_exp=ps.get("bruggeman_exp"), xi_lo_nm=ps.range("mesh_size_nm")[0],
                 xi_hi_nm=ps.range("mesh_size_nm")[1], pore_max_phys_um=ps.get("pore_max_phys_um"))
        d.update(over)
        d.setdefault("pore_cap_um", derive_cap(d["d_squeeze_um"], d["margin_um"], d["pore_min_um"]))
        if "pore_cap_um" not in over:
            d["pore_cap_um"] = derive_cap(d["d_squeeze_um"], d["margin_um"], d["pore_min_um"])
        return cls(**d)


@dataclass
class SoluteParams:
    name: str = "mmp"
    D_free_um2_s: float = 10.0
    r_nm: float = 3.7
    verified: bool = False

    @classmethod
    def mmp(cls, ps=None, **over):
        ps = ps or PARAMS
        d = dict(name="mmp", D_free_um2_s=ps.get("D_mmp_free_um2_s"), r_nm=ps.get("r_mmp_nm"))
        d.update(over)
        return cls(**d)

    @classmethod
    def oxygen(cls, ps=None, **over):
        ps = ps or PARAMS
        d = dict(name="o2", D_free_um2_s=ps.get("D_o2_free_um2_s"), r_nm=ps.get("r_nutrient_nm"))
        d.update(over)
        return cls(**d)

    @classmethod
    def glucose(cls, ps=None, **over):
        ps = ps or PARAMS
        d = dict(name="glucose", D_free_um2_s=ps.get("D_glucose_free_um2_s"), r_nm=ps.get("r_glucose_nm"))
        d.update(over)
        return cls(**d)

    @classmethod
    def drug(cls, ps=None, r_nm=None, **over):
        ps = ps or PARAMS
        r = r_nm if r_nm is not None else ps.get("r_drug_nm")
        from .units import stokes_einstein_um2_s
        d = dict(name="drug", D_free_um2_s=float(stokes_einstein_um2_s(r)), r_nm=r)
        d.update(over)
        return cls(**d)


@dataclass
class EnzymeParams:
    k_decay_s: float = 1e-4
    K_bind: float = 10.0
    theta_b: float = 0.0
    E_thr_rel: float = 0.10
    src_sigma_um: float = 20.0
    source_rate: float = 1.0
    verified: bool = False

    @classmethod
    def from_params(cls, ps=None, **over):
        ps = ps or PARAMS
        d = dict(k_decay_s=ps.get("k_mmp_decay_s"), K_bind=ps.get("K_bind_mmp"), theta_b=ps.get("theta_b"),
                 E_thr_rel=ps.get("E_thr_rel"), src_sigma_um=ps.get("src_sigma_um"),
                 source_rate=ps.get("mmp_source_rate"))
        d.update(over)
        return cls(**d)


@dataclass
class ReachTarget:
    Rx_um: float = 50.0
    Ry_um: float = 25.0
    E_thr_rel: float = 0.10
    src: str = "center"


@dataclass
class DegParams:
    k_cat_mmp: float = 3.83e-2
    K_M_mmp_uM: float = 3.9
    alpha_G: float = 1.5
    beta_pore: float = 0.33
    X_floor: float = 0.02
    enzyme_sink_per_cleavage: float = 0.0
    S_hat: float = 1.0           # source rate in units of K_M um^2/s (free scale)
    verified: bool = False

    @classmethod
    def from_params(cls, ps=None, **over):
        ps = ps or PARAMS
        d = dict(k_cat_mmp=ps.get("k_cat_mmp"), K_M_mmp_uM=ps.get("K_M_mmp"), alpha_G=ps.get("alpha_G"),
                 beta_pore=ps.get("beta_pore"), X_floor=ps.get("X_floor"),
                 enzyme_sink_per_cleavage=ps.get("enzyme_sink_per_cleavage"))
        d.update(over)
        return cls(**d)
