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


def solve(alpha, flux, t_strike, channel="relaxation", corr=0.0,
          t_end=T_WIN, n_steps=N_STEPS, spurious=0.0, dephase_scale=1.0):
  """Exact (RK4, tiny step) evolution. Returns t[N+1], rho[N+1,4,4].

  `spurious` adds a non-gravitational coherent ZZ coupling (stray EM or
  Casimir-like) of strength spurious*G_GRAV that is present whatever alpha is.
  `dephase_scale` rescales the (1-alpha) local-dephasing stand-in for classical
  gravity (0 = a noiseless alpha=0 world).
  """
  A = _H(alpha + spurious) + (1 - alpha) * GAMMA_CL * dephase_scale * _DEPH_LOCAL
  B = flux * _burst_superop(channel, corr)
  h = t_end / n_steps
  ts = np.linspace(0.0, t_end, n_steps + 1)

  def g(t):
    onset = 0.5 * (1.0 + np.tanh(0.5 * (t - t_strike) / ONSET_W))
    return onset * np.exp(-max(t - t_strike, 0.0) / TAU_CR)

  def f(v, t):
    return A @ v + g(t) * (B @ v)

  v = RHO0.reshape(16).copy()
  out = np.empty((n_steps + 1, 16), dtype=complex)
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


# =========================================================================
# MEASUREMENT LAYER: finite shots, muon veto, readout error, witness test
# =========================================================================
# The experimenter never sees rho. They run many repeated runs, measure Pauli
# bases (9 settings for 2 qubits), and test the fidelity witness
#     F_hat = <psi_t|rho|psi_t>  >  B_t = largest Schmidt coeff^2 of psi_t,
# where psi_t is the ideal (alpha=1, no-burst) state. F > B_t is impossible
# for any separable state, so it certifies entanglement. Decision rule:
#     claim "entangled" if (F_hat - B_t) / SE > z_threshold.
# A burst hits a run with probability p_hit at a random time before the
# measurement. A muon veto flags bursts with efficiency veto_eff and flags
# clean runs by mistake with false_veto; flagged runs are discarded, which
# purifies the ensemble but costs shots.
from functools import lru_cache

PAULIS = [I2, X, Y, Z]
_HAD = np.array([[1, 1], [1, -1]], dtype=complex) / np.sqrt(2)
_ROT = {1: _HAD, 2: _HAD @ np.diag([1, -1j]), 3: np.eye(2, dtype=complex)}  # X, Y, Z


def _target(t_m):
  """Ideal clean alpha=1 state at time t_m, its Pauli coefficients, and B_t."""
  psi = np.exp(-1j * G_GRAV * t_m * np.diag(ZZ).real) * psi0[:, 0]
  conc = 2 * abs(psi[0] * psi[3] - psi[1] * psi[2])
  bound = 0.5 * (1 + np.sqrt(max(1 - conc * conc, 0.0)))
  proj = np.outer(psi, psi.conj())
  coef = {}
  for i in range(4):
    for j in range(4):
      if (i, j) == (0, 0):
        continue
      c = np.trace(proj @ kron(PAULIS[i], PAULIS[j])).real
      if abs(c) > 1e-9:
        coef[(i, j)] = c
  return proj, coef, bound, conc


@lru_cache(maxsize=64)
def _run_states(alpha, spurious, flux, channel, corr, t_m, dscale):
  """(no-burst state, burst-averaged state) at t_m; burst onset ~ U(0.5, t_m-0.25)."""
  kw = dict(t_end=t_m, n_steps=max(200, int(t_m * 100)), spurious=spurious,
            dephase_scale=dscale)
  clean = solve(alpha, 0.0, 99.0, channel, corr, **kw)[1][-1]
  strikes = np.linspace(0.5, t_m - 0.25, 10)
  burst = np.mean(
      [solve(alpha, flux, ts, channel, corr, **kw)[1][-1] for ts in strikes],
      axis=0,
  )
  return clean, burst


def _ensemble(clean, burst, p_hit, eta, f_false, veto):
  if veto:
    wb, wc = p_hit * (1 - eta), (1 - p_hit) * (1 - f_false)
  else:
    wb, wc = p_hit, 1 - p_hit
  kept = wb + wc
  return (wc * clean + wb * burst) / kept, kept


