import argparse
import asyncio
import csv
import sys
from pathlib import Path
from statistics import mean, median

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from app.main import execute_cypher, policy_manager, query_rewriter
from app.models.request_models import CypherQueryRequest
from init_synthetic_data import PROFILES, init_synthetic_db


QUERIES = [
    {
        "name": "read_all_accessible",
        "user_id": "synthetic_user_0",
        "query": "MATCH (d:Document) RETURN d.id AS id ORDER BY id",
    },
    {
        "name": "selective_type_filter",
        "user_id": "synthetic_user_0",
        "query": "MATCH (d:Document) WHERE d.type = 'Technical' RETURN d.id AS id ORDER BY id",
    },
    {
        "name": "point_lookup_denied",
        "user_id": "synthetic_user_0",
        "query": "MATCH (d:Document {id: 'SD_1'}) RETURN d.id AS id",
    },
]


async def measure(query, user_id, iterations):
    times = []
    counts = []
    for _ in range(iterations):
        response = await execute_cypher(
            CypherQueryRequest(query=query, audit=False),
            x_user_id=user_id,
        )
        total_ms = (response.transformation_time_ms or 0.0) + (response.execution_time_ms or 0.0)
        times.append(total_ms)
        counts.append(response.result_count)
    return {
        "mean_ms": mean(times),
        "median_ms": median(times),
        "min_ms": min(times),
        "max_ms": max(times),
        "result_count": counts[-1] if counts else 0,
    }


async def main():
    parser = argparse.ArgumentParser(description="Run scaling benchmark on synthetic graphs.")
    parser.add_argument("--profiles", nargs="+", choices=sorted(PROFILES), default=["small", "medium"])
    parser.add_argument("--iterations", type=int, default=10)
    parser.add_argument("--output", default="artifacts/scaling_benchmark.csv")
    args = parser.parse_args()

    output_path = ROOT_DIR / args.output
    output_path.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    for profile_name in args.profiles:
        profile = PROFILES[profile_name]
        init_synthetic_db(profile_name)
        policy_manager.clear_cache()
        query_rewriter.clear_cache()

        for benchmark in QUERIES:
            await measure(benchmark["query"], benchmark["user_id"], 3)
            stats = await measure(benchmark["query"], benchmark["user_id"], args.iterations)
            row = {
                "profile": profile.name,
                "users": profile.users,
                "departments": profile.departments,
                "projects": profile.projects,
                "documents": profile.documents,
                "query": benchmark["name"],
                "iterations": args.iterations,
                "mean_ms": f"{stats['mean_ms']:.3f}",
                "median_ms": f"{stats['median_ms']:.3f}",
                "min_ms": f"{stats['min_ms']:.3f}",
                "max_ms": f"{stats['max_ms']:.3f}",
                "result_count": stats["result_count"],
            }
            rows.append(row)
            print(f"{profile.name}/{benchmark['name']}: mean={row['mean_ms']} ms, result_count={row['result_count']}")

    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved {output_path}")


if __name__ == "__main__":
    asyncio.run(main())
