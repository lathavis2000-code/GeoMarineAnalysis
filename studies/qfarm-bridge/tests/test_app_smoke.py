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


def test_simulator_controls_live_in_the_tab_not_the_sidebar():
    at = AppTest.from_file(APP, default_timeout=180).run()
    assert len(at.sidebar.slider) == 0 and len(at.sidebar.number_input) == 0


def test_metric_delta_arrow_direction_matches_the_numbers():
    at = AppTest.from_file(APP, default_timeout=180).run()
    by_label = {m.label: m for m in at.metric}
    classical = float(by_label["Classical (at max drift)"].value)
    for label in ("Squeezed + standard homodyne", "Squeezed + pilot-tone lock"):
        m = by_label[label]
        lower = float(m.value) < classical
        assert m.delta.startswith("-" if lower else "+"), (label, m.value, m.delta)
        assert m.delta.endswith("% MSE vs classical")


def test_classical_and_squeezed_tiles_show_the_closed_form():
    import physics as P

    at = AppTest.from_file(APP, default_timeout=180).run()
    by_label = {m.label: m for m in at.metric}
    r = P.squeeze_r_from_db(9.5)
    classical = P.mse_single_shot_analytic(0.05, 0.0, 0.05, 0.35)
    squeezed = P.mse_single_shot_analytic(0.05, r, 0.05, 0.35)
    assert by_label["Classical (at max drift)"].value == f"{classical:.2e}"
    assert by_label["Squeezed + standard homodyne"].value == f"{squeezed:.2e}"
    assert by_label["Squeezed + standard homodyne"].delta == P.mse_change_text(squeezed, classical)


def test_graph_tab_labels_papers_and_shows_per_field_coverage():
    at = AppTest.from_file(APP, default_timeout=180).run()
    assert any("papers" in s.value for s in at.subheader)
    assert any("Source quotes for 6/9 fields" in s.value for s in at.success)
    captions = " ".join(c.value for c in at.caption)
    assert "📄 Paper" in captions and "🎤 Seminar" in captions
    assert "platform.modality" in captions                      # the fields still without a quote are listed
    assert any("UNVERIFIED PREMISE" in i.value for i in at.info)
