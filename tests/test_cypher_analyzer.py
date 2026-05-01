from app.core.cypher_analyzer import CypherAnalyzer


def test_analyzer_detects_action_and_target_labels():
    analysis = CypherAnalyzer().analyze("MATCH (d:Document:Confidential) RETURN d")

    assert analysis.supported is True
    assert analysis.action == "READ"
    assert analysis.labels == ["Document"]
    assert analysis.targets[0].labels == ["Document", "Confidential"]


def test_analyzer_blocks_unsupported_construct():
    analysis = CypherAnalyzer().analyze("OPTIONAL MATCH (d:Document) RETURN d")

    assert analysis.supported is False
    assert analysis.blocked_reason == "Unsupported Cypher construct"
