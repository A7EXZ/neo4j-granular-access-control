from app.core.query_rewriter import QueryRewriter


class FakePolicyManager:
    def __init__(self, patterns_by_label):
        self.patterns_by_label = patterns_by_label
        self.calls = []

    def get_security_policies(self, user_id, target_labels, action="READ"):
        self.calls.append((user_id, target_labels, action))
        policies = []
        for label in target_labels:
            patterns = []
            patterns.extend(self.patterns_by_label.get((action, label), []))
            patterns.extend(self.patterns_by_label.get(label, []))
            for index, pattern in enumerate(patterns, start=1):
                policies.append(
                    {
                        "name": f"{action}_{label}_{index}",
                        "action": action,
                        "target_label": label,
                        "pattern": pattern,
                    }
                )
        return policies


def test_rewriter_injects_security_patterns_for_target_label():
    policy_manager = FakePolicyManager(
        {
            "Document": [
                "(u)-[:WORKS_ON]->(:Project)-[:HAS_ACCESS_TO]->(target)",
            ],
        }
    )
    rewriter = QueryRewriter(policy_manager)

    modified = rewriter.rewrite("MATCH (d:Document) RETURN d", "user_123")

    assert "REWRITTEN BY SECURITY PROXY" in modified
    assert "Target labels identified: ['Document']" in modified
    assert "(u)-[:WORKS_ON]->(:Project)-[:HAS_ACCESS_TO]->(d)" in modified
    assert "$security_user_id" in modified
    assert "MATCH (d:Document) WHERE" in modified
    assert "RETURN d" in modified
    assert policy_manager.calls == [("user_123", ["Document"], "READ")]


def test_rewriter_fails_closed_when_no_policy_found():
    policy_manager = FakePolicyManager({})
    rewriter = QueryRewriter(policy_manager)

    modified = rewriter.rewrite("MATCH (d:Document) RETURN d", "unknown_user")

    assert "WHERE (false)" in modified
    assert "RETURN d" in modified


def test_rewriter_appends_security_filter_to_existing_where():
    policy_manager = FakePolicyManager(
        {
            "Document": [
                "(u)-[:WORKS_ON]->(:Project)-[:HAS_ACCESS_TO]->(target)",
            ],
        }
    )
    rewriter = QueryRewriter(policy_manager)

    modified = rewriter.rewrite("MATCH (d:Document) WHERE d.type = 'Technical' RETURN d", "user_123")

    assert "WHERE d.type = 'Technical' AND" in modified
    assert "(u)-[:WORKS_ON]->(:Project)-[:HAS_ACCESS_TO]->(d)" in modified


def test_rewriter_classifies_create_and_adds_create_guard():
    policy_manager = FakePolicyManager({("CREATE", "Document"): ["true"]})
    rewriter = QueryRewriter(policy_manager)

    modified = rewriter.rewrite("CREATE (d:Document {id: 'D_NEW'}) RETURN d", "user_123")

    assert "Action: CREATE" in modified
    assert "MATCH (u:User) WHERE ((u.id = $security_user_id)) WITH u CREATE" in modified


def test_rewriter_blocks_unsupported_queries():
    policy_manager = FakePolicyManager({})
    rewriter = QueryRewriter(policy_manager)

    result = rewriter.rewrite_with_metadata("CALL db.labels()", "user_123")

    assert result.supported is False
    assert result.blocked_reason == "Unsupported Cypher construct"
    assert "__SecurityProxyBlocked__" in result.rewritten_query


def test_rewriter_blocks_optional_match_as_unsupported():
    policy_manager = FakePolicyManager({"Document": ["(u)-[:WORKS_ON]->(:Project)-[:HAS_ACCESS_TO]->(target)"]})
    rewriter = QueryRewriter(policy_manager)

    result = rewriter.rewrite_with_metadata("OPTIONAL MATCH (d:Document) RETURN d", "user_123")

    assert result.supported is False
    assert result.decision == "block"


def test_rewriter_extracts_first_label_from_multi_label_node():
    policy_manager = FakePolicyManager({"Document": ["(u)-[:WORKS_ON]->(:Project)-[:HAS_ACCESS_TO]->(target)"]})
    rewriter = QueryRewriter(policy_manager)

    result = rewriter.rewrite_with_metadata("MATCH (d:Document:Confidential) RETURN d", "user_123")

    assert result.target_labels == ["Document"]