def _basis_probs(rho, eps):
  c1 = np.array([[1 - eps, eps], [eps, 1 - eps]])
  c2 = kron(c1, c1)  # symmetric readout flips, deliberately NOT corrected
  out = {}
  for a in (1, 2, 3):
    for b in (1, 2, 3):
      U = kron(_ROT[a], _ROT[b])
      p = np.clip(np.real(np.diag(U @ rho @ U.conj().T)), 0, None)
      out[(a, b)] = c2 @ (p / p.sum())
  return out


def _simulate(rho, coef, bound, n_eff, eps, reps, rng):
  """`reps` independent experiments, n_eff kept shots per setting."""
  cnt = {k: rng.multinomial(n_eff, p, size=reps) for k, p in _basis_probs(rho, eps).items()}
  m = {}
  for (a, b), c in cnt.items():
    m[(a, b, "ab")] = (c[:, 0] - c[:, 1] - c[:, 2] + c[:, 3]) / n_eff
    m[(a, b, "a")] = (c[:, 0] + c[:, 1] - c[:, 2] - c[:, 3]) / n_eff
    m[(a, b, "b")] = (c[:, 0] - c[:, 1] + c[:, 2] - c[:, 3]) / n_eff
  F, var = np.full(reps, 0.25), np.zeros(reps)
  for (i, j), c in coef.items():
    if i and j:
      est, n = m[(i, j, "ab")], n_eff
    elif i:
      est, n = np.mean([m[(i, b, "a")] for b in (1, 2, 3)], axis=0), 3 * n_eff
    else:
      est, n = np.mean([m[(a, j, "b")] for a in (1, 2, 3)], axis=0), 3 * n_eff
    F += 0.25 * c * est
    var += (0.25 * c) ** 2 * (1 - est**2 + 1.0 / n) / n
  return F, (F - bound) / np.sqrt(var)


def _config_stats(h_alpha, veto, n_raw, reps, rng, P):
  clean, burst = _run_states(h_alpha, P["spurious"], P["flux"], P["channel"], P["corr"], P["t_m"], P["dscale"])
  rho, kept = _ensemble(clean, burst, P["p_hit"], P["eta"], P["f_false"], veto)
  proj, coef, bound, _ = _target(P["t_m"])
  F, z = _simulate(rho, coef, bound, max(2, int(round(n_raw * kept))), P["eps"], reps, rng)
  return z, kept, float(np.real(np.trace(proj @ rho))), bound


def _measurement_self_check():
  rng = np.random.default_rng(0)
  for t_m in (3.0, 4.5):
    proj, coef, bound, conc = _target(t_m)
    assert abs(np.log2(1 + conc) - log_negativity(proj[None])[0]) < 1e-9
    worst = 0.0
    for _ in range(3000):  # random pure product states can't beat the bound
      a, b = rng.normal(size=(2, 2)) + 1j * rng.normal(size=(2, 2))
      v = kron((a / np.linalg.norm(a))[:, None], (b / np.linalg.norm(b))[:, None])
      worst = max(worst, np.real(v.conj().T @ proj @ v)[0, 0])
    assert worst <= bound + 1e-9, f"separable fidelity {worst} exceeds bound {bound}"
  P = dict(spurious=0.0, flux=0.35, channel="relaxation", corr=1.0, t_m=3.0,
           p_hit=0.0, eta=0.9, f_false=0.05, eps=0.0, dscale=1.0)
  F = np.mean(_simulate(_run_states(1.0, 0.0, 0.35, "relaxation", 1.0, 3.0, 1.0)[0],
                        _target(3.0)[1], _target(3.0)[2], 2000, 0.0, 200, rng)[0])
  assert abs(F - 1.0) < 0.01, f"F_hat estimator biased: {F}"
  z0, *_ = _config_stats(0.0, False, 1000, 300, rng, P)
  assert np.mean(z0 > 3.0) < 0.01, "false alarms under classical (alpha=0)"
  print("Measurement self-checks passed: witness bound vs random product states, "
        "estimator unbiased, no false alarms at alpha=0.")


_measurement_self_check()


