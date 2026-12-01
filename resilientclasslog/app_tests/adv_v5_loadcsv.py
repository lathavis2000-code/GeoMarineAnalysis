"""TESTER helper: load a CSV with the Python research loader and print a JSON summary (used by adv_v5_app_data.mjs). SYNTHETIC test data only."""
import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from rcl.ingest import read_ai_class_log, HeaderError
try:
    d, rep = read_ai_class_log(sys.argv[1])
    out = dict(ok=True, kept=len(d), read=rep.n_rows_read, issues=rep.issues.to_dict("records"), classes=sorted(d["class"].unique().tolist()),
               notes=sorted(set(d["note"].tolist())), sessions=int(d.groupby(["class", "date"]).size().max()) if len(d) else 0, cols=len(d.columns),
               intens=d["ai_intensity"].tolist() if "ai_intensity" in d.columns else None)
except HeaderError as e:
    out = dict(ok=False, header_error=str(e)[:200])
print(json.dumps(out, default=str))
