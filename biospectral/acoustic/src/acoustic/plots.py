"""Figures. Every figure carries the label and the limitations line."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from . import LABEL, LIMITATIONS, forced  # noqa: E402

COL = dict(uniform="#222222", designed="#c0392b", random="#2c6fbb", blocks="#2a9d8f", shuffled="#e09f3e", island="#8e44ad", search="#16a085")


def _save(fig, path):
    fig.text(0.5, 0.012, LABEL, ha="center", va="bottom", fontsize=8, color="#a00000", weight="bold")
    fig.text(0.5, 0.0, LIMITATIONS, ha="center", va="top", fontsize=5.5, color="#a00000")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=120, bbox_inches="tight")
    plt.close(fig)
    return path


def _stack(res, kinds, eta):
    return np.array([res["spectra"][k][eta]["TL"] for k, kd in res["items"] if kd in kinds and eta in res["spectra"][k]])


def tl_curves(res, etas, path):
    om = res["omegas"]
    fig, ax = plt.subplots(1, len(etas), figsize=(5 * len(etas), 4.2), sharey=True)
    for a, eta in zip(np.atleast_1d(ax), etas):
        r = _stack(res, ("random_smooth", "random_blocks"), eta)
        a.fill_between(om, np.percentile(r, 10, axis=0), np.percentile(r, 90, axis=0), color=COL["random"], alpha=0.25,
                       label=f"random disorder 10-90% (n={len(r)})")
        a.plot(om, np.median(r, axis=0), color=COL["random"], lw=1.2, label="random median")
        isl = _stack(res, ("island_null",), eta)
        if len(isl):
            a.fill_between(om, np.percentile(isl, 10, axis=0), np.percentile(isl, 90, axis=0), color=COL["island"], alpha=0.25,
                           label=f"equal-volume soft islands 10-90% (n={len(isl)})")
        ds = _stack(res, tuple(k for k in {kd for _, kd in res["items"]} if k.startswith("dsearch")), eta)
        if len(ds):
            a.plot(om, ds.max(axis=0), color=COL["search"], lw=0.6, alpha=0.7, label="direct search (all designs), upper envelope")
        d = _stack(res, ("optimised",), eta)
        for i, y in enumerate(d):
            a.plot(om, y, color=COL["designed"], lw=0.7, alpha=0.8, label="optimised (each seed)" if i == 0 else None)
        u = res["spectra"]["uniform_c1"][eta]["TL"]
        a.plot(om, u, color=COL["uniform"], lw=1.6, label="damped uniform c=1")
        for w in res["uniform_eigenfreqs"]:
            a.axvline(w, color="grey", lw=0.5, ls=":")
        a.set_title(f"eta = {eta:g}")
        a.set_xlabel("omega (nondimensional)")
        a.grid(alpha=0.25)
    np.atleast_1d(ax)[0].set_ylabel("transmission loss TL (dB)")
    np.atleast_1d(ax)[0].legend(fontsize=6.5, loc="upper left")
    fig.suptitle(f"TL(omega), kappa = {res['kappa']:g} (dotted: lowest six uniform-panel eigenfrequencies)", fontsize=10)
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    return _save(fig, path)


def distributions(res, etas, path):
    fig, ax = plt.subplots(2, len(etas), figsize=(5 * len(etas), 7.4))
    rows = res["rows"]
    for c, eta in enumerate(etas):
        for r, (metric, lab) in enumerate((("TL_mean_dB", "band-averaged TL (dB)"),
                                           ("gamma_mean", "decay rate of |p| across panel (1/length)"))):
            a = ax[r, c]
            sel = lambda kd: np.array([x[metric] for x in rows if x["eta"] == eta and x["kind"] == kd])
            rs, rb, sh = sel("random_smooth"), sel("random_blocks"), sel("shuffled")
            allv = np.r_[rs, rb, sel("optimised"), sel("uniform")]
            bins = np.linspace(allv.min(), allv.max(), 24)
            a.hist(rs, bins, color=COL["random"], alpha=0.55, label=f"random smooth (n={len(rs)})")
            a.hist(rb, bins, color=COL["blocks"], alpha=0.55, label=f"random blocks (n={len(rb)})")
            if len(sh):
                a.hist(sh, bins, histtype="step", color=COL["shuffled"], lw=1.5, label="shuffled optimised (control)")
            for i, v in enumerate(sel("optimised")):
                a.axvline(v, color=COL["designed"], lw=1.2, label="optimised (each seed)" if i == 0 else None)
            a.axvline(sel("uniform")[0], color=COL["uniform"], lw=2, ls="--", label="damped uniform c=1")
            a.set_xlabel(lab)
            a.set_title(f"eta = {eta:g}", fontsize=9)
            if r == 0 and c == 0:
                a.legend(fontsize=6.5)
    fig.suptitle(f"Distributions, kappa = {res['kappa']:g}: designed vs equal-volume random vs damped uniform", fontsize=10)
    fig.tight_layout(rect=(0, 0.04, 1, 0.96))
    return _save(fig, path)


def fair_nulls(res, etas, path):
    """Band-mean TL of every design class (strip plot): the optimised design against the fair nulls and direct search."""
    rows = res["rows"]
    classes = [("random_smooth", "smooth\nrandom"), ("random_blocks", "block\nrandom"), ("island_null", "equal-volume\nsoft islands"),
               ("translated_null", "optimised,\ntranslated"), ("dsearch60", "direct search\n(B=60)"),
               ("dsearch300", "direct search\n(B=300)"), ("optimised", "optimised\n(eig/IPR)")]
    present = {r["kind"] for r in rows}
    classes = [(k, lab) for k, lab in classes if k in present or k.startswith("dsearch") and any(p.startswith("dsearch") for p in present)]
    dkinds = sorted(p for p in present if p.startswith("dsearch"))
    if len(dkinds) == 2:
        classes = [(dkinds[0] if k == "dsearch60" else dkinds[1] if k == "dsearch300" else k,
                    lab.replace("60", dkinds[0][7:]).replace("300", dkinds[1][7:]) if k.startswith("dsearch") else lab) for k, lab in classes]
    fig, ax = plt.subplots(1, len(etas), figsize=(5.2 * len(etas), 4.6), sharey=False)
    for a, eta in zip(np.atleast_1d(ax), etas):
        for i, (kd, lab) in enumerate(classes):
            v = np.array([x["TL_mean_dB"] for x in rows if x["eta"] == eta and x["kind"] == kd])
            if not len(v):
                continue
            jit = np.random.default_rng(i).uniform(-0.18, 0.18, len(v))
            col = COL["designed"] if kd == "optimised" else COL["island"] if "island" in kd or "translated" in kd else (
                COL["search"] if kd.startswith("dsearch") else COL["random"])
            a.scatter(i + jit, v, s=14, color=col, alpha=0.75)
            a.hlines(np.median(v), i - 0.3, i + 0.3, color="k", lw=1.5)
        u = [x["TL_mean_dB"] for x in rows if x["eta"] == eta and x["kind"] == "uniform"]
        a.axhline(u[0], color=COL["uniform"], ls="--", lw=1, label="damped uniform c=1")
        d = [x["TL_mean_dB"] for x in rows if x["eta"] == eta and x["kind"] == "optimised"]
        a.axhline(np.median(d), color=COL["designed"], lw=0.8, ls=":", label="optimised median")
        a.set_xticks(range(len(classes)))
        a.set_xticklabels([lab for _, lab in classes], fontsize=6.5)
        a.set_title(f"eta = {eta:g}", fontsize=9)
        a.set_ylabel("band-averaged TL (dB)")
        a.grid(alpha=0.25)
        if eta == etas[0]:
            a.legend(fontsize=6.5, loc="upper left")
    fig.suptitle(f"Fair nulls and direct search, kappa = {res['kappa']:g} (black bar = median; direct search selected on eta = 0.05)",
                 fontsize=10)
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    return _save(fig, path)


def ipr_scatter(results, etas, path):
    fig, ax = plt.subplots(len(results), len(etas), figsize=(4.6 * len(etas), 3.8 * len(results)), squeeze=False)
    for r, res in enumerate(results):
        for c, eta in enumerate(etas):
            a = ax[r, c]
            for kd, col in (("random_smooth", COL["random"]), ("random_blocks", COL["blocks"]), ("optimised", COL["designed"]),
                            ("alpha_family", "#8e44ad")):
                pts = [(x["ipr1"], x["TL_mean_dB"]) for x in res["rows"] if x["eta"] == eta and x["kind"] == kd]
                if pts:
                    a.scatter(*zip(*pts), s=16, color=col, label=kd, alpha=0.8)
            st = res["stats"][f"{eta:g}"]
            cor = st["ipr_vs_TL_random"]
            txt = f"kappa={res['kappa']:g}, eta={eta:g}: rho(random)={cor['rho']:.2f} (p={cor['p']:.2g})"
            if "ipr_vs_TL_alpha_family" in st:
                f = st["ipr_vs_TL_alpha_family"]
                txt += f"; rho(alpha family)={f['rho']:.2f} (p={f['p']:.2g})"
            a.set_title(txt, fontsize=7)
            a.set_xlabel("IPR of lowest Dirichlet mode")
            a.set_ylabel("band-averaged TL (dB)")
            a.grid(alpha=0.25)
            if r == 0 and c == 0:
                a.legend(fontsize=7)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return _save(fig, path)


def field_maps(res, N, omega_idx, eta, path):
    """|p| maps (panel region) at one frequency for uniform and the best designed sample."""
    om = res["omegas"][omega_idx]
    names = ["uniform_c1"] + [k for k, kd in res["items"] if kd == "optimised"][:1] + [k for k, kd in res["items"]
                                                                                       if kd == "random_smooth"][:1]
    fig, ax = plt.subplots(1, len(names), figsize=(4.3 * len(names), 3.6))
    for a, k in zip(ax, names):
        c = res["designs"][k]
        geo = forced.make_geometry(1.0 / N, c.shape[0], c.shape[1])
        C = forced.full_c(c, geo)
        p = forced.solve(C, geo, om, eta)
        im = a.imshow(np.abs(p).T, origin="lower", extent=[0, geo.Nxt * geo.h, 0, geo.Ly], cmap="magma", aspect="equal")
        a.axvline(geo.i_panel0 * geo.h, color="w", lw=0.6)
        a.axvline((geo.i_panel0 + geo.n_panel) * geo.h, color="w", lw=0.6)
        a.set_title(f"|p|, {k}, omega={om:.2f}, eta={eta:g}", fontsize=8)
        fig.colorbar(im, ax=a, shrink=0.8)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return _save(fig, path)


def verification(ver, path):
    fig, ax = plt.subplots(1, 3, figsize=(14, 4))
    rows = ver["pml_reflection"]
    for mode, col in ((0, "#222"), (1, "#c0392b"), (2, "#2c6fbb")):
        r = [x for x in rows if x["mode"] == mode and x["side"] == "right"]
        if r:
            ax[0].semilogy([x["omega"] for x in r], [x["R_power"] for x in r], "o-", color=col, label=f"mode n={mode}")
    ax[0].set_xlabel("omega")
    ax[0].set_ylabel("PML power reflection |R|^2")
    ax[0].set_title("PML reflection test (right; left identical)", fontsize=9)
    ax[0].legend(fontsize=7)
    for cv in ver["convergence"]:
        ax[1].loglog([1.0 / n for n in cv["N"]], cv["rms_dB"], "o-", label=f"{cv['kind']}, eta={cv['eta']:g}")
    h = np.array([1.0 / n for n in ver["convergence"][0]["N"]])
    ax[1].loglog(h, ver["convergence"][0]["rms_dB"][0] * (h / h[0]) ** 2, "k:", label="slope 2")
    ax[1].set_xlabel("h")
    ax[1].set_ylabel("RMS |TL - analytic| (dB)")
    ax[1].set_title("convergence vs transfer-matrix slab", fontsize=9)
    ax[1].legend(fontsize=7)
    om = np.linspace(3.0, 8.0, 80)
    from . import tm1d
    h_ = 1 / 64
    npn = int(round(1.25 / h_))
    geo = forced.make_geometry(h_, 3, npn)
    fp = forced.ForcedProblem(geo, om)
    n1 = npn // 2
    cprof = np.r_[np.full(n1, 3.0), np.full(npn - n1, 0.5)]
    eta = 0.05
    sp = fp.spectrum(np.tile(cprof, (3, 1)), eta, with_profile=False)
    ana = [-10 * np.log10(abs(tm1d.slab_RT(w, [(3.0, tm1d.loss_mass(eta), n1 * h_), (0.5, tm1d.loss_mass(eta), (npn - n1) * h_)])[1]) ** 2)
           for w in om]
    ax[2].plot(om, ana, "k-", lw=2, label="transfer matrix")
    ax[2].plot(om, sp["TL"], "r--", label="FV solver N=64")
    ax[2].set_xlabel("omega")
    ax[2].set_ylabel("TL (dB)")
    ax[2].set_title("two-layer slab, eta=0.05", fontsize=9)
    ax[2].legend(fontsize=7)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    return _save(fig, path)
