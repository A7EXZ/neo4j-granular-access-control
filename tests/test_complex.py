from app.core.query_rewriter import QueryRewriter


class ScenarioPolicyManager:
    def get_security_policies(self, user_id, target_labels, action="READ"):
        if action != "READ":
            return []

        if "Document" not in target_labels:
            return []

        if user_id == "boss_ceo":
            return [{"name": "ExecRead", "action": action, "target_label": "Document", "pattern": "(u)-[:MANAGES]->(:Project)-[:HAS_ACCESS_TO]->(target)"}]

        if user_id in {"alice_it", "bob_hr", "charlie_fin"}:
            return [{"name": "DevRead", "action": action, "target_label": "Document", "pattern": "(u)-[:WORKS_ON]->(:Project)-[:HAS_ACCESS_TO]->(target)"}]

        return []


def test_complex_scenarios_are_rewritten_by_user_role():
    rewriter = QueryRewriter(ScenarioPolicyManager())

    developer_query = rewriter.rewrite("MATCH (d:Document) RETURN d.title", "alice_it")
    executive_query = rewriter.rewrite("MATCH (d:Document) RETURN d.title", "boss_ceo")
    unknown_query = rewriter.rewrite("MATCH (d:Document) RETURN d.title", "unknown_user")

    assert "(u)-[:WORKS_ON]->(:Project)-[:HAS_ACCESS_TO]->(d)" in developer_query
    assert "(u)-[:MANAGES]->(:Project)-[:HAS_ACCESS_TO]->(d)" in executive_query
    assert "WHERE (false)" in unknown_query
