"""Loader / validator for the REAL AI Class Log CSV (see docs/00b_AICLASSLOG_INTERFACE.md).

The pipeline input contract is the exact export of the user's app:
  date,class,grades,subject,ai_use,teacher_purposes,student_purposes,
  teacher_minutes_saved,student_understanding,flag,note
Also accepted: the v2 EXTENDED export = those 11 columns, then (each optional, in order)
  session_id,task_type,arr_tags,assessment_mode,concern_resolved,tool_problem,schema_version
(see docs/09_LOADER_EXTENSION.md). The 11-column behaviour is unchanged.

Design: malformed ROWS are reported and rejected (severity "error"); fixable
oddities are reported and cleaned (severity "warning"). A wrong HEADER raises.
Blank fields are legal wherever the app leaves them blank. `|`-joined purpose
codes are parsed into tuples. SYNTHETIC-data prototype; no real student data.
"""
from __future__ import annotations

import csv
import io
import os
import re
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

REAL_COLUMNS = ["date", "class", "grades", "subject", "ai_use", "teacher_purposes",
                "student_purposes", "teacher_minutes_saved", "student_understanding", "flag", "note"]
# v2 (proposed app) EXTENDED export: the 11 real columns first, then these, each optional, in order
EXT_COLUMNS = ["session_id", "task_type", "arr_tags", "assessment_mode", "concern_resolved",
               "tool_problem", "schema_version"]
TASK_TYPES = ("lesson_prep", "differentiation", "practice", "brainstorming", "feedback", "assessment",
              "foundational_work")
ARR_TAGS = ("ai_free_by_design", "redesigned_assessment", "tried_new_workflow")
ASSESS_MODES = ("traditional", "redesigned")
YES_NO = ("yes", "no")
GRADES_REAL = ("6-8", "9-12")
GRADES_K5_EXT = ("K-2", "3-5")           # synthetic extension only, never in the real app
SUBJECTS_REAL = ("ELA", "Math", "Science", "Social studies", "World languages", "Arts", "CTE",
                 "Special ed", "Other")
AI_USE = ("none", "teacher", "students", "both")
T_CODES = ("plan", "materials", "differentiate", "feedback", "grading", "comms", "admin",
           "learning", "other")
S_CODES = ("explain", "steps", "study", "proofread", "brainstorm", "feedback", "draft", "copied",
           "translate", "other")
MINUTES = (5, 10, 15, 30, 45, 60)
UNDERSTANDING = ("helped", "same", "hindered", "unsure")
FLAGS = ("none", "good", "concern")
UND_SCORE = {"helped": 1.0, "same": 0.0, "hindered": -1.0}   # "unsure" -> NaN (not scored)
CTX_COLUMNS = ["class", "ctx_class_size", "ctx_iep_share", "ctx_district_policy",
               "ctx_testing_pressure", "ctx_prep_deficit", "ctx_device_access"]
POLICIES = ("ban", "neutral", "mandate")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class HeaderError(ValueError):
    """The CSV header is not the exact real-app header."""


@dataclass
class LoadReport:
    issues: pd.DataFrame
    n_rows_read: int = 0
    n_rows_kept: int = 0
    n_rows_rejected: int = 0
    n_warnings: int = 0
    n_duplicates_dropped: int = 0
    counts: dict = field(default_factory=dict)

    def summary(self) -> dict:
        return dict(n_rows_read=self.n_rows_read, n_rows_kept=self.n_rows_kept,
                    n_rows_rejected=self.n_rows_rejected, n_warnings=self.n_warnings,
                    n_duplicates_dropped=self.n_duplicates_dropped, issue_counts=self.counts)


def _split_codes(s: str):
    return tuple(c.strip() for c in s.split("|") if c.strip()) if s else ()


def _strip_formula_guard(v: str) -> str:
    # the app prefixes text cells starting with = + - @ with an apostrophe
    return v[1:] if len(v) > 1 and v[0] == "'" and v[1] in "=+-@\t\r" else v


