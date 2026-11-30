"""Acoustic (Option 1) light prototype: forced Helmholtz transmission-loss study on top of `bsp` (read-only use).

RESEARCH SIMULATION, NONDIMENSIONAL, NOT VALIDATED AGAINST EXPERIMENT.
Importing this package makes the sibling `bsp` package importable (adds ../../src to sys.path if needed);
nothing in `bsp` is modified.
"""
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")   # one thread per worker process; parallelism is over designs

_HERE = os.path.dirname(os.path.abspath(__file__))
_BSP_SRC = os.path.abspath(os.path.join(_HERE, "..", "..", "..", "src"))
try:
    import bsp  # noqa: F401
except ImportError:  # pragma: no cover - depends on the environment
    if _BSP_SRC not in sys.path:
        sys.path.insert(0, _BSP_SRC)
    import bsp  # noqa: F401

LABEL = "research simulation, nondimensional, not validated against experiment"
LIMITATIONS = ("2D scalar acoustic model (-div((1/rho) grad p) = (omega^2/K) p), nondimensional, constant-eta loss, "
               "no real materials, no fabrication constraints.")
