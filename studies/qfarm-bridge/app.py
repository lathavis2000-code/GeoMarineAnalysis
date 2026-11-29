"""Streamlit UI.  All physics lives in physics.py (tested); all seminar content in knowledge_graph.py."""
import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

import pdh as H
import physics as P
from knowledge_graph import GRAPH

st.set_page_config(page_title="Q-FARM Cross-Seminar Sandbox", layout="wide")
st.title("Q-FARM Cross-Seminar Hypothesis & Simulation Engine")
st.markdown(
    "Connecting formalisms across Stanford Q-FARM seminars and testing the connections in a "
    "**toy Gaussian model** (cross-checked against QuTiP in the test suite)."
)

tab_sim, tab_pdh, tab_graph = st.tabs(["Hypothesis Simulator", "Kollár PDH protocol", "Seminar Knowledge Graph"])

with tab_sim:
    st.subheader("Bridge Hypothesis: Kollár phase-robust readout × Jiang CV squeezed learning")
    st.warning(
        "**Unverified synthesis (app author's inference, not stated by either speaker).** "
        "Squeezed probes are fragile to LO phase drift because drift mixes anti-squeezed noise into the readout; "
        "a phase-robust multi-tone readout *might* preserve the advantage. "
        "The 'bridge' below is a **generic pilot-tone phase lock, not Kollár's PDH protocol** (see the PDH tab for "
        "that, and for why combining it with squeezing is harder than it looks), and this single-mode "
        "displacement model does not test Jiang's sample-complexity claim. "
        "For scale: the Jiang-group paper's own phase-noise examples are only 1–2° (about 0.02–0.035 rad), where it "
        "finds the effect small, and that noise acts on input-state phases rather than on an LO drift; this tab "
        "explores drifts up to 0.5 rad (about 29°)."
    )

    r1 = st.columns(4)
    squeeze_db = r1[0].slider("Probe squeezing (dB)", 0.0, 14.0, 9.5, 0.5)
    kappa = r1[1].slider("Cavity loss κ (η = e^-κ)", 0.0, 0.40, 0.05, 0.01)
    max_drift = r1[2].slider("Max LO phase drift σ_δφ (rad)", 0.05, 0.50, 0.35, 0.01)
    pilot_amp = r1[3].slider(
        "Pilot-tone amplitude β", 0.0, 20.0, 3.0, 0.5,
        help="Generic lock mechanism: a known-amplitude tone read through the same LO gives a noisy phase estimate. "
             "β=0 disables the lock. Cancellation is an output, not an input.",
    )
    r2 = st.columns(3)
    n_pilot = r2[0].number_input("Pilot averaging (tones per shot)", 1, 64, 1)
    alpha = r2[1].number_input("True signal displacement (α)", value=0.05, step=0.01, format="%.3f")
    n_mc = r2[2].select_slider("Monte-Carlo trials per point", [5_000, 20_000, 100_000], 20_000)

    sw = P.sweep(alpha, squeeze_db, kappa, max_drift, pilot_amp, int(n_pilot), n_mc=int(n_mc))
    xs = sw.drifts

    # Classical and squeezed tiles use the exact closed form (no sampling noise); the lock has no closed
    # form, so its tile is Monte Carlo (standard error shown in the help text) compared with exact classical.
    tile = {"classical": sw.analytic["classical"][-1], "squeezed": sw.analytic["squeezed"][-1],
            "bridge": sw.mse["bridge"][-1]}

    c1, c2, c3 = st.columns(3)
    c1.metric("Classical (at max drift)", f"{tile['classical']:.2e}", help="Exact closed form.")
    c2.metric("Squeezed + standard homodyne", f"{tile['squeezed']:.2e}",
              P.mse_change_text(tile["squeezed"], tile["classical"]), delta_color="inverse",
              help="Exact closed form.")
    c3.metric("Squeezed + pilot-tone lock", f"{tile['bridge']:.2e}",
              P.mse_change_text(tile["bridge"], tile["classical"]), delta_color="inverse",
              help=f"Monte Carlo (no closed form): ±{2 * sw.se['bridge'][-1]:.1e} (2 s.e.).")

    if sw.crossover is None:
        st.caption("Squeezing gives no advantage over a coherent probe at these parameters (loss too high or squeezing too low).")
    else:
        st.caption(f"Analytic crossover: squeezing stops beating a coherent probe at σ_δφ ≈ **{sw.crossover:.3f} rad** "
                   "(without a lock).")

    style = {"classical": ("k--", "1. Coherent probe + standard homodyne"),
             "squeezed": ("r-o", "2. Squeezed probe + standard homodyne"),
             "bridge": ("b-s", "3. Squeezed probe + generic pilot-tone lock")}
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for k, (fmt, label) in style.items():
        ax.semilogy(xs, sw.mse[k], fmt, ms=4, lw=1.8, label=label)
        ax.fill_between(xs, sw.mse[k] - 2 * sw.se[k], sw.mse[k] + 2 * sw.se[k], alpha=0.2, color=fmt[0])
    ax.axhline(sw.guess_zero, color="gray", ls=":", label="Always guess 0 (α²)")
    if sw.crossover is not None and sw.crossover <= max_drift:
        ax.axvline(sw.crossover, color="r", ls=":", alpha=0.5)
    ax.set_xlabel("LO phase drift σ_δφ (rad)")
    ax.set_ylabel("Per-shot estimator MSE [log]")
    ax.set_title(f"Displacement estimation (squeezing {squeeze_db:.1f} dB, κ = {kappa:.2f}); bands = ±2 s.e.")
    ax.grid(True, which="both", ls=":", alpha=0.6)
    ax.legend(fontsize=8)
    fig.tight_layout()
    st.pyplot(fig)

    with st.expander("MSE vs number of shots at max drift (sample scaling)"):
        errs = P.error_samples(alpha, squeeze_db, kappa, max_drift, pilot_amp, P.draw_noise(int(n_mc)), int(n_pilot))
        ns = np.unique(np.logspace(0, 5, 20).astype(int))
        fig2, ax2 = plt.subplots(figsize=(9, 3.5))
        for k, (fmt, label) in style.items():
            ax2.loglog(ns, P.mse_vs_shots(errs[k], ns), fmt, ms=3, label=label)
        ax2.axhline(sw.guess_zero, color="gray", ls=":")
        ax2.set_xlabel("Shots N (drift independent per shot)")
        ax2.set_ylabel("MSE of N-shot mean")
        ax2.grid(True, which="both", ls=":", alpha=0.6)
        ax2.legend(fontsize=8)
        fig2.tight_layout()
        st.pyplot(fig2)
        st.caption("All curves fall as 1/N until a bias floor α²(1−e^{-σ²/2})². Squeezing changes the prefactor, not the "
                   "exponent — a Gaussian displacement toy cannot show exponential sample-complexity separation.")

    with st.expander("Model assumptions & checks"):
        st.markdown(
            "- X is squeezed, P anti-squeezed; one shot reads X cosφ + P sinφ with φ ~ N(0, σ²).\n"
            "- Loss: η = e^-κ.  Estimator = outcome/√η.  MSE is per shot, no averaging.\n"
            "- Bridge: pilot read in the same shot (no extra shots), Wiener-weighted so it never adds phase noise "
            "when drift is zero or the pilot is useless.\n"
            "- Tests (`pytest studies/qfarm-bridge/tests`): zero-drift gain = e^{2r}; loss erases it; MC matches the "
            "closed form; the lock never hurts, never beats the no-drift floor, and recovers it for a strong pilot; "
            "analytic variances match QuTiP."
        )

