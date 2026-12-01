"""Loader / validator for the REAL AI Class Log CSV (see docs/00b_AICLASSLOG_INTERFACE.md).

The pipeline input contract is the exact export of the user's app:
  date,class,grades,subject,ai_use,teacher_purposes,student_purposes,
  teacher_minutes_saved,student_understanding,flag,note
Also accepted: the v2 EXTENDED export = those 11 columns, then (each optional, in order)
  session_id,task_type,arr_tags,assessment_mode,concern_resolved,tool_problem,schema_version
(see docs/09_LOADER_EXTENSION.md). The 11-column behaviour is unchanged.
v5 (docs/13_V5_PLAN.md section 3.1): the full 18-column header followed by 4 more columns
  ai_intensity,result_vs_usual,result_basis,policy_change   (22 columns; 19-21 are rejected)
`weekly_table(df)` aggregates a loaded v5 (or older) log into the rows the forecast models read.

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
              "foundational_work", "quiz", "project")      # v5 adds quiz, project
# v5 extension: 4 columns appended AFTER the 18 (docs/13 section 3.1). Kept separate from EXT_COLUMNS so the
# 18-column constants used by the v3/v4 code (REAL_COLUMNS + EXT_COLUMNS) are unchanged.
V5_COLUMNS = ["ai_intensity", "result_vs_usual", "result_basis", "policy_change"]
FULL_COLUMNS_V5 = REAL_COLUMNS + EXT_COLUMNS + V5_COLUMNS
SCHEMA_VERSIONS = ("v2-proposed-1", "v5-proposed-1")
INTENSITY = ("little", "half", "most")
RESULTS = ("worse", "same", "better")
RESULT_BASES = ("usual", "ai_free")
RESULT_TASKS = ("assessment", "quiz", "project")
DOSE_NAMES = INTENSITY
DOSE_VALUE = {"little": 0.15, "half": 0.5, "most": 0.85}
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
_DATE_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")      # ASCII digits only (D7: \d matched Arabic-Indic digits)
# D7 plausibility window (owner default, docs/15d): dates before DATE_MIN are rejected; dates more than DATE_FUTURE_DAYS
# after today only warn. The app validator applies the same two numbers.
DATE_MIN = "2015-01-01"
DATE_FUTURE_DAYS = 400
_GUARD_RE = re.compile(r"^'+[=+\-@\t\r]")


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
    # the app prefixes text cells that start with (apostrophes then) = + - @ TAB CR with ONE apostrophe; strip exactly one,
    # so "'=x" -> exported "''=x" -> read back "'=x" (D14: the guard is invertible)
    return v[1:] if _GUARD_RE.match(v) else v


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


def _check_v5(r, use, task, line, issue):
    """Validate the 4 v5 columns of one row (problems are warnings: the field is blanked)."""
    out = dict(ai_intensity="", result_vs_usual="", result_basis="", policy_change="")
    it = r.get("ai_intensity", "")
    if it and it not in INTENSITY:
        issue(line, "ai_intensity", "warning", "bad_ai_intensity", f"{it!r} not in {INTENSITY}; set blank"); it = ""
    if it and use not in ("students", "both"):
        issue(line, "ai_intensity", "warning", "intensity_without_student_use",
              f"ai_intensity present but ai_use={use!r}; dropped"); it = ""
    out["ai_intensity"] = it
    res = r.get("result_vs_usual", "")
    if res and res not in RESULTS:
        issue(line, "result_vs_usual", "warning", "bad_result_vs_usual", f"{res!r} not in {RESULTS}; set blank"); res = ""
    if res and task not in RESULT_TASKS:
        issue(line, "result_vs_usual", "warning", "result_without_assessed_task",
              f"result_vs_usual present but task_type is not in {RESULT_TASKS}; dropped"); res = ""
    out["result_vs_usual"] = res
    bas = r.get("result_basis", "")
    if bas and bas not in RESULT_BASES:
        issue(line, "result_basis", "warning", "bad_result_basis", f"{bas!r} not in {RESULT_BASES}; set blank"); bas = ""
    if bas and not res:
        issue(line, "result_basis", "warning", "basis_without_result",
              "result_basis present but no result_vs_usual; dropped"); bas = ""
    out["result_basis"] = bas
    pc = r.get("policy_change", "")
    if pc and pc not in POLICIES:
        issue(line, "policy_change", "warning", "bad_policy_change", f"{pc!r} not in {POLICIES}; set blank"); pc = ""
    out["policy_change"] = pc
    sv = r.get("schema_version", "")
    if sv and sv not in SCHEMA_VERSIONS:
        issue(line, "schema_version", "warning", "unknown_schema_version", f"{sv!r} not in {SCHEMA_VERSIONS} (kept)")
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
    # accepted: 11 columns, any leading part (12-17, as before) or all of the 7 v2 extension columns (18),
    # or all 22 (v5). 19, 20 and 21 columns are rejected (a v5 file carries all four new columns).
    if len(hdr) < len(REAL_COLUMNS) or len(hdr) > len(FULL_COLUMNS_V5) or hdr != FULL_COLUMNS_V5[:len(hdr)] \
            or len(hdr) in (19, 20, 21):
        raise HeaderError(f"header mismatch: got {header}, expected {REAL_COLUMNS} "
                          f"(optionally followed by a leading part of {EXT_COLUMNS}, or all of those and then "
                          f"all of {V5_COLUMNS})")
    v5 = len(hdr) == len(FULL_COLUMNS_V5)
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
            elif d < pd.Timestamp(DATE_MIN):
                issue(line, "date", "error", "implausible_date",
                      f"date {r['date']} is before {DATE_MIN}; row rejected"); err = True
            elif d > pd.Timestamp.today().normalize() + pd.Timedelta(days=DATE_FUTURE_DAYS):
                issue(line, "date", "warning", "future_date",
                      f"date {r['date']} is more than {DATE_FUTURE_DAYS} days in the future (kept)")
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
        if v5:
            ext.update(_check_v5(r, use, ext["task_type"], line, issue))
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
    if v5:
        cols += V5_COLUMNS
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
        if v5:
            # one policy_change per class and date (warn, keep the first)
            pcd = df[df.policy_change != ""].duplicated(["class", "date"], keep="first")
            for ix in pcd[pcd].index:
                issue(int(df.at[ix, "line"]), "policy_change", "warning", "multiple_policy_change",
                      "second policy_change for the same class and date dropped")
                df.at[ix, "policy_change"] = ""
            df["week_index"] = week_index(df["date"])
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


# ----------------------------------------------------------------------------------------------------------
# v5: week index and the aggregated table the forecast models read (docs/13 sections 2 and 3.2)
# ----------------------------------------------------------------------------------------------------------
IMP_CATS = ("hindered", "same", "helped")
RES_CATS = ("worse", "same", "better")
RES_DOSES = ("free",) + INTENSITY            # "free" = no student AI (ai_use none or teacher-only)
RES_BASES = ("usual", "ai_free", "unk")       # "unk" = result present, basis blank
IMP_COLS = [f"imp_{d}_{k}" for d in INTENSITY for k in IMP_CATS]
RES_COLS = [f"res_{b}_{d}_{k}" for b in RES_BASES for d in RES_DOSES for k in RES_CATS]
TABLE_COLS = (["class", "cell", "week", "n", "y", "n_teacher", "int_little", "int_half", "int_most"]
              + IMP_COLS + [f"imp_nodose_{k}" for k in IMP_CATS] + RES_COLS
              + [f"res_nodose_{k}" for k in RES_CATS] + ["policy_change"])


def week_index(dates) -> pd.Series:
    """Whole calendar (ISO, Monday-start) weeks since the first log: 0 for the first log's week."""
    d = pd.to_datetime(pd.Series(dates).reset_index(drop=True))
    mon = d - pd.to_timedelta(d.dt.weekday, unit="D")
    return ((mon - mon.min()).dt.days // 7).astype(int)


def weekly_table(df: pd.DataFrame, t0=None) -> pd.DataFrame:
    """Aggregate one teacher's loaded log into one row per (class, week).

    `df` is the output of `read_ai_class_log` for ONE teacher (11, 18 or 22 columns; absent v2/v5 columns are
    treated as blank). `week` = whole ISO weeks since the teacher's first log (or since `t0`, a date).
    Columns (see TABLE_COLS): n sessions; y student-AI sessions (ai_use students|both); n_teacher teacher-only
    sessions; int_* intensity answers among student-AI sessions; imp_<dose>_<cat> impressions of student-AI
    sessions by answered intensity (unsure/blank excluded) and imp_nodose_* for impressions without an
    intensity answer; res_<basis>_<dose>_<cat> result chips by basis (blank basis = unk) and dose (free = no
    student AI) and res_nodose_* for student-AI sessions with a result but no intensity; policy_change.
    """
    if df is None or len(df) == 0:
        return pd.DataFrame(columns=TABLE_COLS).astype({c: int for c in TABLE_COLS if c not in ("class", "cell", "policy_change")})
    d = df.copy()
    for c, dflt in (("ai_intensity", ""), ("result_vs_usual", ""), ("result_basis", ""), ("policy_change", ""),
                    ("understanding", "")):
        if c not in d.columns:
            d[c] = dflt
    dates = pd.to_datetime(d["date"])
    mon = dates - pd.to_timedelta(dates.dt.weekday, unit="D")
    ref = (pd.Timestamp(t0) - pd.Timedelta(days=pd.Timestamp(t0).weekday())) if t0 is not None else mon.min()
    d["week"] = ((mon - ref).dt.days // 7).astype(int)
    d["cell"] = d["subject"].astype(str) + "|" + d["grades"].astype(str)
    stu = d["ai_use"].isin(["students", "both"])
    d["_y"] = stu.astype(int)
    d["_nt"] = (d["ai_use"] == "teacher").astype(int)
    for it in INTENSITY:
        d[f"int_{it}"] = (stu & (d["ai_intensity"] == it)).astype(int)
    und = d["understanding"]
    for it in INTENSITY:
        for k in IMP_CATS:
            d[f"imp_{it}_{k}"] = (stu & (d["ai_intensity"] == it) & (und == k)).astype(int)
    for k in IMP_CATS:
        d[f"imp_nodose_{k}"] = (stu & (d["ai_intensity"] == "") & (und == k)).astype(int)
    has_res = d["result_vs_usual"] != ""
    basis = d["result_basis"].where(d["result_basis"] != "", "unk")
    dose = np.where(~stu, "free", d["ai_intensity"].where(d["ai_intensity"] != "", "nodose"))
    for b in RES_BASES:
        for ds in RES_DOSES:
            for k in RES_CATS:
                d[f"res_{b}_{ds}_{k}"] = (has_res & (basis == b) & (dose == ds) & (d["result_vs_usual"] == k)).astype(int)
    for k in RES_CATS:
        d[f"res_nodose_{k}"] = (has_res & (dose == "nodose") & (d["result_vs_usual"] == k)).astype(int)
    d["_n"] = 1
    sumcols = (["_n", "_y", "_nt"] + [f"int_{i}" for i in INTENSITY] + IMP_COLS
               + [f"imp_nodose_{k}" for k in IMP_CATS] + RES_COLS + [f"res_nodose_{k}" for k in RES_CATS])
    g = d.groupby(["class", "cell", "week"], sort=True)
    out = g[sumcols].sum().reset_index()
    out = out.rename(columns={"_n": "n", "_y": "y", "_nt": "n_teacher"})
    pol = d[d.policy_change != ""].groupby(["class", "week"])["policy_change"].first()
    out["policy_change"] = [pol.get((c, w), "") for c, w in zip(out["class"], out["week"])]
    return out[TABLE_COLS]
