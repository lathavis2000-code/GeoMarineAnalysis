"""Write results_v6/dev/freeze.json (docs/20b 15.7). Reads only src/, docs/20b, the golden file, the page, and the DIRECTORY LISTING of data_v6/eval (no registered file is opened)."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from rcl.cli import write_freeze
pins = write_freeze(ROOT, registered_manifest="cb8285080f7b65c13bab3e12a5bae83593e0b72ab28aed320ba6e11fe499e1e7")
print("freeze written:", len(pins["src_sha256"]), "src files; 20b", pins["doc_20b_sha256"][:12], "; listing", pins["eval_listing"])
