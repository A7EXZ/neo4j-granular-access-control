from typing import List
from neo4j import GraphDatabase
from app.config import Settings

class PolicyManager:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.driver = None
        self._policy_cache = {}

    def _get_driver(self):
        if self.driver is None:
            self.driver = GraphDatabase.driver(
                self.settings.NEO4J_URI_POLICY,
                auth=(self.settings.NEO4J_USER_POLICY, self.settings.NEO4J_PASSWORD_POLICY),
            )
        return self.driver

    def get_security_patterns(self, user_id: str, target_labels: List[str], action: str = "READ") -> List[str]:
        """
        Запрашивает разрешенные графовые паттерны из Графа Политик.
        """
        return [policy["pattern"] for policy in self.get_security_policies(user_id, target_labels, action)]

    def get_security_policies(self, user_id: str, target_labels: List[str], action: str = "READ") -> List[dict]:
        policies = []
        
        # Если меток нет, политики не применяются
        if not target_labels:
            return []

        cache_key = (user_id, tuple(sorted(target_labels)), action.upper())
        if cache_key in self._policy_cache:
            return self._policy_cache[cache_key]

        query = """
        MATCH (u:User {id: $user_id})-[:HAS_ROLE]->(:Role)-[:ALLOWS]->(p:Policy),
              (p)-[:APPLIES_TO]->(t:Target),
              (p)-[:REQUIRES_PATTERN]->(pat:Pattern)
        WHERE t.label IN $target_labels
          AND coalesce(p.action, 'READ') = $action
        RETURN
            p.name AS policy_name,
            coalesce(p.action, 'READ') AS action,
            t.label AS target_label,
            pat.cypher_fragment AS fragment
        """
        
        try:
            with self._get_driver().session() as session:
                result = session.run(
                    query,
                    user_id=user_id,
                    target_labels=target_labels,
                    action=action.upper(),
                )
                for record in result:
                    policies.append(
                        {
                            "name": record["policy_name"],
                            "action": record["action"],
                            "target_label": record["target_label"],
                            "pattern": record["fragment"],
                        }
                    )
        except Exception as e:
            print(f"[PolicyManager] Ошибка при запросе политик: {e}")
            # В случае ошибки БД возвращаем пустой список (безопасный отказ)
            return []
            
        self._policy_cache[cache_key] = policies
        return policies

    def clear_cache(self):
        self._policy_cache.clear()

    def close(self):
        if self.driver is not None:
            self.driver.close()
            self.driver = None
        self.clear_cache()
