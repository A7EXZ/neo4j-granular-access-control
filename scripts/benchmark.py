import argparse
import asyncio
import csv
import sys
from pathlib import Path
from statistics import mean, median, stdev
from time import perf_counter

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from neo4j import GraphDatabase

from app.config import settings
from app.main import execute_cypher, policy_manager, query_rewriter
from app.models.request_models import CypherQueryRequest
from init_complex_data import init_complex_db


BENCHMARK_QUERIES = [
    {
        "name": "alice_read_all",
        "category": "positive_read",
        "user_id": "alice_it",
        "direct": "MATCH (d:Document) RETURN d.title AS title ORDER BY title",
        "proxy": "MATCH (d:Document) RETURN d.title AS title ORDER BY title",
    },
    {
        "name": "boss_read_all",
        "category": "positive_read",
        "user_id": "boss_ceo",
        "direct": "MATCH (d:Document) RETURN d.title AS title ORDER BY title",
        "proxy": "MATCH (d:Document) RETURN d.title AS title ORDER BY title",
    },
    {
        "name": "bob_read_personal",
        "category": "positive_read_with_where",
        "user_id": "bob_hr",
        "direct": "MATCH (d:Document) WHERE d.type = 'Personal' RETURN d.title AS title ORDER BY title",
        "proxy": "MATCH (d:Document) WHERE d.type = 'Personal' RETURN d.title AS title ORDER BY title",
    },
    {
        "name": "charlie_point_lookup_allowed",
        "category": "point_lookup_allowed",
        "user_id": "charlie_fin",
        "direct": "MATCH (d:Document {id: 'D3'}) RETURN d.title AS title",
        "proxy": "MATCH (d:Document {id: 'D3'}) RETURN d.title AS title",
    },
    {
        "name": "alice_point_lookup_denied",
        "category": "point_lookup_denied",
        "user_id": "alice_it",
        "direct": "MATCH (d:Document {id: 'D3'}) RETURN d.title AS title",
        "proxy": "MATCH (d:Document {id: 'D3'}) RETURN d.title AS title",
    },
    {
        "name": "unknown_read_denied",
        "category": "negative_read",
        "user_id": "unknown_user",
        "direct": "MATCH (d:Document) RETURN d.title AS title ORDER BY title",
        "proxy": "MATCH (d:Document) RETURN d.title AS title ORDER BY title",
    },
    {
        "name": "boss_count_documents",
        "category": "aggregate_read",
        "user_id": "boss_ceo",
        "direct": "MATCH (d:Document) RETURN count(d) AS count",
        "proxy": "MATCH (d:Document) RETURN count(d) AS count",
    },
    {
        "name": "bob_projected_ids",
        "category": "projection_read",
        "user_id": "bob_hr",
        "direct": "MATCH (d:Document) RETURN d.id AS id ORDER BY id",
        "proxy": "MATCH (d:Document) RETURN d.id AS id ORDER BY id",
    },
    {
        "name": "alice_technical_filter",
        "category": "selective_read",
        "user_id": "alice_it",
        "direct": "MATCH (d:Document) WHERE d.type = 'Technical' RETURN d.title AS title ORDER BY title",
        "proxy": "MATCH (d:Document) WHERE d.type = 'Technical' RETURN d.title AS title ORDER BY title",
    },
    {
        "name": "compliance_no_read_policy",
        "category": "negative_read",
        "user_id": "clara_compliance",
        "direct": "MATCH (d:Document) RETURN d.title AS title ORDER BY title",
        "proxy": "MATCH (d:Document) RETURN d.title AS title ORDER BY title",
    },
]


def run_direct(driver, query, parameters=None):
    started_at = perf_counter()
    with driver.session() as session:
        [record.data() for record in session.run(query, parameters or {})]
    return (perf_counter() - started_at) * 1000


async def run_proxy(query, user_id):
    response = await execute_cypher(CypherQueryRequest(query=query, audit=False), x_user_id=user_id)
    return (response.transformation_time_ms or 0.0) + (response.execution_time_ms or 0.0)


def percentile(values, percent):
    if not values:
        return 0.0
    sorted_values = sorted(values)
    index = (len(sorted_values) - 1) * percent / 100
    lower = int(index)
    upper = min(lower + 1, len(sorted_values) - 1)
    if lower == upper:
        return sorted_values[lower]
    fraction = index - lower
    return sorted_values[lower] + (sorted_values[upper] - sorted_values[lower]) * fraction


def sample_stats(values):
    return {
        "mean": mean(values),
        "median": median(values),
        "p95": percentile(values, 95),
        "stddev": stdev(values) if len(values) > 1 else 0.0,
        "min": min(values),
        "max": max(values),
    }


