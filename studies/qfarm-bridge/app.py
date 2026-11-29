"""Streamlit UI.  All physics lives in physics.py (tested); all seminar content in knowledge_graph.py."""
import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

import physics as P
from knowledge_graph import GRAPH

st.set_page_config(page_title="Q-FARM Cross-Seminar Sandbox", layout="wide")
st.title("Q-FARM Cross-Seminar Hypothesis & Simulation Engine")
st.markdown(
    "Connecting formalisms across Stanford Q-FARM seminars and testing the connections in a "
    "**toy Gaussian model** (cross-checked against QuTiP in the test suite)."
)

sb = st.sidebar
sb.header("Simulation Parameters")
squeeze_db = sb.slider("Probe Squeezing (dB)", 0.0, 14.0, 9.5, 0.5)
kappa = sb.slider("Cavity Loss κ (η = e^-κ)", 0.0, 0.40, 0.05, 0.01)
max_drift = sb.slider("Max LO Phase Drift σ_δφ (rad)", 0.05, 0.50, 0.35, 0.01)
pilot_amp = sb.slider(
    "Pilot-tone amplitude β", 0.0, 20.0, 3.0, 0.5,
    help="Assumed lock mechanism: a known-amplitude tone read through the same LO gives a noisy phase estimate. "
         "β=0 disables the lock. Cancellation is an output, not an input.",
)
n_pilot = sb.number_input("Pilot averaging (tones per shot)", 1, 64, 1)
alpha = sb.number_input("True Signal Displacement (α)", value=0.05, step=0.01, format="%.3f")
n_mc = sb.select_slider("Monte-Carlo trials per point", [5_000, 20_000, 100_000], 20_000)

tab_sim, tab_graph = st.tabs(["Hypothesis Simulator", "Seminar Knowledge Graph"])

with tab_sim:
    st.subheader("Bridge Hypothesis: Kollár phase-robust readout × Jiang CV squeezed learning")
    st.warning(
        "**Unverified synthesis (app author's inference, not stated by either speaker).** "
        "Squeezed probes are fragile to LO phase drift because drift mixes anti-squeezed noise into the readout; "
        "a phase-robust multi-tone readout *might* preserve the advantage. "
        "The 'bridge' below is an **assumed pilot-tone lock**, not Kollár's protocol, and this single-mode "
        "displacement model does not test Jiang's sample-complexity claim."
    )

    sw = P.sweep(alpha, squeeze_db, kappa, max_drift, pilot_amp, int(n_pilot), n_mc=int(n_mc))
    xs = sw.drifts

    def ratio_text(name):
        q = sw.mse["classical"][-1] / sw.mse[name][-1]
        return f"{q:.1f}× lower MSE than classical" if q >= 1 else f"{1 / q:.1f}× higher MSE than classical"

    c1, c2, c3 = st.columns(3)
    c1.metric("Classical (at max drift)", f"{sw.mse['classical'][-1]:.2e}")
    c2.metric("Squeezed + standard homodyne", f"{sw.mse['squeezed'][-1]:.2e}", ratio_text("squeezed"), delta_color="off")
    c3.metric("Squeezed + pilot-tone lock", f"{sw.mse['bridge'][-1]:.2e}", ratio_text("bridge"), delta_color="off")

    if sw.crossover is None:
        st.caption("Squeezing gives no advantage over a coherent probe at these parameters (loss too high or squeezing too low).")
    else:
        st.caption(f"Analytic crossover: squeezing stops beating a coherent probe at σ_δφ ≈ **{sw.crossover:.3f} rad** "
                   "(without a lock).")

    style = {"classical": ("k--", "1. Coherent probe + standard homodyne"),
             "squeezed": ("r-o", "2. Squeezed probe + standard homodyne"),
             "bridge": ("b-s", "3. Squeezed probe + pilot-tone lock (assumed)")}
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

with tab_graph:
    st.subheader("Extracted Seminar Nodes & Claimed Links")
    st.markdown(
        "Each node shows whether it has **evidence** (source + quote). Links say **who asserts** the connection."
    )
    for link in GRAPH.links:
        a, b = GRAPH.node(link.solver_id), GRAPH.node(link.target_id)
        st.info(f"**{a.speaker.split(' (')[0]} → {b.speaker.split(' (')[0]}** · asserted by *{link.asserted_by}* · "
                f"testable in sandbox: {link.testable_in_sandbox}\n\n{link.rationale}")
    cols = st.columns(len(GRAPH.nodes))
    for col, node in zip(cols, GRAPH.nodes):
        with col:
            st.markdown(f"#### {node.speaker}")
            st.caption(f"{node.date} — *{node.title}*")
            (st.success if node.verified else st.warning)(
                "Evidence attached" if node.verified else "⚠ Unverified: no source/quote attached yet")
            st.write(f"**Solved:** `{node.bottlenecks.solved_bottleneck}`")
            st.write(f"**Open:** `{node.bottlenecks.open_bottleneck}`")
            st.json(node.model_dump(), expanded=False)