with tab_pdh:
    st.subheader("Three-tone PDH readout (Adisa, Lee, Cox & Kollár, arXiv:2512.03138)")
    st.caption(
        "Model of the paper's protocol: carrier + two sidebands from one generator, error signal ε = B₊ + B₋ "
        "(Eq. S16), common-mode phase α cancels, differential-mode β rotates ε (S22–23), scissors phase "
        "Σ = 2φ₀ − φ₋ − φ₊ is immune to both. Reflection coefficient and noise level are generic assumptions. "
        "The model follows arXiv:2512.03138; the newer scissors quadrature S_Q on the talk slide comes from "
        "arXiv:2608.21512, of which only the abstract was read."
    )
    c1, c2, c3, c4 = st.columns(4)
    f_m = c1.slider("Modulation f_m (MHz)", 5, 30, 20)
    chi_over_kappa = c2.slider("χ/κ", 0.05, 0.5, 0.25, 0.05)
    noise = c3.slider("Tone noise σ (per quadrature)", 0.05, 1.0, 0.3, 0.05)
    dt_ns = c4.slider("Timing error up to (ns)", 0, 64, 0)
    mode = st.radio("Generators", ["free-running (α uniform)", "phase-locked (α = 0)"], horizontal=True)

    cfg = H.PDHConfig(f_m=f_m * 1e6, chi=chi_over_kappa * 0.6e6, noise=noise)
    beta_max = H.timing_errors(cfg, dt_ns * 1e-9)[1]
    res = H.simulate_readout(cfg, n_shots=6000, alpha_mode="free" if mode.startswith("free") else "locked",
                             beta_max=beta_max)
    m1, m2, m3 = st.columns(3)
    m1.metric("Heterodyne carrier: assignment error", f"{res['heterodyne']:.1%}")
    m2.metric("PDH ε (best axis): assignment error", f"{res['pdh']:.1%}")
    m3.metric("Scissors phase Σ: assignment error", f"{res['scissors']:.1%}")
    st.caption(f"Differential-mode error range β = ±{beta_max:.2f} rad (β = ω_m Δt).")

    smp = res["samples"]
    fig3, axs = plt.subplots(1, 3, figsize=(11, 3.4))
    for st_, col in (("g", "tab:blue"), ("e", "tab:orange")):
        axs[0].plot(smp["heterodyne"][st_].real[:1500], smp["heterodyne"][st_].imag[:1500], ".", ms=2, color=col)
        axs[1].plot(smp["pdh"][st_].real[:1500], smp["pdh"][st_].imag[:1500], ".", ms=2, color=col)
        axs[2].hist(smp["scissors"][st_], bins=60, alpha=0.6, color=col, label=f"|{st_}⟩")
    axs[0].set_title("Carrier IQ (heterodyne)")
    axs[1].set_title("PDH (ε_I, ε_Q)")
    axs[2].set_title("Scissors phase Σ (rad)")
    axs[2].legend(fontsize=8)
    for a in axs[:2]:
        a.set_aspect("equal", adjustable="datalim")
        a.grid(True, ls=":", alpha=0.5)
    fig3.tight_layout()
    st.pyplot(fig3)

    with st.expander("Does PDH improve SNR? (paper: not in the synthetic implementation)"):
        ratios = np.logspace(-1, 2, 12)
        snrs = [H.synthetic_pdh_snr(H.PDHConfig(f_m=cfg.f_m, chi=cfg.chi, noise=cfg.noise, side_ratio=r_), 20000)
                for r_ in ratios]
        fig4, ax4 = plt.subplots(figsize=(7, 3))
        ax4.semilogx(ratios, [s_["pdh"] for s_ in snrs], "o-", label="reconstructed PDH ε_Q")
        ax4.semilogx(ratios, [s_["heterodyne"] for s_ in snrs], "k--", label="heterodyne carrier")
        ax4.set_xlabel("sideband / carrier amplitude")
        ax4.set_ylabel("state-separation SNR")
        ax4.grid(True, ls=":", alpha=0.5)
        ax4.legend()
        fig4.tight_layout()
        st.pyplot(fig4)
        st.caption("Signal grows with sideband power but SNR saturates at the heterodyne value, because noise enters "
                   "before the beat is formed (paper S5, Fig. S7). A real gain needs a cryogenic square-law detector.")

    with st.expander("Which readout survives which error? (model vs the talk's slide)"):
        label = {"immune": "✅", "mostly immune": "✅ mostly", "scale only": "🟡 scale only",
                 "affected": "❌", "n/a": "n/a"}
        tab = H.systematic_error_table(cfg)
        st.table([{"Observable": obs, **{e: label[v] for e, v in row.items()}} for obs, row in tab.items()])
        st.caption(
            "Computed from the model, not copied. The first three rows match the 'Systematic Error Syndromes' table on "
            "the Kollár talk slide (screenshot supplied by the user). The scissors-quadrature row was hidden by the "
            "video subtitle, so it is model-derived only: sideband imbalance rescales S_Q but keeps its sign."
        )

    st.markdown("---")
    st.markdown("#### Extension (not in the paper): what could squeezing add to this protocol?")
    e1, e2, e3 = st.columns(3)
    sq_db = e1.slider("Tone squeezing (dB)", 0.0, 14.0, 10.5, 0.5, key="sq_db")
    mis = e2.slider("Squeezing-angle misalignment (rad)", 0.0, 1.0, 0.0, 0.05)
    loss_e = e3.slider("Loss κ (η = e^-κ)", 0.0, 0.5, 0.05, 0.01, key="loss_e")
    r_e = P.squeeze_r_from_db(sq_db)
    g_het = H.squeezing_gain(r_e, mis, loss_e, "heterodyne")
    g_hom = H.squeezing_gain(r_e, mis, loss_e, "homodyne")
    k1, k2 = st.columns(2)
    k1.metric("Phase-noise gain, heterodyne tones (paper's detection)", f"{10 * np.log10(g_het):+.1f} dB")
    k2.metric("Phase-noise gain, homodyne", f"{10 * np.log10(g_hom):+.1f} dB")
    st.caption(
        "Derived here, not in the paper: heterodyne records both quadratures, so each carries extra vacuum noise and "
        "the best-case gain from squeezing a tone's phase quadrature is 3 dB at any squeezing level. Larger gains "
        "need phase-sensitive detection, which reintroduces a reference-phase requirement that PDH was built to remove."
    )