def measure_explorer(
    alpha_true=1.0,
    t_meas=3.0,
    burst_flux=0.35,
    burst_corr=1.0,
    channel="relaxation",
    p_hit=0.30,
    veto_eff=0.90,
    false_veto=0.05,
    readout_err=0.02,
    spurious_coupling=0.0,
    dephase_scale=1.0,
    z_threshold=3.0,
    runs_for_hist=300,
):
  P = dict(spurious=spurious_coupling, flux=burst_flux, channel=channel,
           corr=burst_corr, t_m=t_meas, p_hit=p_hit, eta=veto_eff,
           f_false=false_veto, eps=readout_err, dscale=dephase_scale)
  rng = np.random.default_rng(7)
  _, _, bound, conc = _target(t_meas)
  cfgs = {
      "H1 quantum (alpha=%.2f), no veto" % alpha_true: (alpha_true, False, "#c0392b", "-"),
      "H1 quantum, with veto": (alpha_true, True, "#2980b9", "-"),
      "H0 classical (alpha=0), no veto": (0.0, False, "#7f8c8d", "--"),
      "H0 classical, with veto": (0.0, True, "#27ae60", "--"),
  }
  Ns = [10, 30, 100, 300, 1000, 3000, 10000]
  fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 4.6), dpi=110)
  zs, info = {}, {}
  for name, (a, veto, col, ls) in cfgs.items():
    pw = [np.mean(_config_stats(a, veto, n, 300, rng, P)[0] > z_threshold) for n in Ns]
    ax1.plot(Ns, pw, ls, marker="o", color=col, lw=2, label=name)
    z, kept, f_ex, _ = _config_stats(a, veto, runs_for_hist, 600, rng, P)
    zs[name], info[name] = z, (kept, f_ex)
  ax1.set_xscale("log")
  ax1.set_ylim(-0.03, 1.03)
  ax1.set_xlabel("Raw runs per measurement setting (9 settings)")
  ax1.set_ylabel(f"P(claim 'entangled' | z > {z_threshold:g})")
  ax1.set_title("SIMULATED: detection power (solid) and false alarms (dashed)", fontweight="bold")
  ax1.text(0.02, 0.5, "false-alarm resolution ~ 1/300", transform=ax1.transAxes, fontsize=8, alpha=0.7)
  ax1.grid(alpha=0.3)
  ax1.legend(loc="center right", fontsize=8)

  allz = np.concatenate(list(zs.values()))
  bins = np.linspace(np.percentile(allz, 0.5), np.percentile(allz, 99.5) + 1e-9, 50)
  for name, (a, veto, col, ls) in cfgs.items():
    kept, f_ex = info[name]
    ax2.hist(np.clip(zs[name], bins[0], bins[-1]), bins=bins, histtype="step", lw=2,
             color=col, ls=ls, label=f"{name} (F={f_ex:.2f}, kept {kept:.0%})")
  ax2.axvline(z_threshold, color="k", ls=":", lw=1.5, label=f"threshold z={z_threshold:g}")
  ax2.set_xlabel(r"Witness z-score  $(\hat F - B_t)/SE$")
  ax2.set_ylabel("Experiments (of 600)")
  warn = "  [target nearly separable: weak witness]" if conc < 0.3 else ""
  ax2.set_title(f"z at {runs_for_hist} raw runs/setting; B_t={bound:.2f}{warn}", fontweight="bold")
  ax2.legend(loc="upper right", fontsize=7.5)
  ax2.grid(alpha=0.3)
  plt.tight_layout()
  plt.show()


ui2 = widgets.interactive(
    measure_explorer,
    alpha_true=widgets.FloatSlider(value=1.0, min=0.2, max=1.0, step=0.1,
        description="True alpha under H1:", style=_style, layout=_lay, continuous_update=False),
    t_meas=widgets.FloatSlider(value=3.0, min=1.0, max=8.0, step=0.25,
        description="Measurement time:", style=_style, layout=_lay, continuous_update=False),
    burst_flux=widgets.FloatSlider(value=0.35, min=0.0, max=0.6, step=0.05,
        description="Burst strength:", style=_style, layout=_lay, continuous_update=False),
    burst_corr=widgets.FloatSlider(value=1.0, min=0.0, max=1.0, step=0.1,
        description="Burst correlation c:", style=_style, layout=_lay, continuous_update=False),
    channel=widgets.Dropdown(options=["relaxation", "depolarizing"], value="relaxation",
        description="Burst channel:", style=_style),
    p_hit=widgets.FloatSlider(value=0.30, min=0.0, max=1.0, step=0.05,
        description="P(burst hits a run):", style=_style, layout=_lay, continuous_update=False),
    veto_eff=widgets.FloatSlider(value=0.90, min=0.0, max=1.0, step=0.05,
        description="Muon-veto efficiency:", style=_style, layout=_lay, continuous_update=False),
    false_veto=widgets.FloatSlider(value=0.05, min=0.0, max=0.5, step=0.01,
        description="False-veto rate (clean runs lost):", style=_style, layout=_lay, continuous_update=False),
    readout_err=widgets.FloatSlider(value=0.02, min=0.0, max=0.15, step=0.01,
        description="Readout flip prob (uncorrected):", style=_style, layout=_lay, continuous_update=False),
    spurious_coupling=widgets.FloatSlider(value=0.0, min=0.0, max=1.0, step=0.05,
        description="Spurious non-gravity ZZ coupling (fraction of G):", style=_style, layout=_lay, continuous_update=False),
    dephase_scale=widgets.FloatSlider(value=1.0, min=0.0, max=1.0, step=0.1,
        description="Classical-gravity dephasing scale (0 = noiseless alpha=0):", style=_style, layout=_lay, continuous_update=False),
    z_threshold=widgets.FloatSlider(value=3.0, min=1.0, max=6.0, step=0.5,
        description="Decision threshold z:", style=_style, layout=_lay, continuous_update=False),
    runs_for_hist=widgets.IntSlider(value=300, min=30, max=3000, step=30,
        description="Runs/setting for histogram:", style=_style, layout=_lay, continuous_update=False),
)
display(ui2)