def _check_ext(r, flag, line, issue):
    """Validate the optional v2 columns of one row (problems are warnings: the field is blanked)."""
    out = dict(session_id=int(r["session_id"]) if "session_id" in r else 1, task_type="", arr_tags=(),
               assessment_mode="", concern_resolved="", tool_problem="", schema_version="")
    task = r.get("task_type", "")
    if task and task not in TASK_TYPES:
        issue(line, "task_type", "warning", "bad_task_type", f"{task!r} not in {TASK_TYPES}; set blank"); task = ""
    out["task_type"] = task
    tags = _split_codes(r.get("arr_tags", ""))
    bad = [t for t in tags if t not in ARR_TAGS]
    if bad:
        issue(line, "arr_tags", "warning", "bad_arr_tag", f"unknown tags dropped: {bad}")
    out["arr_tags"] = tuple(t for t in tags if t in ARR_TAGS)
    mode = r.get("assessment_mode", "")
    if mode and mode not in ASSESS_MODES:
        issue(line, "assessment_mode", "warning", "bad_assessment_mode",
              f"{mode!r} not in {ASSESS_MODES}; set blank"); mode = ""
    if mode and task != "assessment":
        issue(line, "assessment_mode", "warning", "assessment_mode_without_assessment",
              "assessment_mode present but task_type is not 'assessment'; dropped"); mode = ""
    out["assessment_mode"] = mode
    res = r.get("concern_resolved", "")
    if res and res not in YES_NO:
        issue(line, "concern_resolved", "warning", "bad_concern_resolved",
              f"{res!r} not in {YES_NO}; set blank"); res = ""
    if res and flag != "good":
        issue(line, "concern_resolved", "warning", "concern_resolved_without_good",
              "concern_resolved present but flag is not 'good'; dropped"); res = ""
    out["concern_resolved"] = res
    tp = r.get("tool_problem", "")
    if tp and tp not in YES_NO:
        issue(line, "tool_problem", "warning", "bad_tool_problem", f"{tp!r} not in {YES_NO}; set blank"); tp = ""
    out["tool_problem"] = tp
    out["schema_version"] = r.get("schema_version", "")
    return out