async def main():
    parser = argparse.ArgumentParser(description="Compare direct Neo4j queries with proxy execution.")
    parser.add_argument("--iterations", type=int, default=20)
    parser.add_argument("--warmup", type=int, default=5)
    parser.add_argument("--output", default="artifacts/benchmark_results.csv")
    parser.add_argument("--reset", action="store_true", help="Reinitialize test graph before benchmark.")
    args = parser.parse_args()

    if args.reset:
        init_complex_db()
        policy_manager.clear_cache()
        query_rewriter.clear_cache()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    samples_path = output_path.with_name(output_path.stem + "_samples.csv")

    driver = GraphDatabase.driver(
        settings.NEO4J_URI_DATA,
        auth=(settings.NEO4J_USER_DATA, settings.NEO4J_PASSWORD_DATA),
    )

    rows = []
    sample_rows = []
    try:
        for benchmark in BENCHMARK_QUERIES:
            raw_direct_times = []
            secured_direct_times = []
            proxy_times = []

            secured_query = query_rewriter.rewrite(benchmark["proxy"], benchmark["user_id"])
            secured_parameters = {"security_user_id": benchmark["user_id"]}

            for _ in range(args.warmup):
                run_direct(driver, benchmark["direct"])
                run_direct(driver, secured_query, secured_parameters)
                await run_proxy(benchmark["proxy"], benchmark["user_id"])

            for _ in range(args.iterations):
                iteration = len(raw_direct_times) + 1
                raw_time = run_direct(driver, benchmark["direct"])
                secured_time = run_direct(driver, secured_query, secured_parameters)
                proxy_time = await run_proxy(benchmark["proxy"], benchmark["user_id"])
                raw_direct_times.append(raw_time)
                secured_direct_times.append(secured_time)
                proxy_times.append(proxy_time)
                sample_rows.extend(
                    [
                        {"name": benchmark["name"], "iteration": iteration, "mode": "raw_direct", "time_ms": f"{raw_time:.3f}"},
                        {"name": benchmark["name"], "iteration": iteration, "mode": "secured_direct", "time_ms": f"{secured_time:.3f}"},
                        {"name": benchmark["name"], "iteration": iteration, "mode": "proxy", "time_ms": f"{proxy_time:.3f}"},
                    ]
                )

            raw_stats = sample_stats(raw_direct_times)
            secured_stats = sample_stats(secured_direct_times)
            proxy_stats = sample_stats(proxy_times)
            security_cost_pct = (
                (secured_stats["mean"] - raw_stats["mean"]) / raw_stats["mean"] * 100
                if raw_stats["mean"]
                else 0.0
            )
            proxy_overhead_pct = (
                (proxy_stats["mean"] - secured_stats["mean"]) / secured_stats["mean"] * 100
                if secured_stats["mean"]
                else 0.0
            )
            rows.append(
                {
                    "name": benchmark["name"],
                    "category": benchmark["category"],
                    "user_id": benchmark["user_id"],
                    "iterations": args.iterations,
                    "raw_direct_mean_ms": f"{raw_stats['mean']:.3f}",
                    "raw_direct_median_ms": f"{raw_stats['median']:.3f}",
                    "raw_direct_p95_ms": f"{raw_stats['p95']:.3f}",
                    "raw_direct_stddev_ms": f"{raw_stats['stddev']:.3f}",
                    "secured_direct_mean_ms": f"{secured_stats['mean']:.3f}",
                    "secured_direct_median_ms": f"{secured_stats['median']:.3f}",
                    "secured_direct_p95_ms": f"{secured_stats['p95']:.3f}",
                    "secured_direct_stddev_ms": f"{secured_stats['stddev']:.3f}",
                    "proxy_mean_ms": f"{proxy_stats['mean']:.3f}",
                    "proxy_median_ms": f"{proxy_stats['median']:.3f}",
                    "proxy_p95_ms": f"{proxy_stats['p95']:.3f}",
                    "proxy_stddev_ms": f"{proxy_stats['stddev']:.3f}",
                    "security_cost_pct": f"{security_cost_pct:.2f}",
                    "proxy_overhead_pct": f"{proxy_overhead_pct:.2f}",
                    "meets_20pct_proxy_overhead": proxy_overhead_pct <= 20.0,
                }
            )
            print(
                f"{benchmark['name']}: raw={raw_stats['mean']:.3f} ms, "
                f"secured={secured_stats['mean']:.3f} ms, proxy={proxy_stats['mean']:.3f} ms, "
                f"security_cost={security_cost_pct:.2f}%, proxy_overhead={proxy_overhead_pct:.2f}%"
            )
    finally:
        driver.close()

    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    with samples_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=sample_rows[0].keys())
        writer.writeheader()
        writer.writerows(sample_rows)

    print(f"Saved benchmark to {output_path}")
    print(f"Saved raw samples to {samples_path}")


if __name__ == "__main__":
    asyncio.run(main())
