import csv
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict


class AuditLogger:
    def __init__(self, path: str = "artifacts/audit_log.csv"):
        self.path = Path(path)
        self.fieldnames = [
            "timestamp",
            "user_id",
            "action",
            "decision",
            "status",
            "target_labels",
            "policies",
            "query_hash",
            "result_count",
            "transformation_time_ms",
            "execution_time_ms",
        ]

    def log(self, event: Dict[str, Any]):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        write_header = not self.path.exists()
        with self.path.open("a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=self.fieldnames)
            if write_header:
                writer.writeheader()
            writer.writerow({field: event.get(field, "") for field in self.fieldnames})


def query_hash(query: str) -> str:
    return hashlib.sha256(query.encode("utf-8")).hexdigest()[:16]


def timestamp_utc() -> str:
    return datetime.now(timezone.utc).isoformat()
