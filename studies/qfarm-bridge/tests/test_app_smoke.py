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


def test_graph_tab_shows_five_cards_with_per_field_coverage_and_evidence_labels():
    at = AppTest.from_file(APP, default_timeout=180).run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("papers" in s.value for s in at.subheader)
    badges = [s.value for s in at.success]
    assert sum("Source quotes for" in b for b in badges) == 5       # every node has some evidence
    assert "Source quotes for 6/9 fields" in badges                   # PDH paper
    assert "Source quotes for 7/9 fields" in badges                   # Oh et al.
    captions = " ".join(c.value for c in at.caption)
    assert "📄 Paper" in captions and "🎤 Seminar" in captions
    assert "🖼 Slide" in captions and "📎 (abstract only)" in captions
    assert "bottlenecks.open_bottleneck" in captions                  # uncovered fields are listed
    assert any("SPECULATION" in i.value and "DERIVED HERE" in i.value for i in at.info)


def test_pdh_tab_shows_the_systematic_error_table():
    at = AppTest.from_file(APP, default_timeout=180).run()
    rows = [str(t.value) for t in at.table]
    assert any("Scissors quadrature" in r and "scale only" in r for r in rows)
    assert any("Heterodyne carrier phase" in r for r in rows)


def test_simulator_banner_gives_the_scale_of_the_papers_phase_noise():
    at = AppTest.from_file(APP, default_timeout=180).run()
    assert any("1–2°" in w.value and "0.5 rad" in w.value for w in at.warning)
