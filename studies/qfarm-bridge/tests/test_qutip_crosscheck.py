"""Cross-check the analytic Gaussian model against a real QuTiP Fock/Lindblad calculation."""
import numpy as np
import pytest

qt = pytest.importorskip("qutip")

import physics as P


@pytest.mark.parametrize("db,kappa", [(0.0, 0.0), (6.0, 0.0), (10.5, 0.2), (9.0, 0.05)])
def test_variances_and_gain_match_qutip(db, kappa):
    N = 120  # Fock cutoff must be large: N=60 is already 0.2% off at 10.5 dB
    r = P.squeeze_r_from_db(db)
    a = qt.destroy(N)
    X = (a + a.dag()) / np.sqrt(2)
    Pq = -1j * (a - a.dag()) / np.sqrt(2)
    alpha = 0.3
    psi = qt.displace(N, alpha / np.sqrt(2)) * qt.squeeze(N, +r) * qt.basis(N, 0)
    rho = qt.mesolve(0 * a.dag() * a, qt.ket2dm(psi), [0, 1], c_ops=[np.sqrt(kappa) * a] if kappa else []).states[-1]
    eta, vx, vp = P.quadrature_variances(r, kappa)
    assert qt.variance(X, rho) == pytest.approx(vx, rel=1e-3)
    assert qt.variance(Pq, rho) == pytest.approx(vp, rel=1e-3)
    assert qt.expect(X, rho) == pytest.approx(np.sqrt(eta) * alpha, rel=1e-3)


def test_negative_sign_is_the_old_bug():
    N, r = 60, 1.2
    a = qt.destroy(N)
    X = (a + a.dag()) / np.sqrt(2)
    wrong = qt.squeeze(N, -r) * qt.basis(N, 0)
    assert qt.variance(X, wrong) > P.VACUUM_VAR
