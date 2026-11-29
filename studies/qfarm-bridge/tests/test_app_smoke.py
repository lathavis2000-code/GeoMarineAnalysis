"""Run the Streamlit app headlessly and fail on any exception (needs streamlit + matplotlib)."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
pytest.importorskip("matplotlib")
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_app_renders_without_exceptions_and_shows_expected_metrics():
    at = AppTest.from_file(APP, default_timeout=180).run()
    assert not at.exception, [e.value for e in at.exception]
    labels = [m.label for m in at.metric]
    assert any("Heterodyne carrier" in l for l in labels)
    assert any("PDH" in l for l in labels)
    assert any("Scissors" in l for l in labels)
