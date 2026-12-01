"""Figures for docs/16_V5_RESULTS.md. Reads results_v5/final/summary.json only. Run: python scripts/v5_figs.py"""
import json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
S = json.load(open("results_v5/final/summary.json"))["confirmation"]
T = ["U-A", "U-B", "E-IMP", "E-RES"]
BAN = "SYNTHETIC DATA. Research prototype, not validated. Not real classrooms."
def ban(fig): fig.text(0.5, 0.005, BAN, ha="center", fontsize=8, color="#B03A2E", weight="bold")

# Fig 1 coverage
fig, ax = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
for a, lvl, (lo, hi), nom in [(ax[0], "cov80", (0.70, 0.88), 0.80), (ax[1], "cov95", (0.90, 0.985), 0.95)]:
    a.axhspan(lo, hi, color="#BFE3D0", alpha=.6, label="P3 band"); a.axhline(nom, color="k", lw=.8, ls=":")
    for i, t in enumerate(T):
        for j, (h, mk) in enumerate([(4, "o"), (8, "s")]):
            v = S[t]["coverage_h%d" % h][lvl]; a.plot(i + (j - .5) * .25, v, mk, color="#1F5F8B" if h == 4 else "#C0701B", ms=8, label="h=%d" % h if i == 0 else None)
    a.set_xticks(range(4)); a.set_xticklabels(T); a.set_title("%s%% interval coverage of the latent rate" % lvl[3:]); a.set_ylim(.6, 1.01)
ax[0].set_ylabel("coverage (confirmation, ungated)"); ax[0].legend(loc="lower left", fontsize=8)
fig.suptitle("Fig 1. Coverage by target and horizon (SYNTHETIC DATA)", weight="bold"); ban(fig); fig.tight_layout(rect=(0, .03, 1, .95)); fig.savefig("docs/fig16/fig1_coverage.png", dpi=150)

# Fig 2 reliability
fig, ax = plt.subplots(1, 4, figsize=(13, 3.6))
for a, t in zip(ax, T):
    r = S[t]["reliability_h4"]; a.plot([0, 1], [0, 1], "k:", lw=.8)
    b = r.get("bins")
    if b: a.plot([x[0] for x in b], [x[1] for x in b], "o-", color="#1F5F8B")
    a.set_title("%s h=4\nECE %.3f, slope %.2f" % (t, r["ece"], r["slope"]), fontsize=9); a.set_xlabel("predicted"); a.set_xlim(0, 1); a.set_ylim(0, 1)
ax[0].set_ylabel("observed")
fig.suptitle("Fig 2. Reliability (5 equal-count bins; usage: session uses AI; effect: rating is 'helped') (SYNTHETIC DATA)", weight="bold", fontsize=10); ban(fig); fig.tight_layout(rect=(0, .03, 1, .93)); fig.savefig("docs/fig16/fig2_reliability.png", dpi=150)

# Fig 3 skill gains
fig, ax = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
for a, h in zip(ax, [4, 8]):
    a.axvline(0, color="k", lw=.8); a.axvline(.02, color="#B03A2E", ls="--", lw=1, label="+0.02 nats")
    for i, t in enumerate(T):
        for j, (k, col, nm) in enumerate([("skill_h%d" % h, "#1F5F8B", "ungated"), ("skill_gated_h%d" % h, "#C0701B", "gated")]):
            v = S[t][k]
            if v.get("d") is None or v["n"] < 20: continue
            y = i + (j - .5) * .3; a.errorbar(v["d"], y, xerr=[[v["d"] - v["lo"]], [v["hi"] - v["d"]]], fmt="o", color=col, capsize=3, label=nm if i == 0 else None)
    a.set_yticks(range(4)); a.set_yticklabels(T); a.set_title("h=%d: log-score gain vs best baseline (nats), 95%% cluster bootstrap" % h, fontsize=9); a.invert_yaxis()
ax[0].legend(fontsize=8)
fig.suptitle("Fig 3. Skill versus baselines (E-RES gated: n = 1 and 0, not drawn) (SYNTHETIC DATA)", weight="bold"); ban(fig); fig.tight_layout(rect=(0, .03, 1, .94)); fig.savefig("docs/fig16/fig3_skill.png", dpi=150)