with tab_graph:
    st.subheader("Seminars, papers & claimed links")
    st.markdown(
        "Each card shows which of its fields have a **source quote** and which do not. "
        "Links say **who asserts** the connection and flag any unverified premise."
    )
    for link in GRAPH.links:
        a, b = GRAPH.node(link.solver_id), GRAPH.node(link.target_id)
        st.info(f"**{a.speaker.split(' (')[0]} → {b.speaker.split(' (')[0]}** · asserted by *{link.asserted_by}* · "
                f"testable in sandbox: {link.testable_in_sandbox}\n\n{link.rationale}")
    icon = {"paper_text": "📎", "paper_abstract": "📎 (abstract only)", "slide_screenshot": "🖼"}
    for start in range(0, len(GRAPH.nodes), 3):
        cols = st.columns(3)
        for col, node in zip(cols, GRAPH.nodes[start:start + 3]):
            with col:
                st.markdown(f"#### {node.speaker}")
                st.caption(f"{'📄 Paper' if node.kind == 'paper' else '🎤 Seminar'} · {node.date} — *{node.title}*")
                n_ok, n_all = len(node.supported_fields), len(node.supported_fields) + len(node.unsupported_fields)
                (st.success if node.verified else st.warning)(
                    f"Source quotes for {n_ok}/{n_all} fields" if node.verified
                    else "⚠ Unverified: no source/quote attached yet")
                if node.verified and node.unsupported_fields:
                    st.caption("No quote yet for: " + ", ".join(f"`{f}`" for f in node.unsupported_fields))
                st.write(f"**Solved:** `{node.bottlenecks.solved_bottleneck}`")
                st.write(f"**Open:** `{node.bottlenecks.open_bottleneck}`")
                if node.notes:
                    st.caption(node.notes)
                for ev in node.evidence:
                    st.caption(f"{icon[ev.evidence_type]} {ev.locator}: “{ev.quote}” — [source]({ev.source_url})")
                st.json(node.model_dump(), expanded=False)
