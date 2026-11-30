"""Optimiser-free direct search baseline: random search over (a) soft-island position / size / aspect / angle / contrast and (b) smooth random fields,
selecting on the forced band-mean TL itself (no eigenvalue problem, no IPR, no gradients).

Protocol (fixed before the run): for each search seed, draw `budget_max` candidate equal-volume islands in sequence
(mean(s) = mean of the optimised designs, contrast s_in in [0, S_IN_MAX]); score every candidate by the band-mean TL at
SEARCH_ETA on a coarse PROXY_NFREQ-point frequency grid (one candidate = PROXY_NFREQ forward solves); the design
returned for budget B is the best of the first B candidates. The returned designs are then re-evaluated on the full
frequency grid at every eta. Budgets 60 and 300 candidates = 5760 and 28800 forward (single-frequency) solves.
The search sees only the SEARCH_ETA objective; the other etas are out-of-sample transfers.
"""
import numpy as np

from . import designs

SEARCH_ETA = 0.05
S_IN_MAX = 0.3
PROXY_NFREQ = 96
BUDGETS = (60, 300)
FAMILIES = ("island", "field")      # island: soft-island parameters (position, size, aspect, angle, contrast);
#                                     field: smooth random fields (the same generator as the smooth random baseline)


def candidate(kappa, grid, mean_s, seed, k, family="island"):
    """k-th candidate of search `seed` (deterministic, independent of budget and of the other candidates).
    `grid` is the panel grid; all candidates have mean(s) == mean_s (equal volume)."""
    if family == "island":
        rng = np.random.default_rng([int(seed), int(k), int(kappa), 4242])
        return designs.random_island((grid.Ny, grid.Nx), mean_s, rng, s_in_max=S_IN_MAX)
    if family == "field":
        return designs.random_smooth(grid, kappa, int(seed) * 100003 + int(k) + 5_000_000, mean_s), dict(kind="smooth")
    raise ValueError(family)


def select(proxy, budgets):
    """proxy: array (n_candidates,) of proxy scores of one seed -> {budget: index of best of the first `budget`}."""
    proxy = np.asarray(proxy)
    return {int(b): int(np.argmax(proxy[:b])) for b in budgets}
