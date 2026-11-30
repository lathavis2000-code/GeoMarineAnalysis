"""All plotting (matplotlib only here). Every figure carries the research-simulation / unverified-parameter label."""
import os
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .params import footer, LIMITATIONS


def _stamp(fig, extra=""):
    """Every figure carries the label AND the limitations line (fix D10: 1b and scale-check figures lacked it)."""
    fig.text(0.5, 0.012, footer(extra), ha="center", va="bottom", fontsize=7, color="#a00000")
    fig.text(0.5, 0.0, LIMITATIONS, ha="center", va="top", fontsize=5.5, color="#a00000")


def _save(fig, path, extra=""):
    _stamp(fig, extra)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_stage1(res, grid, target, path, enz=None, i0=None, j0=None):
    fig, ax = plt.subplots(2, 3, figsize=(14, 8))
    ext = [0, grid.Lx, 0, grid.Ly]
    im = ax[0, 0].imshow(res.s, origin="lower", extent=ext, vmin=0, vmax=1, cmap="viridis")
    ax[0, 0].set_title("design s(x,y) (0 = tight mesh, 1 = open)")
    fig.colorbar(im, ax=ax[0, 0])
    E = np.maximum(res.E, 1e-12)
    im = ax[0, 1].imshow(np.log10(E), origin="lower", extent=ext, cmap="magma")
    ax[0, 1].set_title("log10 enzyme E (a.u.)")
    fig.colorbar(im, ax=ax[0, 1])
    ax[0, 1].plot(grid.xc[grid.Nx // 2], grid.yc[grid.Ny // 2], "c+")
    xs = grid.xc[grid.Nx // 2]
    ys = grid.yc[grid.Ny // 2]
    ax[0, 1].plot([xs, xs + res.reach["Rx"]], [ys, ys], "c-", lw=2, label=f"Rx={res.reach['Rx']:.1f} (target {target.Rx_um:.1f})")
    ax[0, 1].plot([xs, xs], [ys, ys + res.reach["Ry"]], "w-", lw=2, label=f"Ry={res.reach['Ry']:.1f} (target {target.Ry_um:.1f})")
    ax[0, 1].legend(fontsize=7, loc="upper right")
    ax[0, 1].set_xlabel("x (um)")
    ax[0, 1].set_ylabel("y (um)")
    i0, j0 = grid.Nx // 2, grid.Ny // 2
    Ef = res.E
    ax[0, 2].semilogy(grid.xc[i0:] - grid.xc[i0], Ef[j0, i0:], label="+x ray")
    ax[0, 2].semilogy(grid.yc[j0:] - grid.yc[j0], Ef[j0:, i0], label="+y ray")
    ax[0, 2].axhline(res.reach["tau"], color="k", ls="--", label="threshold")
    ax[0, 2].axvline(target.Rx_um, color="C0", ls=":")
    ax[0, 2].axvline(target.Ry_um, color="C1", ls=":")
    ax[0, 2].set_xlabel("distance from source (um)")
    ax[0, 2].set_ylabel("E (a.u.)")
    ax[0, 2].set_title("profiles; dotted = targets")
    ax[0, 2].legend(fontsize=7)
    ax[1, 0].plot(res.J_hist, "o-")
    ax[1, 0].set_yscale("log")
    ax[1, 0].set_xlabel("beta stage")
    ax[1, 0].set_title("final J per beta continuation (best seed)")
    errs = [r["err"] for r in res.all_seed_J]
    ax[1, 1].bar([str(r["seed"]) for r in res.all_seed_J], errs)
    ax[1, 1].axhline(0.05, color="r", ls="--", label="5% criterion")
    ax[1, 1].axhline(res.baseline["err"], color="gray", ls=":", label=f"best uniform s={res.baseline['s']:.2f}")
    ax[1, 1].set_ylabel("max relative reach error")
    ax[1, 1].set_xlabel("seed")
    ax[1, 1].legend(fontsize=7)
    ax[1, 1].set_title("all seeds vs uniform baseline")
    ax[1, 2].axis("off")
    txt = (f"cap_ok = {res.cap_ok}\nfeasible = {res.feasible}\n"
           f"p_max = {res.meta.get('p_max_um', float('nan')):.3f} um (cap {res.meta.get('pore_cap_um', float('nan')):.3f} um <= d_squeeze {res.meta.get('d_squeeze_um', float('nan')):.2f} - margin)\n"
           f"best-uniform error = {res.baseline['err']:.3f}\n"
           f"grid {grid.Nx}x{grid.Ny}, h = {grid.h:g} um\n\n" + LIMITATIONS)
    ax[1, 2].text(0, 1, txt, va="top", fontsize=7, wrap=True)
    fig.suptitle("Stage 1: enzyme reach design (anisotropic target), steady diffusion-decay model", fontsize=11)
    fig.tight_layout(rect=[0, 0.03, 1, 0.97])
    return _save(fig, path)


def plot_tradeoff(res, slices, stats, fc, rho, path_prefix, empty):
    paths = []
    title_extra = "EMPTY WINDOW (negative result)" if empty else f"window fraction {stats['window_fraction']:.4f}"
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.8))
    for a, (name, sl, xl, yl) in zip(ax, slices):
        pr = np.ma.masked_invalid(sl["prob"].T)
        im = a.pcolormesh(sl["xe"], sl["ye"], pr, cmap="viridis", vmin=0, vmax=max(0.05, np.nanmax(sl["prob"]) if np.any(np.isfinite(sl["prob"])) else 0.05))
        fig.colorbar(im, ax=a, label="P(in window) per bin")
        a.set_xlabel(xl)
        a.set_ylabel(yl)
        a.set_title(f"{name} (counts/bin {int(sl['count'].min())}-{int(sl['count'].max())})", fontsize=9)
    fig.suptitle(f"Stage 1b: fraction of the swept (unverified) parameter box passing all screening criteria: {title_extra}\n"
                 "this is NOT a statement that any scaffold is workable", fontsize=10)
    fig.tight_layout(rect=[0, 0.04, 1, 0.94])
    paths.append(_save(fig, path_prefix + "_window_slices.png"))
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    ks = list(fc["counts"])
    ax[0].bar([k.replace("fail_", "") for k in ks], [fc["counts"][k] for k in ks], color="C3", label="fails (any)")
    ax[0].bar([k.replace("fail_", "") for k in ks], [fc["sole_failure_counts"][k] for k in ks], color="k", width=0.4, label="sole failure")
    ax[0].set_title(f"constraint failures (n={fc['n']}); binding: {fc['binding_constraint']}", fontsize=9)
    ax[0].legend(fontsize=7)
    names = list(rho)
    vals = [rho[k] for k in names]
    o = np.argsort(np.abs(vals))
    ax[1].barh([names[i] for i in o], [vals[i] for i in o])
    ax[1].set_xlabel("Spearman rho vs composite min-score")
    ax[1].tick_params(axis="y", labelsize=7)
    ax[1].set_title("rank correlation with composite min-score\n(dominated by the binding constraint; not a global sensitivity)", fontsize=8)
    fig.suptitle(f"Stage 1b screening-criterion failure counts and rank correlations: {title_extra}", fontsize=10)
    fig.tight_layout(rect=[0, 0.04, 1, 0.94])
    paths.append(_save(fig, path_prefix + "_failures_sensitivity.png"))
    return paths


def plot_stage2(loc, prob, pareto_pts, path, verdict=None):
    fig, ax = plt.subplots(2, 3, figsize=(16, 8.5))
    g = prob.grid
    ext = [0, g.Lx, 0, g.Ly]
    im = ax[0, 0].imshow(loc.c, origin="lower", extent=ext, cmap="coolwarm")
    ax[0, 0].set_title(f"c_hat = G/G_ref (kappa={prob.bounds['kappa']:g})", fontsize=9)
    fig.colorbar(im, ax=ax[0, 0])
    u = loc.U[:, prob.j].reshape(g.Ny, g.Nx)
    im = ax[0, 1].imshow(u ** 2, origin="lower", extent=ext, cmap="magma")
    ax[0, 1].set_title(f"mode {prob.j + 1} energy, IPR={loc.ipr:.2f} (uniform 2.25)", fontsize=9)
    fig.colorbar(im, ax=ax[0, 1])
    b = loc.baselines
    nb = len(b["random_smooth"]["ipr"])
    ax[0, 2].hist(b["random_smooth"]["ipr"], bins=10, alpha=0.6, label=f"random smooth ({nb})")
    ax[0, 2].hist(b["random_blocks"]["ipr"], bins=10, alpha=0.6, label=f"random blocks ({len(b['random_blocks']['ipr'])})")
    ax[0, 2].axvline(loc.ipr, color="r", label="optimised")
    ax[0, 2].axvline(max(np.max(b["random_smooth"]["ipr"]), np.max(b["random_blocks"]["ipr"])), color="C1", ls="-.",
                     label="best random baseline")
    ax[0, 2].axvline(6.0, color="k", ls="--", label="threshold 6")
    ax[0, 2].axvline(2.25, color="gray", ls=":", label="uniform 2.25")
    ax[0, 2].set_xlabel("IPR of target mode")
    ax[0, 2].legend(fontsize=7)
    ax[0, 2].set_title("optimised vs random-disorder baselines")
    if pareto_pts:
        ax[1, 0].semilogx([max(p["max_eig_err"], 1e-6) for p in pareto_pts], [p["ipr"] for p in pareto_pts], "o-")
        for p in pareto_pts:
            ax[1, 0].annotate(f"{p['alpha']:.0e}", (max(p["max_eig_err"], 1e-6), p["ipr"]), fontsize=6)
        ax[1, 0].axvline(0.01, color="r", ls="--", label="1% eigenvalue tolerance")
        ax[1, 0].axhline(6.0, color="k", ls="--", label="IPR 6")
        ax[1, 0].legend(fontsize=7)
    ax[1, 0].set_xlabel("max relative eigenvalue error (first 3 modes)")
    ax[1, 0].set_ylabel("IPR")
    ax[1, 0].set_title("trade-off (labels: alpha)")
    sd = loc.meta["all_seeds"]
    ax[1, 1].bar([str(s["seed"]) for s in sd], [s["ipr"] for s in sd])
    ax[1, 1].set_title("IPR per seed (all reported)")
    ax[1, 1].set_xlabel("seed")
    ax[1, 2].axis("off")
    v = verdict or loc.meta["verdict"]
    keys = [k for k in v if k != "random_baseline_caveat"]
    txt = "\n".join(f"{k}: {v[k]}" for k in keys)
    if "random_baseline_caveat" in v:
        txt += "\n\nCAVEAT (random baselines): " + textwrap.fill(v["random_baseline_caveat"], 70)
        if not v.get("beats_all_random_baselines", True):
            txt += "\nRESULT: optimised IPR does NOT exceed every random baseline -> localisation claim NOT made."
    txt += "\n\n" + textwrap.fill(LIMITATIONS, 70)
    ax[1, 2].text(0, 1, txt, va="top", fontsize=6)
    fig.suptitle("Stage 2: spectral localisation of the lowest mode (nondimensional scalar anti-plane model)", fontsize=11)
    fig.tight_layout(rect=[0, 0.03, 1, 0.97])
    return _save(fig, path)


def plot_scale(tab, path, extra=""):
    G = tab["G_Pa"][:, 0] / 1e3
    L = tab["L_m"][0] * 1e3
    fig, ax = plt.subplots(1, 2, figsize=(14, 4.6))
    f = tab["f11_Hz"]
    im = ax[0].imshow(np.log10(f), origin="lower", cmap="viridis")
    for i in range(f.shape[0]):
        for j in range(f.shape[1]):
            ax[0].text(j, i, f"{f[i, j]:.3g} Hz\n{tab['band'][i, j]}\nKV:{'over' if tab['overdamped_kv'][i, j] else 'under'} "
                       f"tan:{'over' if tab['overdamped_tan'][i, j] else 'under'}", ha="center", va="center", fontsize=6, color="w")
    ax[0].set_xticks(range(len(L)))
    ax[0].set_xticklabels([f"{x:g}" for x in L])
    ax[0].set_yticks(range(len(G)))
    ax[0].set_yticklabels([f"{x:g}" for x in G])
    ax[0].set_xlabel("gel size L (mm)")
    ax[0].set_ylabel("shear modulus G (kPa)")
    ax[0].set_title("lowest mode f_11 (log10 Hz); KV = Kelvin-Voigt, tan = constant loss tangent", fontsize=8)
    fig.colorbar(im, ax=ax[0], label="log10 f (Hz)")
    Ls = np.logspace(-4.5, -0.5, 100)
    for Gk in (1e3, 1e4, 1e5):
        ax[1].loglog(Ls * 1e3, np.sqrt(Gk / tab["params"]["rho"]) / (np.sqrt(2) * Ls), label=f"G={Gk / 1e3:g} kPa")
    ax[1].axhspan(0.1, 100, color="C2", alpha=0.2, label="0.1-100 Hz (framing assumption)")
    ax[1].axhspan(8e4, 6.7e5, color="C3", alpha=0.2, label="80 kHz-0.67 MHz (oncotripsy, in vitro/theory)")
    ax[1].set_xlabel("L (mm)")
    ax[1].set_ylabel("f_11 (Hz)")
    ax[1].legend(fontsize=7)
    ax[1].set_title("which sizes reach which band (square Dirichlet gel)", fontsize=9)
    fig.suptitle("Scale check: eigenfrequency of the lowest mode; damping depends on unverified eta / tan_delta", fontsize=10)
    fig.tight_layout(rect=[0, 0.04, 1, 0.93])
    return _save(fig, path, extra)


def plot_stage3(deg, deg_off, grid, d_squeeze, path, sens=None):
    fig, ax = plt.subplots(2, 3, figsize=(14, 8))
    ext = [0, grid.Lx, 0, grid.Ly]
    for a, k in zip(ax[0, :2], (len(deg.t) // 4, len(deg.t) - 1)):
        im = a.imshow(deg.X[k], origin="lower", extent=ext, vmin=0, vmax=1, cmap="viridis")
        a.set_title(f"crosslink X at t={deg.t[k]:.3g} s")
        fig.colorbar(im, ax=a)
    ax[0, 2].plot(deg.t, deg.p, label="feedback on")
    ax[0, 2].plot(deg_off.t, deg_off.p, "--", label="feedback off (frozen D)")
    ax[0, 2].axhline(d_squeeze, color="r", ls=":", label="squeeze threshold (unverified)")
    ax[0, 2].set_xlabel("t (s)")
    ax[0, 2].set_ylabel("max pore size (um)")
    ax[0, 2].legend(fontsize=7)
    ax[0, 2].set_title("pore growth; " + deg.breach_msg, fontsize=8)
    ax[1, 0].plot(deg.t, deg.reach[:, 0], label="Rx on")
    ax[1, 0].plot(deg.t, deg.reach[:, 1], label="Ry on")
    ax[1, 0].plot(deg_off.t, deg_off.reach[:, 0], "--", label="Rx off")
    ax[1, 0].plot(deg_off.t, deg_off.reach[:, 1], "--", label="Ry off")
    ax[1, 0].set_xlabel("t (s)")
    ax[1, 0].set_ylabel("reach (um)")
    ax[1, 0].legend(fontsize=7)
    ax[1, 0].set_title("enzyme reach R(t): positive feedback")
    if len(deg.lam_hist):
        for k in range(min(3, deg.lam_hist.shape[1])):
            ax[1, 1].semilogy(deg.t_eig, deg.lam_hist[:, k] / deg.lam_hist[0, k], label=f"lam_{k + 1}/lam_{k + 1}(0)")
        ax[1, 1].set_xlabel("t (s)")
        ax[1, 1].legend(fontsize=7)
        ax[1, 1].set_title("eigenvalue drift")
        ax2 = ax[1, 1].twinx()
        ax2.plot(deg.t_eig, deg.ipr_hist, "k:", label="IPR mode 1")
        ax2.set_ylabel("IPR (mode 1)")
    ax[1, 2].axis("off")
    txt = f"breach: {deg.breach_msg}\nrefactorisations: {deg.meta['refactorisations']}\n"
    if sens:
        def _row(r):
            tb = "no breach within t_end" if not np.isfinite(r["t_breach"]) else f"{r['t_breach']:.4g} s"
            if "params" in r:
                return f"{r['name']} (k_cat={r['params']['k']:g}, K_bind={r['params']['K']:g}, S={r['params']['S']:g}): {tb}"
            return f"{r['name']}={r['value']:g}: {tb}"
        txt += "\nsensitivity of t_breach:\n" + "\n".join(_row(r) for r in sens)
    txt += "\n\n" + LIMITATIONS
    ax[1, 2].text(0, 1, txt, va="top", fontsize=6.5)
    fig.suptitle("Stage 3: enzyme-driven degradation of a static design", fontsize=11)
    fig.tight_layout(rect=[0, 0.03, 1, 0.97])
    return _save(fig, path)
