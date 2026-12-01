"""Loader for the v2-app EXTENDED export used by the v3 extended rules (SYNTHETIC prototype).

`ingest.read_ai_class_log` validates the file and blanks minutes without teacher use and understanding
without student use (correct for the 11-column contract). The extended export records both for EVERY AI
session, so this module re-reads those two raw columns by line number and puts them back for AI sessions.
The loader itself is not modified; its warnings about the two blanked fields are expected and kept.
"""
from __future__ import annotations

import csv
import io

import numpy as np
import pandas as pd

from .ingest import MINUTES, UND_SCORE, UNDERSTANDING, join_context, read_ai_class_log, read_context  # noqa: F401


def _raw_minutes_und(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        text = f.read()
    rdr = csv.reader(io.StringIO(text, newline=""))
    hdr = [h.strip() for h in next(rdr)]
    im, iu = hdr.index("teacher_minutes_saved"), hdr.index("student_understanding")
    out = {}
    for rec in rdr:
        if not rec or all(not c.strip() for c in rec) or len(rec) != len(hdr):
            continue
        out[rdr.line_num] = (rec[im].strip(), rec[iu].strip())
    return out


def _minutes(v):
    try:
        m = int(float(v))
        return float(m) if m in MINUTES else np.nan
    except ValueError:
        return np.nan


def load_extended(path, context_path=None):
    """Return (log, load_report, ctx_issues). `minutes` and `und_score` cover every AI session;
    `has_ext` is True. Rows with ai_use == none keep NaN there."""
    log, rep = read_ai_class_log(path)
    if "session_id" not in log.columns:
        raise ValueError("not an extended export (no session_id column)")
    raw = _raw_minutes_und(path)
    ai = (log.ai_use != "none").to_numpy()
    mins = np.array([_minutes(raw.get(int(l), ("", ""))[0]) for l in log.line])
    und = [raw.get(int(l), ("", ""))[1] for l in log.line]
    und = [u if u in UNDERSTANDING else "" for u in und]
    log["minutes"] = np.where(ai, mins, np.nan)
    log["understanding"] = [u if a else "" for u, a in zip(und, ai)]
    log["und_score"] = [UND_SCORE.get(u, np.nan) for u in log.understanding]
    log["has_ext"] = True
    ctx_issues = None
    if context_path is not None:
        ctx, ctx_issues = read_context(context_path, log)
        log = join_context(log, ctx)
    return log, rep, ctx_issues