# =========================================================================
# TOMOGRAPHY-FREE WITNESS COMPARISON at equal total shots
# =========================================================================
# Three entanglement tests, each valid for ANY separable state, none needs
# a reconstructed rho:
#   Fidelity : F_hat > B_t           (9 Pauli settings; the witness above)
#   CHSH     : S > 2                 (4 settings, axes tuned to the target)
#   Trace    : sum_k E(u_k, v_k) > 1 (3 settings along the target's principal
#              correlation axes; from  ||T||_1 <= 1  for separable states)
# T is the 3x3 correlation matrix T_ij = <sigma_i x sigma_j> of the ideal
# (alpha=1, no-burst) state. All share one budget of total raw runs, split
# evenly over each test's settings, and the same veto/readout model.
def _axis_unitary(n):
  n = np.asarray(n, float)
  n = n / np.linalg.norm(n)
  w, v = np.linalg.eigh(n[0] * X + n[1] * Y + n[2] * Z)  # ascending: -1, +1
  return np.array([v[:, 1], v[:, 0]]).conj()  # rows <+n|, <-n|; outcome 0 = +1


def _witness_plans(t_m):
  proj = _target(t_m)[0]
  T = np.array([[np.trace(proj @ kron(PAULIS[i], PAULIS[j])).real for j in (1, 2, 3)]
                for i in (1, 2, 3)])
  U, s, Vh = np.linalg.svd(T)
  V = Vh.T
  trace = dict(terms=[(1.0, U[:, k], V[:, k]) for k in range(3)], bound=1.0, ideal=float(s.sum()))
  N = np.hypot(s[0], s[1])
  b = (s[0] * V[:, 0] + s[1] * V[:, 1]) / N
  bp = (s[0] * V[:, 0] - s[1] * V[:, 1]) / N
  chsh = dict(terms=[(1.0, U[:, 0], b), (1.0, U[:, 0], bp), (1.0, U[:, 1], b), (-1.0, U[:, 1], bp)],
              bound=2.0, ideal=float(2 * N))
  return trace, chsh


def _plan_expectation(rho, plan):
  """Exact (infinite-shot) value of a plan's statistic on rho."""
  tot = 0.0
  for w, na, nb in plan["terms"]:
    O = kron(sum(c * P for c, P in zip(na, (X, Y, Z))), sum(c * P for c, P in zip(nb, (X, Y, Z))))
    tot += w * np.real(np.trace(rho @ O))
  return tot


def _simulate_plan(rho, plan, n, eps, reps, rng):
  c1 = np.array([[1 - eps, eps], [eps, 1 - eps]])
  c2 = kron(c1, c1)
  tot, var = np.zeros(reps), np.zeros(reps)
  for w, na, nb in plan["terms"]:
    U = kron(_axis_unitary(na), _axis_unitary(nb))
    p = np.clip(np.real(np.diag(U @ rho @ U.conj().T)), 0, None)
    c = rng.multinomial(n, c2 @ (p / p.sum()), size=reps)
    E = (c[:, 0] - c[:, 1] - c[:, 2] + c[:, 3]) / n
    tot += w * E
    var += (1 - E**2 + 1.0 / n) / n
  return tot, (tot - plan["bound"]) / np.sqrt(var)


