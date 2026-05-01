import asyncio
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from app.main import execute_cypher
from app.models.request_models import CypherQueryRequest


DEMO_CASES = [
    ("Alice reads project documents", "alice_it", "MATCH (d:Document) RETURN d.title AS title ORDER BY title"),
    ("Bob reads HR documents", "bob_hr", "MATCH (d:Document) RETURN d.title AS title ORDER BY title"),
    ("Unknown user is denied", "unknown_user", "MATCH (d:Document) RETURN d.title AS title ORDER BY title"),
    ("CALL is blocked", "boss_ceo", "CALL db.labels()"),
    ("Explain Alice access", "alice_it", "MATCH (d:Document {id: 'D1'}) RETURN d.title AS title", True),
]


async def main():
    for case in DEMO_CASES:
        name, user_id, query, *rest = case
        explain = bool(rest[0]) if rest else False
        response = await execute_cypher(
            CypherQueryRequest(query=query, dry_run=explain, explain=explain),
            x_user_id=user_id,
        )
        print(f"\n=== {name} ===")
        print(f"user={user_id} action={response.action} decision={response.decision} status={response.status}")
        if response.explanation:
            print(f"explanation={response.explanation}")
        if response.records:
            print(f"records={response.records}")
        else:
            print("records=[]")


if __name__ == "__main__":
    asyncio.run(main())
