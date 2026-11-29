import pytest
from pydantic import ValidationError

import knowledge_graph as K


def test_default_graph_is_valid_and_honest_about_provenance():
    g = K.GRAPH
    assert all(not n.verified for n in g.nodes)       # nothing claims to be checked yet
    assert g.links[0].asserted_by == "app_author"    # the bridge is the author's inference
    assert g.node(g.links[0].solver_id).speaker.startswith("Alicia")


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