WITNESSES = ("fidelity", "chsh", "trace")
_SETTINGS = {"fidelity": 9, "chsh": 4, "trace": 3}


def _witness_z(kind, h_alpha, veto, total_runs, reps, rng, P):
  clean, burst = _run_states(h_alpha, P["spurious"], P["flux"], P["channel"], P["corr"], P["t_m"], P["dscale"])
  rho, kept = _ensemble(clean, burst, P["p_hit"], P["eta"], P["f_false"], veto)
  n = max(2, int(round(total_runs * kept)) // _SETTINGS[kind])
  if kind == "fidelity":
    _, coef, bound, _ = _target(P["t_m"])
    return _simulate(rho, coef, bound, n, P["eps"], reps, rng)[1]
  trace, chsh = _witness_plans(P["t_m"])
  return _simulate_plan(rho, trace if kind == "trace" else chsh, n, P["eps"], reps, rng)[1]


def _comparison_self_check():
  rng = np.random.default_rng(3)
  for t_m in (3.0, 4.5):
    trace, chsh = _witness_plans(t_m)
    proj = _target(t_m)[0]
    assert abs(_plan_expectation(proj, chsh) - chsh["ideal"]) < 1e-9, "CHSH settings miss 2*sqrt(s1^2+s2^2)"
    assert abs(_plan_expectation(proj, trace) - trace["ideal"]) < 1e-9, "trace settings miss ||T||_1"
    worst_s = worst_w = -9.0
    for _ in range(2000):  # separable = convex mixtures of product pure states
      rho = np.zeros((4, 4), dtype=complex)
      for wgt in rng.dirichlet(np.ones(3)):
        a, b = rng.normal(size=(2, 2)) + 1j * rng.normal(size=(2, 2))
        v = kron((a / np.linalg.norm(a))[:, None], (b / np.linalg.norm(b))[:, None])
        rho += wgt * (v @ v.conj().T)
      worst_s = max(worst_s, _plan_expectation(rho, chsh))
      worst_w = max(worst_w, _plan_expectation(rho, trace))
    assert worst_s <= 2 + 1e-9 and worst_w <= 1 + 1e-9, (worst_s, worst_w)
  P = dict(spurious=0.0, flux=0.35, channel="relaxation", corr=1.0, t_m=3.0,
           p_hit=0.0, eta=0.9, f_false=0.05, eps=0.0, dscale=1.0)
  for kind in ("chsh", "trace"):
    plan = _witness_plans(3.0)[0 if kind == "trace" else 1]
    clean = _run_states(1.0, 0.0, 0.35, "relaxation", 1.0, 3.0, 1.0)[0]
    val = np.mean(_simulate_plan(clean, plan, 4000, 0.0, 200, rng)[0])
    assert abs(val - _plan_expectation(clean, plan)) < 0.02, f"{kind} estimator biased"
  for kind in WITNESSES:
    z0 = _witness_z(kind, 0.0, False, 9000, 300, rng, P)
    assert np.mean(z0 > 3.0) < 0.01, f"{kind}: false alarms under classical alpha=0"
  print("Comparison self-checks passed: settings reach ideal values, separable states never exceed "
        "the bounds, estimators unbiased, no false alarms at alpha=0.")


_comparison_self_check()


def compare_explorer(
    alpha_true=1.0,
    t_meas=3.0,
    burst_flux=0.35,
    burst_corr=1.0,
    p_hit=0.30,
    use_veto=True,
    veto_eff=0.90,
    false_veto=0.05,
    readout_err=0.02,
    spurious_coupling=0.0,
    dephase_scale=1.0,
    z_threshold=3.0,
    total_runs=900,
):
  P = dict(spurious=spurious_coupling, flux=burst_flux, channel="relaxation",
           corr=burst_corr, t_m=t_meas, p_hit=p_hit, eta=veto_eff,
           f_false=false_veto, eps=readout_err, dscale=dephase_scale)
  rng = np.random.default_rng(11)
  trace, chsh = _witness_plans(t_meas)
  bound_f = _target(t_meas)[2]
  style = {
      "fidelity": ("#2980b9", f"Fidelity, 9 settings (ideal F-B={1 - bound_f:.2f})"),
      "chsh": ("#c0392b", f"CHSH, 4 settings (ideal S={chsh['ideal']:.2f}, bound 2)"),
      "trace": ("#27ae60", f"Trace-norm, 3 settings (ideal W={trace['ideal']:.2f}, bound 1)"),
  }
  Ns = [30, 100, 300, 1000, 3000, 10000, 30000]
  fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 4.6), dpi=110)
  for k in WITNESSES:
    col, lab = style[k]
    pw = [np.mean(_witness_z(k, alpha_true, use_veto, n, 300, rng, P) > z_threshold) for n in Ns]
    fa = [np.mean(_witness_z(k, 0.0, use_veto, n, 300, rng, P) > z_threshold) for n in Ns]
    ax1.plot(Ns, pw, "-", marker="o", color=col, lw=2, label=lab)
    ax1.plot(Ns, fa, "--", marker="x", color=col, lw=1.4, alpha=0.8)
    ps = np.linspace(0, 1, 11)
    pp = [np.mean(_witness_z(k, alpha_true, use_veto, total_runs, 300, rng, dict(P, p_hit=p)) > z_threshold)
          for p in ps]
    ax2.plot(ps, pp, "-", marker="o", color=col, lw=2, label=lab)
  ax1.set_xscale("log")
  ax1.set_ylim(-0.03, 1.03)
  ax1.set_xlabel("TOTAL raw runs (split evenly over each test's settings)")
  ax1.set_ylabel(f"P(claim 'entangled' | z > {z_threshold:g})")
  ax1.set_title("SIMULATED: power (solid) / false alarms at alpha=0 (dashed)", fontweight="bold")
  ax1.grid(alpha=0.3)
  ax1.legend(loc="lower right", fontsize=7.5)
  ax2.set_ylim(-0.03, 1.03)
  ax2.axhline(0.9, color="k", ls=":", lw=1)
  ax2.set_xlabel("P(burst hits a run)")
  ax2.set_ylabel("Power")
  ax2.set_title(f"Power vs burst rate at {total_runs} total runs, veto {'on' if use_veto else 'off'}",
                fontweight="bold")
  ax2.grid(alpha=0.3)
  ax2.legend(loc="lower left", fontsize=7.5)
  plt.tight_layout()
  plt.show()


