"""Optimiser-free direct search baseline: random search over soft-island position / size / aspect / angle / contrast,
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


def candidate(kappa, shape, mean_s, seed, k):
    """k-th candidate of search `seed` (deterministic, independent of budget and of the other candidates)."""
    rng = np.random.default_rng([int(seed), int(k), int(kappa), 4242])
    s, p = designs.random_island(shape, mean_s, rng, s_in_max=S_IN_MAX)
    return s, p


def select(proxy, budgets):
    """proxy: array (n_candidates,) of proxy scores of one seed -> {budget: index of best of the first `budget`}."""
    proxy = np.asarray(proxy)
    return {int(b): int(np.argmax(proxy[:b])) for b in budgets}
