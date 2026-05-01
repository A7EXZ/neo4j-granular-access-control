import argparse
import asyncio
import csv
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from app.main import execute_cypher, policy_manager, query_rewriter
from app.core.auth import create_jwt
from app.models.request_models import CypherQueryRequest
from init_complex_data import init_complex_db
from scripts.export_scenario_matrix import SCENARIO_CLASSIFICATION
from tests.scenario_catalog import SCENARIOS


def extract_titles(records):
    return [record["title"] for record in records if "title" in record]


def check_scenario(scenario, response):
    if "expected_status" in scenario and response.status != scenario["expected_status"]:
        return False, f"status={response.status}, expected={scenario['expected_status']}"

    if "expected_titles" in scenario:
        actual_titles = extract_titles(response.records)
        if actual_titles != scenario["expected_titles"]:
            return False, f"titles={actual_titles}, expected={scenario['expected_titles']}"

    if "expected_result_count" in scenario and response.result_count != scenario["expected_result_count"]:
        return False, f"result_count={response.result_count}, expected={scenario['expected_result_count']}"

    if "expected_nodes_deleted" in scenario:
        actual_deleted = response.counters.get("nodes_deleted", 0)
        if actual_deleted != scenario["expected_nodes_deleted"]:
            return False, f"nodes_deleted={actual_deleted}, expected={scenario['expected_nodes_deleted']}"

    return True, ""


async def run_scenario(scenario):
    request = CypherQueryRequest(
        query=scenario["query"],
        parameters=scenario.get("parameters", {}),
        dry_run=scenario.get("dry_run", False),
    )
    authorization = None
    if scenario.get("jwt_user_id"):
        authorization = f"Bearer {create_jwt(scenario['jwt_user_id'])}"
    response = await execute_cypher(request, x_user_id=scenario["user_id"], authorization=authorization)
    ok, details = check_scenario(scenario, response)
    return response, ok, details


async def main():
    parser = argparse.ArgumentParser(description="Run diploma stage II security scenarios.")
    parser.add_argument("--output", default="artifacts/scenario_results.csv")
    parser.add_argument("--reset-each", action="store_true", help="Reinitialize Neo4j before every scenario.")
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    if not args.reset_each:
        init_complex_db()
        policy_manager.clear_cache()
        query_rewriter.clear_cache()

    for scenario in SCENARIOS:
        if args.reset_each:
            init_complex_db()
            policy_manager.clear_cache()
            query_rewriter.clear_cache()

        response, ok, details = await run_scenario(scenario)
        category, expected_action, purpose = SCENARIO_CLASSIFICATION[scenario["id"]]
        rows.append(
            {
                "id": scenario["id"],
                "name": scenario["name"],
                "category": category,
                "purpose": purpose,
                "user_id": scenario["user_id"],
                "action": response.action,
                "expected_action": expected_action,
                "status": response.status,
                "result_count": response.result_count,
                "nodes_deleted": response.counters.get("nodes_deleted", 0),
                "transformation_time_ms": f"{response.transformation_time_ms:.3f}",
                "execution_time_ms": "" if response.execution_time_ms is None else f"{response.execution_time_ms:.3f}",
                "passed": ok,
                "details": details,
            }
        )
        marker = "PASS" if ok else "FAIL"
        print(f"{marker} {scenario['id']} {scenario['name']}")
        if details:
            print(f"  {details}")

    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    failed = [row for row in rows if not row["passed"]]
    print(f"\nSaved results to {output_path}")
    print(f"Passed: {len(rows) - len(failed)} / {len(rows)}")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
