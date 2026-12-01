"""Builds debug_v5/synth_v5_amended.py from src/rcl/synth_v5.py with the PROPOSED null-world amendment: u_c = 0 in the null world
(the random draw is still consumed so every other random number is unchanged). src/ is never edited. Import as `rcl.synth_v5_amended`
by putting debug_v5 on sys.path via debug_v5/amended.py."""
import re, pathlib
src = pathlib.Path("src/rcl/synth_v5.py").read_text()
old = "u_c = float(tr.normal(0, 0.5))"
assert src.count(old) == 1
new = "u_c = float(tr.normal(0, 0.5)) * (0.0 if null else 1.0)    # AMENDMENT A1 (proposed): no class baseline in the null world"
src = src.replace(old, new).replace("from .ingest", "from rcl.ingest").replace("from .schema", "from rcl.schema")
pathlib.Path("debug_v5/synth_v5_amended.py").write_text(src)
print("written")
