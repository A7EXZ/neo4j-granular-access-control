import csv
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from app.config import settings
from neo4j import GraphDatabase


QUERY = """
MATCH (r:Role)-[:ALLOWS]->(p:Policy)-[:APPLIES_TO]->(t:Target),
      (p)-[:REQUIRES_PATTERN]->(pat:Pattern)
RETURN
    r.name AS role,
    p.name AS policy,
    p.action AS action,
    t.label AS target,
    pat.cypher_fragment AS pattern
ORDER BY action, role, policy
"""


def main():
    output_dir = ROOT_DIR / "artifacts"
    output_dir.mkdir(exist_ok=True)
    csv_path = output_dir / "policy_matrix.csv"
    md_path = output_dir / "policy_matrix.md"

    driver = GraphDatabase.driver(
        settings.NEO4J_URI_DATA,
        auth=(settings.NEO4J_USER_DATA, settings.NEO4J_PASSWORD_DATA),
    )
    try:
        with driver.session() as session:
            rows = [record.data() for record in session.run(QUERY)]
    finally:
        driver.close()

    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    with md_path.open("w", encoding="utf-8") as file:
        file.write("# Матрица политик безопасности\n\n")
        file.write("| Роль | Политика | Действие | Target | Graph pattern |\n")
        file.write("|---|---|---|---|---|\n")
        for row in rows:
            file.write(
                f"| {row['role']} | {row['policy']} | {row['action']} | "
                f"{row['target']} | `{row['pattern']}` |\n"
            )

    print(f"Saved {csv_path}")
    print(f"Saved {md_path}")


if __name__ == "__main__":
    main()