ui3 = widgets.interactive(
    compare_explorer,
    alpha_true=widgets.FloatSlider(value=1.0, min=0.2, max=1.0, step=0.1,
        description="True alpha under H1:", style=_style, layout=_lay, continuous_update=False),
    t_meas=widgets.FloatSlider(value=3.0, min=1.0, max=8.0, step=0.25,
        description="Measurement time:", style=_style, layout=_lay, continuous_update=False),
    burst_flux=widgets.FloatSlider(value=0.35, min=0.0, max=0.6, step=0.05,
        description="Burst strength:", style=_style, layout=_lay, continuous_update=False),
    burst_corr=widgets.FloatSlider(value=1.0, min=0.0, max=1.0, step=0.1,
        description="Burst correlation c:", style=_style, layout=_lay, continuous_update=False),
    p_hit=widgets.FloatSlider(value=0.30, min=0.0, max=1.0, step=0.05,
        description="P(burst hits a run):", style=_style, layout=_lay, continuous_update=False),
    use_veto=widgets.Checkbox(value=True, description="Apply muon veto"),
    veto_eff=widgets.FloatSlider(value=0.90, min=0.0, max=1.0, step=0.05,
        description="Muon-veto efficiency:", style=_style, layout=_lay, continuous_update=False),
    false_veto=widgets.FloatSlider(value=0.05, min=0.0, max=0.5, step=0.01,
        description="False-veto rate:", style=_style, layout=_lay, continuous_update=False),
    readout_err=widgets.FloatSlider(value=0.02, min=0.0, max=0.15, step=0.01,
        description="Readout flip prob (uncorrected):", style=_style, layout=_lay, continuous_update=False),
    spurious_coupling=widgets.FloatSlider(value=0.0, min=0.0, max=1.0, step=0.05,
        description="Spurious non-gravity ZZ coupling (fraction of G):", style=_style, layout=_lay, continuous_update=False),
    dephase_scale=widgets.FloatSlider(value=1.0, min=0.0, max=1.0, step=0.1,
        description="Classical-gravity dephasing scale:", style=_style, layout=_lay, continuous_update=False),
    z_threshold=widgets.FloatSlider(value=3.0, min=1.0, max=6.0, step=0.5,
        description="Decision threshold z:", style=_style, layout=_lay, continuous_update=False),
    total_runs=widgets.IntSlider(value=900, min=90, max=30000, step=90,
        description="Total runs for right panel:", style=_style, layout=_lay, continuous_update=False),
)
display(ui3)
