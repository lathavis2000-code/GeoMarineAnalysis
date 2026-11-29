import pytest
from pydantic import ValidationError

import knowledge_graph as K

PAPERS = {"arxiv_2512_03138_pdh_readout", "arxiv_2608_21512_robust_cavity_metrology",
          "arxiv_2402_18809_oh_displacement_channel"}
SEMINARS = {"qfarm_2026_11_11_kollar", "qfarm_2026_11_04_jiang"}


def test_default_graph_is_valid_with_five_nodes():
    g = K.GRAPH
    assert {n.seminar_id for n in g.nodes} == PAPERS | SEMINARS
    assert g.links[0].asserted_by == "app_author"        # the bridge is the author's inference
    assert g.node(g.links[0].solver_id).kind == "paper"


def test_node_kinds():
    for n in K.GRAPH.nodes:
        assert n.kind == ("paper" if n.seminar_id in PAPERS else "seminar")


def test_every_node_has_evidence_but_none_claims_full_coverage():
    for n in K.GRAPH.nodes:
        assert n.verified, n.seminar_id
        assert n.unsupported_fields, f"{n.seminar_id} claims every field is sourced"
        assert set(n.supported_fields) | set(n.unsupported_fields) == set(K.TRACKED_FIELDS)


def test_evidence_types_match_the_kind_of_source():
    for n in K.GRAPH.nodes:
        types = {e.evidence_type for e in n.evidence}
        if n.kind == "seminar":
            assert types == {"slide_screenshot"}, n.seminar_id
            assert all(e.source_url.startswith("https://www.youtube.com/watch?v=") for e in n.evidence)
            assert all("screenshot supplied by user" in e.locator for e in n.evidence)
        else:
            assert types <= {"paper_text", "paper_abstract"}, n.seminar_id


def test_abstract_only_paper_is_labelled_as_such():
    assert {e.evidence_type for e in K.ROBUST_PAPER_NODE.evidence} == {"paper_abstract"}
    assert "Only the abstract was read" in K.ROBUST_PAPER_NODE.notes


def test_pdh_paper_coverage_is_exactly_six_of_nine():
    n = K.PDH_PAPER_NODE
    assert set(n.supported_fields) == {
        "platform.degrees_of_freedom", "formalism.hamiltonian_type", "formalism.symmetries_or_invariants",
        "bottlenecks.dominant_errors", "bottlenecks.solved_bottleneck", "bottlenecks.open_bottleneck",
    }
    assert set(n.unsupported_fields) == {"platform.modality", "platform.regime", "formalism.key_operators"}


def test_every_quote_supports_at_least_one_field_and_has_a_locator():
    for n in K.GRAPH.nodes:
        for e in n.evidence:
            assert e.supports and e.quote and e.locator, (n.seminar_id, e)


def test_unsupported_open_bottlenecks_are_marked_not_invented():
    for n in (K.KOLLAR_NODE, K.JIANG_NODE, K.OH_PAPER_NODE, K.ROBUST_PAPER_NODE):
        assert n.bottlenecks.open_bottleneck == K.NOT_ESTABLISHED
        assert "bottlenecks.open_bottleneck" in n.unsupported_fields


def test_jiang_card_no_longer_asserts_lo_phase_fragility():
    j = K.JIANG_NODE
    blob = " ".join([j.bottlenecks.open_bottleneck, j.bottlenecks.solved_bottleneck, *j.bottlenecks.dominant_errors])
    assert "LO_phase" not in blob and "fragility" not in blob
    assert "app author's premise" in j.notes and "robust" in j.notes


def test_kollar_card_drops_unsupported_transcription():
    k = K.KOLLAR_NODE
    blob = " ".join([*k.bottlenecks.dominant_errors, *k.formalism.symmetries_or_invariants])
    for gone in ("1/f_flux_phase_drift", "cavity_loss_kappa", "synthetic_dimension_winding"):
        assert gone not in blob
        assert gone in k.notes
    # the dominant errors are exactly the slide table's columns
    assert k.bottlenecks.dominant_errors == ["global_phase", "modulation_phase", "sideband_imbalance",
                                              "path_length_fluctuations"]


def test_talk_titles_match_the_channel_listing():
    assert K.KOLLAR_NODE.title == "Modulated Circuit-QED Systems"
    assert K.JIANG_NODE.title == "Entanglement-Enhanced Learning"


def test_link_rationale_is_labelled_speculation_and_derivation():
    r = K.GRAPH.links[0].rationale
    assert "SPECULATION" in r and "DERIVED HERE" in r
    assert "robust" in r and "no phase term" in r          # why the premise is not taken from the sources


def test_oh_paper_phase_noise_note_states_its_limits():
    n = K.OH_PAPER_NODE.notes
    assert "1 and 2 degrees" in n and "not on a local-oscillator drift" in n


def test_link_to_unknown_node_rejected():
    bad = K.BottleneckLink(solver_id="x", target_id=K.JIANG_NODE.seminar_id, asserted_by="speaker", rationale="r")
    with pytest.raises(ValidationError):
        K.KnowledgeGraph(nodes=[K.JIANG_NODE], links=[bad])


def test_self_link_and_duplicate_ids_rejected():
    self_link = K.BottleneckLink(solver_id=K.JIANG_NODE.seminar_id, target_id=K.JIANG_NODE.seminar_id,
                                 asserted_by="speaker", rationale="r")
    with pytest.raises(ValidationError):
        K.KnowledgeGraph(nodes=[K.JIANG_NODE], links=[self_link])
    with pytest.raises(ValidationError):
        K.KnowledgeGraph(nodes=[K.JIANG_NODE, K.JIANG_NODE])


def test_evidence_makes_a_node_verified_and_requires_a_source():
    bare = K.JIANG_NODE.model_copy(update={"evidence": []})
    assert not bare.verified and bare.supported_fields == []
    assert bare.model_copy(update={"evidence": [K.Evidence(source_url="https://example.org/paper")]}).verified
    with pytest.raises(ValidationError):
        K.Evidence()  # source_url is required


def test_asserted_by_is_restricted():
    with pytest.raises(ValidationError):
        K.BottleneckLink(solver_id="a", target_id="b", asserted_by="llm", rationale="r")


def test_unknown_supported_field_and_evidence_type_rejected():
    with pytest.raises(ValidationError):
        K.Evidence(source_url="https://example.org", supports=["platform.colour"])
    with pytest.raises(ValidationError):
        K.Evidence(source_url="https://example.org", evidence_type="rumour")
