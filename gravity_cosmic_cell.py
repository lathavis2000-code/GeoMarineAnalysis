"""Gravity dial + cosmic-ray burst, exact Lindblad solver (no neural network).

Paste into one Colab cell. Needs only numpy, matplotlib, ipywidgets.
All numbers are SIMULATED, in dimensionless units (not SI, not a prediction
for any real BMV or superconducting-qubit experiment).
"""
from IPython.display import display
import ipywidgets as widgets
import matplotlib.pyplot as plt
import numpy as np

# ---------------------------------------------------------------- operators
I2 = np.eye(2, dtype=complex)
X = np.array([[0, 1], [1, 0]], dtype=complex)
Y = np.array([[0, -1j], [1j, 0]], dtype=complex)
Z = np.array([[1, 0], [0, -1]], dtype=complex)
Sm = np.array([[0, 1], [0, 0]], dtype=complex)  # |0><1|, ground state is |0>
kron = np.kron
I4 = np.eye(4, dtype=complex)


def on1(op):
  return kron(op, I2)


def on2(op):
  return kron(I2, op)


ZZ = kron(Z, Z)
plus = np.ones((2, 1), dtype=complex) / np.sqrt(2)
psi0 = kron(plus, plus)
RHO0 = psi0 @ psi0.conj().T

# ---------------------------------------------------------------- parameters
T_WIN = 10.0  # dimensionless window
G_GRAV = 0.8  # coherent ZZ coupling at alpha = 1 (dimensionless!)
GAMMA_CL = 0.25  # local dephasing standing in for "classical gravity" at alpha = 0
TAU_CR = 4.0  # burst recovery time
ONSET_W = 0.05  # onset smoothing width of the burst
N_STEPS = 4000  # RK4 steps


# ------------------------------------------------- exact superoperator solver
# Row-major vec: vec(A rho B) = kron(A, B.T) vec(rho).
def _lm(A):
  return kron(A, I4)


def _rm(B):
  return kron(I4, B.T)


def _dissipator(L):
  """Superoperator of D[L](rho) = L rho L^+ - 1/2 {L^+ L, rho}."""
  LdL = L.conj().T @ L
  return kron(L, L.conj()) - 0.5 * _lm(LdL) - 0.5 * _rm(LdL)


def _burst_superop(channel, corr):
  """Cosmic-ray generator, unit rate. corr=0 independent, corr=1 collective.

  Collective operator L = (A1 + A2) has the same single-qubit rates as the
  independent case plus cross terms, so corr interpolates with a valid
  (convex) Lindbladian.
  """
  if channel == "relaxation":
    ops = [(Sm, 1.0)]  # amplitude damping, plus extra dephasing below
    extra = [(Z, 0.5)]
  else:  # "depolarizing": unbiased heating, no preferred pure end state
    ops = [(X, 1.0 / 3), (Y, 1.0 / 3), (Z, 1.0 / 3)]
    extra = []
  S = np.zeros((16, 16), dtype=complex)
  for A, w in ops + extra:
    ind = _dissipator(on1(A)) + _dissipator(on2(A))
    col = _dissipator(on1(A) + on2(A))
    S += w * ((1 - corr) * ind + corr * col)
  return S


_H = lambda a: -1j * (_lm(a * G_GRAV * ZZ) - _rm(a * G_GRAV * ZZ))
_DEPH_LOCAL = _dissipator(on1(Z)) + _dissipator(on2(Z))


def solve(alpha, flux, t_strike, channel="relaxation", corr=0.0):
  """Exact (RK4, tiny step) evolution. Returns t[N+1], rho[N+1,4,4]."""
  A = _H(alpha) + (1 - alpha) * GAMMA_CL * _DEPH_LOCAL
  B = flux * _burst_superop(channel, corr)
  h = T_WIN / N_STEPS
  ts = np.linspace(0.0, T_WIN, N_STEPS + 1)

  def g(t):
    onset = 1.0 / (1.0 + np.exp(-(t - t_strike) / ONSET_W))
    return onset * np.exp(-max(t - t_strike, 0.0) / TAU_CR)

  def f(v, t):
    return A @ v + g(t) * (B @ v)

  v = RHO0.reshape(16).copy()
  out = np.empty((N_STEPS + 1, 16), dtype=complex)
  for i, t in enumerate(ts):
    out[i] = v
    k1 = f(v, t)
    k2 = f(v + 0.5 * h * k1, t + 0.5 * h)
    k3 = f(v + 0.5 * h * k2, t + 0.5 * h)
    k4 = f(v + h * k3, t + h)
    v = v + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
  return ts, out.reshape(-1, 4, 4)


# ---------------------------------------------------------------- metrics
def log_negativity(rho):
  pt = rho.reshape(-1, 2, 2, 2, 2).transpose(0, 1, 4, 3, 2).reshape(-1, 4, 4)
  ev = np.linalg.eigvalsh(pt)
  return np.log2(np.maximum(np.abs(ev).sum(-1), 1.0))


def purity(rho):
  return np.einsum("tij,tji->t", rho, rho).real


