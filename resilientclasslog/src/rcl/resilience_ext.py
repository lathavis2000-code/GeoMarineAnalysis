"""Resilience score from the v2-app EXTENDED export (v3 experiment; SYNTHETIC prototype).

Same four components and default weights as `resilience_real` (0.35/0.25/0.20/0.20). Differences:
U and S use the understanding impression of EVERY AI session (teacher side too), W uses minutes of EVERY
AI session (student-only sessions too) (both come from the extended loader, `ingest_ext`), and R uses the
teacher's own answer to "resolved the earlier concern?" plus tool_problem episodes instead of only
concern->good flag sequences. `resilience_real` is untouched and reused.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import resilience_real as rr
from .resilience_real import ResParamsReal  # noqa: F401
from .resilience import DEFAULT_WEIGHTS, score, top_set, jaccard  # noqa: F401


def resolution_events(g: pd.DataFrame, window: int):
    """(n_events, n_resolved) over a class timeline. Events = concern-flag sessions and tool_problem=yes
    sessions (a session counts once). Resolved = a later session within `window` has a good flag whose
    concern_resolved answer is yes; an unanswered good flag counts as resolved (sequence fallback), an
    answer of no does not."""
    g = g.sort_values(["date", "session_id"], kind="stable")
    flag, cr, tp = g.flag.to_numpy(), g.concern_resolved.to_numpy(), g.tool_problem.to_numpy()
    n = len(g)
    n_e = n_r = 0
    for i in range(n):
        if flag[i] == "concern" or tp[i] == "yes":
            n_e += 1
            n_r += int(any(flag[j] == "good" and cr[j] != "no" for j in range(i + 1, min(n, i + 1 + window))))
    return n_e, n_r


def components_ext(log: pd.DataFrame, p: rr.ResParamsReal | None = None, context: bool = False) -> pd.DataFrame:
    p = p or rr.ResParamsReal()
    comps = rr.components(log, p, context)                 # U, S, W on all-AI-session understanding and minutes
    per = {cid: resolution_events(g, p.window) for cid, g in log.groupby("classroom_id")}
    tot_e = sum(v[0] for v in per.values()); tot_r = sum(v[1] for v in per.values())
    r0 = tot_r / tot_e if tot_e else 0.5
    comps["n_events"] = [per[c][0] for c in comps.classroom_id]
    comps["R"] = [(per[c][1] + p.k_r * r0) / (per[c][0] + p.k_r) for c in comps.classroom_id]
    return comps