def read_ai_class_log(src, allow_k5: bool = False):
    """Read and validate a real-format AI Class Log.

    src: file path, or a text string / file-like holding the CSV.
    allow_k5: accept K-2 / 3-5 rows (ONLY for the labelled synthetic extension file).
    Returns (clean DataFrame, LoadReport). Raises HeaderError on a wrong header.
    """
    if isinstance(src, (str, os.PathLike)) and os.path.exists(str(src)):
        with open(src, newline="", encoding="utf-8-sig") as f:
            text = f.read()
    elif isinstance(src, str):
        text = src
    else:
        text = src.read()
        if isinstance(text, bytes):
            text = text.decode("utf-8-sig")
    text = text.lstrip("﻿")
    rdr = csv.reader(io.StringIO(text, newline=""))
    try:
        header = next(rdr)
    except StopIteration:
        raise HeaderError("empty file") from None
    hdr = [h.strip() for h in header]
    n_ext = len(hdr) - len(REAL_COLUMNS)
    if hdr != REAL_COLUMNS + EXT_COLUMNS[:max(n_ext, 0)]:
        raise HeaderError(f"header mismatch: got {header}, expected {REAL_COLUMNS} "
                          f"(optionally followed by a leading part of {EXT_COLUMNS})")
    extended = n_ext > 0
    all_cols = hdr
    issues, rows = [], []
    grades_ok = GRADES_REAL + (GRADES_K5_EXT if allow_k5 else ())

    def issue(line, col, sev, code, msg):
        issues.append(dict(line=line, column=col, severity=sev, code=code, message=msg))

    n_read = 0
    for rec in rdr:
        line = rdr.line_num
        if not rec or all(not c.strip() for c in rec):
            continue                              # fully blank line: ignore silently
        n_read += 1
        if len(rec) != len(all_cols):
            issue(line, "*", "error", "ragged_row", f"{len(rec)} fields, expected {len(all_cols)}")
            continue
        r = {c: _strip_formula_guard(v.strip()) if c in ("class", "note") else v.strip()
             for c, v in zip(all_cols, rec)}
        err = False
        sid = 1
        if "session_id" in r:
            try:
                sid = int(r["session_id"])
                if sid < 1 or not r["session_id"].isdigit():
                    raise ValueError
            except ValueError:
                issue(line, "session_id", "error", "bad_session_id",
                      f"session_id {r['session_id']!r} is not a positive integer"); err = True

        d = pd.NaT
        if not _DATE_RE.match(r["date"]):
            issue(line, "date", "error", "bad_date", f"not YYYY-MM-DD: {r['date']!r}"); err = True
        else:
            d = pd.to_datetime(r["date"], errors="coerce")
            if pd.isna(d):
                issue(line, "date", "error", "bad_date", f"invalid calendar date: {r['date']!r}"); err = True
        if not r["class"]:
            issue(line, "class", "error", "blank_class", "class name is blank"); err = True
        elif len(r["class"]) > 40:
            issue(line, "class", "warning", "long_class", "class name longer than 40 chars (kept)")
        if r["grades"] not in grades_ok:
            code = "k5_not_in_app" if r["grades"] in GRADES_K5_EXT else "bad_grades"
            issue(line, "grades", "error", code, f"grades {r['grades']!r} not in {grades_ok}"); err = True
        if r["subject"] not in SUBJECTS_REAL:
            issue(line, "subject", "error", "bad_subject", f"unknown subject {r['subject']!r}"); err = True
        if r["ai_use"] not in AI_USE:
            issue(line, "ai_use", "error", "bad_ai_use", f"ai_use {r['ai_use']!r}"); err = True
        flag = r["flag"]
        if flag == "":
            issue(line, "flag", "warning", "blank_flag", "blank flag treated as 'none'"); flag = "none"
        elif flag not in FLAGS:
            issue(line, "flag", "error", "bad_flag", f"flag {flag!r}"); err = True
        if len(r["note"]) > 140:
            issue(line, "note", "warning", "long_note", "note longer than 140 chars (truncated)")
            r["note"] = r["note"][:140]
        if err:
            continue
        ext = _check_ext(r, flag, line, issue) if extended else {}

        use = r["ai_use"]
        t_ok, s_ok = use in ("teacher", "both"), use in ("students", "both")
        tc, sc = _split_codes(r["teacher_purposes"]), _split_codes(r["student_purposes"])
        for codes, allowed, col, ok_side in ((tc, T_CODES, "teacher_purposes", t_ok),
                                              (sc, S_CODES, "student_purposes", s_ok)):
            bad = [c for c in codes if c not in allowed]
            if bad:
                issue(line, col, "warning", "unknown_purpose", f"unknown codes dropped: {bad}")
                codes = tuple(c for c in codes if c in allowed)
            if codes and not ok_side:
                issue(line, col, "warning", "purposes_without_use",
                      f"{col} present but ai_use={use!r}; dropped")
                codes = ()
            if col == "teacher_purposes":
                tc = codes
            else:
                sc = codes
        mins = np.nan
        if r["teacher_minutes_saved"] != "":
            try:
                mv = int(float(r["teacher_minutes_saved"]))
                if mv not in MINUTES:
                    raise ValueError
                if t_ok:
                    mins = float(mv)
                else:
                    issue(line, "teacher_minutes_saved", "warning", "minutes_without_teacher_use",
                          "minutes present but ai_use has no teacher side; dropped")
            except ValueError:
                issue(line, "teacher_minutes_saved", "warning", "bad_minutes",
                      f"minutes {r['teacher_minutes_saved']!r} not in {MINUTES}; set blank")
        und = r["student_understanding"]
        if und != "" and und not in UNDERSTANDING:
            issue(line, "student_understanding", "warning", "bad_understanding",
                  f"{und!r} not in {UNDERSTANDING}; set blank"); und = ""
        if und != "" and not s_ok:
            issue(line, "student_understanding", "warning", "understanding_without_students",
                  "understanding present but no student AI use; dropped"); und = ""
        rows.append(dict(date=d, **{"class": r["class"]}, grades=r["grades"], subject=r["subject"],
                         ai_use=use, t_codes=tc, s_codes=sc, minutes=mins, understanding=und,
                         und_score=UND_SCORE.get(und, np.nan), flag=flag, note=r["note"], line=line,
                         **({"session_id": sid, **ext} if extended else {})))
    cols = ["date", "class", "grades", "subject", "ai_use", "t_codes", "s_codes", "minutes",
            "understanding", "und_score", "flag", "note", "line"]
    if extended:
        cols += EXT_COLUMNS                      # absent optional columns are filled with defaults
    df = pd.DataFrame(rows, columns=cols)
    n_dup = 0
    if len(df):
        key = ["class", "date", "session_id"] if extended else ["class", "date"]
        dup = df.duplicated(key, keep="first")
        n_dup = int(dup.sum())
        for ln in df.loc[dup, "line"]:
            if extended:
                issue(int(ln), "class,date,session_id", "error", "duplicate_class_date",
                      "second entry for the same class, date and session_id dropped")
            else:
                issue(int(ln), "class,date", "error", "duplicate_class_date",
                      "second entry for the same class and date dropped (app keys entries by class+date)")
        df = df[~dup]
        # a class has one grade band and one subject; flag inconsistent rows
        for col in ("grades", "subject"):
            nun = df.groupby("class")[col].nunique()
            for c in nun[nun > 1].index:
                issue(0, col, "warning", f"class_{col}_varies", f"class {c!r} has several {col} values")
        df = df.sort_values(["class", "date"] + (["session_id"] if extended else []), kind="stable").reset_index(drop=True)
        t0 = df["date"].min()
        df["week"] = ((df["date"] - t0).dt.days // 7 + 1).astype(int)
        df["classroom_id"] = df["class"]
        df["grade_band"] = df["grades"]
    iss = pd.DataFrame(issues, columns=["line", "column", "severity", "code", "message"])
    rej = int((iss.severity == "error").sum()) if len(iss) else 0
    rep = LoadReport(issues=iss, n_rows_read=n_read, n_rows_kept=len(df), n_rows_rejected=n_read - len(df),
                     n_warnings=int((iss.severity == "warning").sum()) if len(iss) else 0,
                     n_duplicates_dropped=n_dup,
                     counts=iss.code.value_counts().to_dict() if len(iss) else {})
    return df, rep


def read_context(src, log: pd.DataFrame | None = None):
    """Read the OPTIONAL context file (ctx_* columns; PROPOSED app additions, not in the real app).

    Returns (DataFrame indexed by `class`, issues DataFrame). Unknown classes / bad values are reported.
    """
    ctx = pd.read_csv(src, dtype=str, keep_default_na=False)
    if "class" in ctx.columns:      # the app's formula guard also prefixes class names here
        ctx["class"] = ctx["class"].map(_strip_formula_guard)
    issues = []
    missing = [c for c in CTX_COLUMNS if c not in ctx.columns]
    if missing:
        raise HeaderError(f"context file missing columns {missing}")
    ctx = ctx[CTX_COLUMNS].copy()
    num = {"ctx_class_size": (1, 80), "ctx_iep_share": (0, 1), "ctx_testing_pressure": (1, 5),
           "ctx_prep_deficit": (1, 5), "ctx_device_access": (1, 5)}
    for c, (lo, hi) in num.items():
        v = pd.to_numeric(ctx[c], errors="coerce")
        bad = ctx[c].ne("") & (v.isna() | (v < lo) | (v > hi))
        for i in ctx.index[bad]:
            issues.append(dict(line=i + 2, column=c, severity="warning", code="bad_ctx_value",
                               message=f"{ctx.at[i, c]!r} outside [{lo},{hi}]; set blank"))
        ctx[c] = v.where(~bad)
    bad = ctx.ctx_district_policy.ne("") & ~ctx.ctx_district_policy.isin(POLICIES)
    for i in ctx.index[bad]:
        issues.append(dict(line=i + 2, column="ctx_district_policy", severity="warning",
                           code="bad_ctx_value", message=f"{ctx.at[i, 'ctx_district_policy']!r}; set blank"))
    ctx.loc[bad, "ctx_district_policy"] = ""
    ctx["ctx_district_policy"] = ctx.ctx_district_policy.replace("", np.nan)
    dup = ctx.duplicated("class", keep="first")
    for i in ctx.index[dup]:
        issues.append(dict(line=i + 2, column="class", severity="error", code="duplicate_class",
                           message="duplicate class row dropped"))
    ctx = ctx[~dup].set_index("class")
    if log is not None:
        classes = set(log["class"])
        for c in sorted(classes - set(ctx.index)):
            issues.append(dict(line=0, column="class", severity="warning", code="class_without_context",
                               message=f"class {c!r} in log has no context row"))
        for c in sorted(set(ctx.index) - classes):
            issues.append(dict(line=0, column="class", severity="warning", code="context_without_log",
                               message=f"context row {c!r} matches no class in the log"))
    return ctx, pd.DataFrame(issues, columns=["line", "column", "severity", "code", "message"])


def join_context(log: pd.DataFrame, ctx: pd.DataFrame) -> pd.DataFrame:
    """Join ctx_* columns onto the log by class (left join; unmatched classes get NaN)."""
    return log.merge(ctx.reset_index(), on="class", how="left")