# ---------------------------------------------------------------- self-checks
def _self_check():
  t, r = solve(1.0, 0.0, 3.5)
  exact = np.log2(1 + np.abs(np.sin(2 * G_GRAV * t)))
  err = np.max(np.abs(log_negativity(r) - exact))
  assert err < 1e-6, f"clean alpha=1 E_N off closed form by {err:.2e}"
  for ch, c in [("relaxation", 0.0), ("relaxation", 1.0), ("depolarizing", 1.0)]:
    _, r = solve(0.7, 0.5, 3.0, ch, c)
    assert np.allclose(np.trace(r, axis1=1, axis2=2), 1, atol=1e-8)
    assert np.linalg.eigvalsh(r).min() > -1e-8, "rho lost positivity"
    assert np.allclose(r, r.conj().transpose(0, 2, 1), atol=1e-10)
  _, r0 = solve(0.0, 0.5, 3.0, "relaxation", 0.0)
  assert log_negativity(r0).max() < 1e-9, "alpha=0 + independent noise must stay separable"
  print("Self-checks passed: closed-form E_N, trace, Hermiticity, positivity, separability at alpha=0.")


_self_check()


# ---------------------------------------------------------------- explorer
def explore(
    gravity_alpha=0.90,
    cosmic_flux=0.35,
    strike_time=3.5,
    channel="relaxation",
    burst_correlation=1.0,
    compare_independent=True,
    show_clean_ref=True,
):
  t, rho = solve(gravity_alpha, cosmic_flux, strike_time, channel, burst_correlation)
  _, rho_c = solve(gravity_alpha, 0.0, strike_time, channel, 0.0)
  EN, PU = log_negativity(rho), purity(rho)
  EN_c, PU_c = log_negativity(rho_c), purity(rho_c)
  if compare_independent and burst_correlation > 0:
    _, rho_i = solve(gravity_alpha, cosmic_flux, strike_time, channel, 0.0)
    EN_i, PU_i = log_negativity(rho_i), purity(rho_i)

  fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 4.4), dpi=110)
  if show_clean_ref:
    ax1.plot(t, EN_c, ":", color="#27ae60", lw=2.2, label="No-burst reference")
    ax2.plot(t, PU_c, ":", color="#27ae60", lw=2.2, label="No-burst reference")
  if compare_independent and burst_correlation > 0:
    ax1.plot(t, EN_i, "--", color="#e67e22", lw=2, label="Burst, independent (c=0)")
    ax2.plot(t, PU_i, "--", color="#e67e22", lw=2, label="Burst, independent (c=0)")
  ax1.plot(t, EN, color="#e74c3c", lw=2.5, label=f"Burst, correlation c={burst_correlation:.2f}")
  ax2.plot(t, PU, color="#2980b9", lw=2.5, label=f"Burst, correlation c={burst_correlation:.2f}")
  for ax in (ax1, ax2):
    ax.axvline(strike_time, color="#8e44ad", ls="-.", lw=1.8, label=f"Burst onset t={strike_time:.2f}")
    ax.set_xlabel("Time (dimensionless units)")
    ax.grid(alpha=0.3)
    ax.legend(loc="upper right", fontsize=8)
  ax1.set_title(f"SIMULATED entanglement, alpha={gravity_alpha:.2f}, {channel}", fontweight="bold")
  ax1.set_ylabel("Log-negativity $E_N$")
  ax1.set_ylim(-0.04, 1.05)
  ax2.set_title("SIMULATED purity", fontweight="bold")
  ax2.set_ylabel(r"Purity $\mathrm{Tr}(\rho^2)$")
  ax2.set_ylim(0.2, 1.05)
  plt.tight_layout()
  plt.show()


_style = {"description_width": "initial"}
_lay = widgets.Layout(width="520px")
ui = widgets.interactive(
    explore,
    gravity_alpha=widgets.FloatSlider(
        value=0.90, min=0.0, max=1.0, step=0.02,
        description="Gravity dial alpha (0 = local noise only, 1 = coherent ZZ):",
        style=_style, layout=_lay, continuous_update=False),
    cosmic_flux=widgets.FloatSlider(
        value=0.35, min=0.0, max=0.6, step=0.02, description="Burst strength:",
        style=_style, layout=_lay, continuous_update=False),
    strike_time=widgets.FloatSlider(
        value=3.5, min=1.0, max=8.5, step=0.25, description="Burst onset time:",
        style=_style, layout=_lay, continuous_update=False),
    channel=widgets.Dropdown(
        options=["relaxation", "depolarizing"], value="relaxation",
        description="Burst channel:", style=_style),
    burst_correlation=widgets.FloatSlider(
        value=1.0, min=0.0, max=1.0, step=0.1,
        description="Burst correlation c (0 = independent, 1 = collective):",
        style=_style, layout=_lay, continuous_update=False),
    compare_independent=widgets.Checkbox(value=True, description="Overlay independent-burst (c=0) curve"),
    show_clean_ref=widgets.Checkbox(value=True, description="Overlay no-burst reference"),
)
display(ui)
