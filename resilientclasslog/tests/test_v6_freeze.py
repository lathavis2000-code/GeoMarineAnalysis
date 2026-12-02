"""Integrity freeze guard (docs/20b 15.7): tampering with any pinned file must block --final. Works on temp copies; never reads data_v6/eval of the repo."""
import json, os, shutil, sys
import pytest
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from rcl import cli


@pytest.fixture()
def tree(tmp_path):
    t = tmp_path / "r"
    shutil.copytree(os.path.join(ROOT, "src", "rcl"), t / "src" / "rcl", ignore=shutil.ignore_patterns("__pycache__"))
    (t / "docs").mkdir(); shutil.copy(os.path.join(ROOT, "docs", "20b_V6_PREREGISTRATION.md"), t / "docs")
    (t / "tests" / "golden_v6").mkdir(parents=True); shutil.copy(os.path.join(ROOT, "tests", "golden_v6", "golden_v6.json"), t / "tests" / "golden_v6")
    (t / "starter").mkdir(); shutil.copy(os.path.join(ROOT, cli.FREEZE_APP), t / "starter")
    (t / "results_v6" / "dev").mkdir(parents=True)
    ev = t / "data_v6" / "eval" / "seed_1"; ev.mkdir(parents=True); (ev / "a.csv").write_text("x\n")
    cli.write_freeze(str(t))
    return t


def test_real_freeze_matches_repo():
    cli.check_freeze(ROOT)                      # src, 20b, golden, page scripts (no registered data listing here)


def test_clean_copy_passes(tree):
    cli.check_freeze(str(tree), data=True)


def _bump(path, old=None, new=None):
    s = open(path, encoding="utf8").read(); open(path, "w", encoding="utf8").write(s.replace(old, new, 1) if old else s + "\n# x\n")


def test_src_edit_blocks(tree):
    _bump(tree / "src" / "rcl" / "forecast_v6.py")
    with pytest.raises(SystemExit, match="forecast_v6.py changed"):
        cli.check_freeze(str(tree))


def test_new_src_file_blocks(tree):
    (tree / "src" / "rcl" / "extra_v6.py").write_text("x = 1\n")
    with pytest.raises(SystemExit, match="new src"):
        cli.check_freeze(str(tree))


def test_doc_edit_blocks(tree):
    _bump(tree / "docs" / "20b_V6_PREREGISTRATION.md")
    with pytest.raises(SystemExit, match="20b"):
        cli.check_freeze(str(tree))


def test_golden_edit_blocks(tree):
    _bump(tree / "tests" / "golden_v6" / "golden_v6.json")
    with pytest.raises(SystemExit, match="golden"):
        cli.check_freeze(str(tree))


def test_app_script_edit_blocks_but_registered_block_is_free(tree):
    page = tree / cli.FREEZE_APP
    _bump(page, "VERDICT: { use: null, imp: null, heavy: null }", 'VERDICT: { use: "KEEP-EXPERIMENTAL", imp: null, heavy: null }')
    cli.check_freeze(str(tree))                 # the registered block may be edited after the run
    _bump(page, "F_weeks: 2,", "F_weeks: 3,")
    with pytest.raises(SystemExit, match="rcl6-constants"):
        cli.check_freeze(str(tree))


def test_eval_listing_and_second_run_block(tree):
    (tree / "data_v6" / "eval" / "seed_1" / "b.csv").write_text("y\n")
    with pytest.raises(SystemExit, match="listing"):
        cli.check_freeze(str(tree), data=True)
    os.remove(tree / "data_v6" / "eval" / "seed_1" / "b.csv"); cli.check_freeze(str(tree), data=True)
    (tree / "results_v6" / "final").mkdir(); (tree / "results_v6" / "final" / "x").write_text("1")
    with pytest.raises(SystemExit, match="already exists"):
        cli.check_freeze(str(tree), data=True)


def test_missing_freeze_blocks(tree):
    os.remove(tree / cli.FREEZE_REL)
    with pytest.raises(SystemExit, match="does not exist"):
        cli.check_freeze(str(tree))
