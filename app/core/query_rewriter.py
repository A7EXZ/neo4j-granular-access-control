import re
from dataclasses import dataclass, field
from typing import List

from app.core.cypher_analyzer import CypherAnalyzer, WRITE_BOUNDARY_RE
from app.core.policy_manager import PolicyManager


@dataclass
class RewriteResult:
    original_query: str
    rewritten_query: str
    user_id: str
    action: str
    target_labels: List[str] = field(default_factory=list)
    supported: bool = True
    blocked_reason: str | None = None
    applied_policies: List[dict] = field(default_factory=list)
    decision: str = "deny"


class QueryRewriter:
    def __init__(self, policy_manager: PolicyManager):
        self.policy_manager = policy_manager
        self.analyzer = CypherAnalyzer()
        self._rewrite_cache = {}

    def clear_cache(self):
        self._rewrite_cache.clear()

    def _extract_target_labels(self, raw_query: str) -> List[str]:
        return self.analyzer.extract_labels_with_antlr(raw_query)

    def _extract_target_variables(self, raw_query: str) -> List[tuple[str, str]]:
        return [(target.variable, target.label) for target in self.analyzer.extract_targets(raw_query)]

    def _classify_action(self, raw_query: str) -> str:
        return self.analyzer.classify_action(raw_query)

    def _build_filter(self, target_variable: str, patterns: List[str]) -> str:
        clauses = []
        for pattern in patterns:
            target_bound_pattern = pattern.replace("(target)", f"({target_variable})")
            clauses.append(
                f"EXISTS {{ MATCH (u:User {{id: $security_user_id}}) WHERE {target_bound_pattern} }}"
            )
        return " OR ".join(clauses)

    def _build_policy_filter(self, raw_query: str, user_id: str, action: str) -> tuple[str, List[str], List[dict]]:
        target_variables = self._extract_target_variables(raw_query)
        target_labels = [label for _, label in target_variables]
        security_filters = []
        applied_policies = []

        if action == "CREATE":
            for _, label in target_variables:
                policies = self.policy_manager.get_security_policies(user_id, [label], action)
                applied_policies.extend(policies)
                for policy in policies:
                    pattern = policy["pattern"]
                    if pattern.strip().lower() == "true":
                        security_filters.append("u.id = $security_user_id")
                    else:
                        security_filters.append(pattern.replace("(target)", "(u)"))
        else:
            for variable, label in target_variables:
                policies = self.policy_manager.get_security_policies(user_id, [label], action)
                applied_policies.extend(policies)
                patterns = [policy["pattern"] for policy in policies]
                if patterns:
                    security_filters.append(self._build_filter(variable, patterns))

        if not security_filters:
            return "false", target_labels, applied_policies

        return " OR ".join(f"({filter_part})" for filter_part in security_filters), target_labels, applied_policies

    def _inject_filter(self, raw_query: str, security_filter: str, action: str) -> str:
        if action == "CREATE":
            return self._prefix_create_guard(raw_query, security_filter)

        boundary_match = WRITE_BOUNDARY_RE.search(raw_query)
        if not boundary_match:
            where_match = re.search(r"\bWHERE\b", raw_query, flags=re.IGNORECASE)
            if where_match:
                return f"{raw_query} AND ({security_filter})"
            return f"{raw_query} WHERE ({security_filter})"

        before_boundary = raw_query[:boundary_match.start()].rstrip()
        boundary_clause = raw_query[boundary_match.start():].lstrip()
        where_match = re.search(r"\bWHERE\b", before_boundary, flags=re.IGNORECASE)

        if where_match:
            return f"{before_boundary} AND ({security_filter}) {boundary_clause}"
        return f"{before_boundary} WHERE ({security_filter}) {boundary_clause}"

    def _prefix_create_guard(self, raw_query: str, security_filter: str) -> str:
        create_match = re.search(r"\b(CREATE|MERGE)\b", raw_query, flags=re.IGNORECASE)
        if not create_match:
            return f"MATCH (u:User) WHERE false WITH u {raw_query}"

        before_create = raw_query[:create_match.start()].rstrip()
        create_clause = raw_query[create_match.start():].lstrip()
        user_guard = f"MATCH (u:User) WHERE ({security_filter}) WITH u"
        if before_create:
            return f"{before_create} {user_guard} {create_clause}"
        return f"{user_guard} {create_clause}"

    def rewrite_with_metadata(self, raw_query: str, user_id: str) -> RewriteResult:
        cache_key = (user_id, raw_query)
        if cache_key in self._rewrite_cache:
            return self._rewrite_cache[cache_key]

        analysis = self.analyzer.analyze(raw_query)

        if not analysis.supported:
            result = RewriteResult(
                original_query=raw_query,
                rewritten_query=(
                    "// BLOCKED BY SECURITY PROXY\n"
                    "MATCH (blocked:__SecurityProxyBlocked__) WHERE false RETURN blocked"
                ),
                user_id=user_id,
                action=analysis.action,
                target_labels=analysis.labels,
                supported=False,
                blocked_reason=analysis.blocked_reason,
                decision="block",
            )
            self._rewrite_cache[cache_key] = result
            return result

        security_filter, target_labels, applied_policies = self._build_policy_filter(raw_query, user_id, analysis.action)
        rewritten_query = self._inject_filter(raw_query, security_filter, analysis.action)
        decision = "allow" if applied_policies else "deny"

        result = RewriteResult(
            original_query=raw_query,
            rewritten_query=(
                f"// REWRITTEN BY SECURITY PROXY (ANTLR4 PARSED)\n"
                f"// Action: {analysis.action}; Target labels identified: {target_labels}\n"
                f"{rewritten_query}"
            ),
            user_id=user_id,
            action=analysis.action,
            target_labels=target_labels,
            applied_policies=applied_policies,
            decision=decision,
        )
        self._rewrite_cache[cache_key] = result
        return result

    def rewrite(self, raw_query: str, user_id: str) -> str:
        return self.rewrite_with_metadata(raw_query, user_id).rewritten_query
