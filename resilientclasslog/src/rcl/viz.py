"""Figures. Every figure carries the SYNTHETIC-data disclaimer footer."""
from __future__ import annotations

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .schema import DISCLAIMER_SHORT, GRADES, SUBJECTS

# Okabe-Ito colour-blind-safe palette
C = dict(blue="#0072B2", orange="#E69F00", green="#009E73", verm="#D55E00",
         purple="#CC79A7", sky="#56B4E9", grey="#888888", yellow="#F0E442")
ARR_COL = {"avoidance": C["blue"], "resistance": C["green"], "recovery": C["orange"], "none": C["grey"]}


def _finish(fig, path, title):
    fig.suptitle(title, fontsize=11, x=0.01, ha="left")
    fig.text(0.01, 0.005, DISCLAIMER_SHORT, fontsize=6.5, color="#555555", ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def plot_resilience(scores, arr, path, title_suffix=""):
    s = scores.sort_values(ascending=False)
    lab = arr.set_index("classroom_id").arr_primary.reindex(s.index).fillna("none")
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(range(len(s)), s.values, color=[ARR_COL[l] for l in lab], width=1.0)
    ax.axvline(int(np.ceil(0.3 * len(s))) - 0.5, color="k", ls="--", lw=0.8)
    ax.set_xlabel("classrooms (ranked)"); ax.set_ylabel("resilience score (0-100)")
    for k, c in ARR_COL.items():
        ax.bar([], [], color=c, label=k)
    ax.legend(title="primary ARR", fontsize=7, loc="upper right")
    return _finish(fig, path, "Classroom resilience scores, top-30% cut dashed " + title_suffix)


def plot_sensitivity(sens_df, freq, path):
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.6))
    axs[0].barh(sens_df.variant, sens_df.spearman, color=C["blue"])
    axs[0].set_xlabel("Spearman vs baseline ranking"); axs[0].tick_params(labelsize=7)
    axs[1].hist(freq.values, bins=20, color=C["orange"])
    axs[1].set_xlabel("share of weight draws in top-30%"); axs[1].set_ylabel("classrooms")
    return _finish(fig, path, "Weight sensitivity of resilience ranking")


def plot_quadrant(tbl, path):
    fig, ax = plt.subplots(figsize=(6.5, 5))
    t = tbl[tbl.testable]
    sel = t.selected if "selected" in t else np.zeros(len(t), bool)
    ax.scatter(t.ai_use_share, t.uc_shrunk, s=14, c=C["grey"], alpha=0.6, label="tested practice")
    s = t[t.selected] if "selected" in t else t.iloc[0:0]
    ax.scatter(s.ai_use_share, s.uc_shrunk, s=22, c=C["blue"], label="in portfolio")
    b = t[t.bleached]
    ax.scatter(b.ai_use_share, b.uc_shrunk, s=40, c=C["verm"], marker="X", label="bleached zone")
    ax.axhline(-0.4, color="k", ls=":", lw=0.8)
    ax.axvline(t.bleach_share_threshold.iloc[0] if len(t) else 0.5, color="k", ls=":", lw=0.8)
    ax.set_xlabel("AI use share (student-involved)"); ax.set_ylabel("understanding change (shrunk)")
    ax.legend(fontsize=7)
    return _finish(fig, path, "High AI use x low understanding gain: targeted PD, not bans")


def plot_portfolio_heatmap(tbl, path):
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.8))
    sel = tbl[tbl.selected].groupby(["subject", "grade_band"]).size().unstack(fill_value=0)
    bl = tbl[tbl.bleached].groupby(["subject", "grade_band"]).size().unstack(fill_value=0)
    for ax, m, name in ((axs[0], sel, "selected practices"), (axs[1], bl, "bleached practices")):
        m = m.reindex(index=SUBJECTS, columns=GRADES, fill_value=0)
        ax.imshow(m.values, cmap="Blues" if "sel" in name else "Oranges", vmin=0)
        ax.set_xticks(range(len(GRADES)), GRADES); ax.set_yticks(range(len(SUBJECTS)), SUBJECTS)
        for i in range(m.shape[0]):
            for j in range(m.shape[1]):
                ax.text(j, i, int(m.values[i, j]), ha="center", va="center", fontsize=8)
        ax.set_title(name, fontsize=9)
    return _finish(fig, path, "Portfolio coverage by subject x grade band (max 7 per cell)")


def plot_baselines(gains, random_gains, path):
    fig, ax = plt.subplots(figsize=(7.5, 4))
    names = list(gains)
    ax.bar(names, [gains[n] for n in names], color=[C["blue"] if n == "pipeline" else C["grey"] for n in names])
    if random_gains is not None:
        ax.axhline(random_gains["p95"], color=C["verm"], ls="--", lw=1, label="random p95")
        ax.axhline(random_gains["mean"], color=C["orange"], ls=":", lw=1, label="random mean")
        ax.legend(fontsize=7)
    ax.set_ylabel("gain captured vs oracle (truth-based)")
    ax.tick_params(axis="x", labelrotation=30, labelsize=7)
    return _finish(fig, path, "Portfolio vs fair baselines (planted truth)")
