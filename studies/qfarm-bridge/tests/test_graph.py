import pytest
from pydantic import ValidationError

import knowledge_graph as K


def test_default_graph_is_valid_and_honest_about_provenance():
    g = K.GRAPH
    assert [n.seminar_id for n in g.nodes if n.verified] == [K.PDH_PAPER_NODE.seminar_id]
    assert not K.KOLLAR_NODE.verified and not K.JIANG_NODE.verified
    assert g.links[0].asserted_by == "app_author"    # the bridge is the author's inference
    solver = g.node(g.links[0].solver_id)
    assert solver.verified and "Kollár" in solver.speaker


def test_evidence_entries_point_at_the_paper_and_carry_quotes():
    ev = K.PDH_PAPER_NODE.evidence
    assert len(ev) >= 3
    assert all(e.source_url == K.PDH_URL and e.quote and e.locator for e in ev)


def test_talk_node_flags_that_the_paper_does_not_support_it():
    assert "does not mention Floquet" in K.KOLLAR_NODE.notes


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


def test_evidence_marks_node_verified():
    n = K.JIANG_NODE.model_copy(update={"evidence": [K.Evidence(source_url="https://example.org/paper")]})
    assert n.verified
    with pytest.raises(ValidationError):
        K.Evidence()  # source_url is required


def test_asserted_by_is_restricted():
    with pytest.raises(ValidationError):
        K.BottleneckLink(solver_id="a", target_id="b", asserted_by="llm", rationale="r")


def test_link_rationale_flags_unverified_premise_and_derived_claim():
    r = K.GRAPH.links[0].rationale
    assert "UNVERIFIED PREMISE" in r and "DERIVED HERE" in r
    assert not K.GRAPH.node(K.GRAPH.links[0].target_id).verified   # the premise really is unverified


def test_node_kinds():
    assert K.PDH_PAPER_NODE.kind == "paper"
    assert K.KOLLAR_NODE.kind == "seminar" and K.JIANG_NODE.kind == "seminar"


def test_evidence_is_per_field_not_per_node():
    n = K.PDH_PAPER_NODE
    assert set(n.supported_fields) == {
        "platform.degrees_of_freedom", "formalism.hamiltonian_type", "formalism.symmetries_or_invariants",
        "bottlenecks.dominant_errors", "bottlenecks.solved_bottleneck", "bottlenecks.open_bottleneck",
    }
    assert set(n.unsupported_fields) == {"platform.modality", "platform.regime", "formalism.key_operators"}
    assert set(n.supported_fields) | set(n.unsupported_fields) == set(K.TRACKED_FIELDS)
    # unverified nodes support nothing
    assert K.KOLLAR_NODE.supported_fields == [] and K.JIANG_NODE.supported_fields == []


def test_every_quote_supports_at_least_one_field():
    assert all(e.supports for e in K.PDH_PAPER_NODE.evidence)


def test_unknown_supported_field_rejected():
    with pytest.raises(ValidationError):
        K.Evidence(source_url="https://example.org", supports=["platform.colour"])


def test_talk_note_does_not_overclaim_from_one_search():
    assert "weak evidence" in K.KOLLAR_NODE.notes
