from time import perf_counter
from typing import Any, Dict, List, Tuple

from neo4j import GraphDatabase
from neo4j.graph import Node, Relationship, Path

from app.config import Settings


class QueryExecutor:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.driver = None

    def _get_driver(self):
        if self.driver is None:
            self.driver = GraphDatabase.driver(
                self.settings.NEO4J_URI_DATA,
                auth=(self.settings.NEO4J_USER_DATA, self.settings.NEO4J_PASSWORD_DATA),
            )
        return self.driver

    def execute(self, query: str, parameters: Dict[str, Any] | None = None) -> Tuple[List[Dict[str, Any]], Dict[str, int], float]:
        started_at = perf_counter()
        with self._get_driver().session() as session:
            result = session.run(query, parameters or {})
            records = [self._serialize_record(record.data()) for record in result]
            summary = result.consume()

        elapsed_ms = (perf_counter() - started_at) * 1000
        counters = self._serialize_counters(summary.counters)
        return records, counters, elapsed_ms

    def close(self):
        if self.driver is not None:
            self.driver.close()
            self.driver = None

    def _serialize_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        return {key: self._serialize_value(value) for key, value in record.items()}

    def _serialize_value(self, value: Any) -> Any:
        if isinstance(value, Node):
            return {
                "element_id": value.element_id,
                "labels": sorted(value.labels),
                "properties": dict(value),
            }
        if isinstance(value, Relationship):
            return {
                "element_id": value.element_id,
                "type": value.type,
                "start_node": value.start_node.element_id,
                "end_node": value.end_node.element_id,
                "properties": dict(value),
            }
        if isinstance(value, Path):
            return {
                "nodes": [self._serialize_value(node) for node in value.nodes],
                "relationships": [self._serialize_value(rel) for rel in value.relationships],
            }
        if isinstance(value, list):
            return [self._serialize_value(item) for item in value]
        if isinstance(value, dict):
            return {key: self._serialize_value(item) for key, item in value.items()}
        return value

    def _serialize_counters(self, counters) -> Dict[str, int]:
        return {
            "nodes_created": counters.nodes_created,
            "nodes_deleted": counters.nodes_deleted,
            "relationships_created": counters.relationships_created,
            "relationships_deleted": counters.relationships_deleted,
            "properties_set": counters.properties_set,
            "labels_added": counters.labels_added,
            "labels_removed": counters.labels_removed,
        }
