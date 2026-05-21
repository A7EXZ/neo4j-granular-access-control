import argparse
import asyncio
import csv
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean, median, stdev
from time import perf_counter
from urllib import error, request

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))


LOAD_SCENARIOS = [
    {
        "name": "alice_read_all",
        "user_id": "alice_it",
        "query": "MATCH (d:Document) RETURN d.title AS title ORDER BY title",
    },
    {
        "name": "boss_read_all",
        "user_id": "boss_ceo",
        "query": "MATCH (d:Document) RETURN d.title AS title ORDER BY title",
    },
    {
        "name": "bob_read_personal",
        "user_id": "bob_hr",
        "query": "MATCH (d:Document) WHERE d.type = 'Personal' RETURN d.title AS title ORDER BY title",
    },
    {
        "name": "charlie_point_lookup_allowed",
        "user_id": "charlie_fin",
        "query": "MATCH (d:Document {id: 'D3'}) RETURN d.title AS title",
    },
    {
        "name": "unknown_read_denied",
        "user_id": "unknown_user",
        "query": "MATCH (d:Document) RETURN d.title AS title ORDER BY title",
    },
    {
        "name": "boss_count_documents",
        "user_id": "boss_ceo",
        "query": "MATCH (d:Document) RETURN count(d) AS count",
    },
]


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
    if not values:
        return {
            "mean_ms": 0.0,
            "median_ms": 0.0,
            "p95_ms": 0.0,
            "p99_ms": 0.0,
            "stddev_ms": 0.0,
            "min_ms": 0.0,
            "max_ms": 0.0,
        }
    return {
        "mean_ms": mean(values),
        "median_ms": median(values),
        "p95_ms": percentile(values, 95),
        "p99_ms": percentile(values, 99),
        "stddev_ms": stdev(values) if len(values) > 1 else 0.0,
        "min_ms": min(values),
        "max_ms": max(values),
    }


def send_request(base_url, scenario, timeout_seconds):
    payload = json.dumps(
        {
            "query": scenario["query"],
            "parameters": {},
            "audit": True,
        }
    ).encode("utf-8")
    http_request = request.Request(
        f"{base_url.rstrip('/')}/api/v1/cypher",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "X-User-Id": scenario["user_id"],
        },
        method="POST",
    )
    started = perf_counter()
    try:
        with request.urlopen(http_request, timeout=timeout_seconds) as response:
            body = json.loads(response.read().decode("utf-8"))
            latency_ms = (perf_counter() - started) * 1000
            return {
                "scenario": scenario["name"],
                "user_id": scenario["user_id"],
                "status_code": response.status,
                "ok": 200 <= response.status < 300,
                "latency_ms": latency_ms,
                "result_count": body.get("result_count", 0),
                "decision": body.get("decision", ""),
                "error": "",
            }
    except error.HTTPError as exc:
        latency_ms = (perf_counter() - started) * 1000
        return {
            "scenario": scenario["name"],
            "user_id": scenario["user_id"],
            "status_code": exc.code,
            "ok": False,
            "latency_ms": latency_ms,
            "result_count": 0,
            "decision": "",
            "error": exc.reason,
        }
    except Exception as exc:
        latency_ms = (perf_counter() - started) * 1000
        return {
            "scenario": scenario["name"],
            "user_id": scenario["user_id"],
            "status_code": 0,
            "ok": False,
            "latency_ms": latency_ms,
            "result_count": 0,
            "decision": "",
            "error": type(exc).__name__,
        }


async def worker(worker_id, base_url, scenarios, stop_at, timeout_seconds, samples, lock):
    index = worker_id
    while perf_counter() < stop_at:
        scenario = scenarios[index % len(scenarios)]
        index += 1
        row = await asyncio.to_thread(send_request, base_url, scenario, timeout_seconds)
        row["worker_id"] = worker_id
        row["finished_at"] = datetime.now(timezone.utc).isoformat()
        async with lock:
            samples.append(row)


async def run_profile(base_url, concurrency, duration_seconds, warmup_seconds, timeout_seconds):
    if warmup_seconds > 0:
        warmup_stop_at = perf_counter() + warmup_seconds
        warmup_samples = []
        await asyncio.gather(
            *[
                worker(worker_id, base_url, LOAD_SCENARIOS, warmup_stop_at, timeout_seconds, warmup_samples, asyncio.Lock())
                for worker_id in range(concurrency)
            ]
        )

    samples = []
    lock = asyncio.Lock()
    started_at = perf_counter()
    stop_at = started_at + duration_seconds
    await asyncio.gather(
        *[
            worker(worker_id, base_url, LOAD_SCENARIOS, stop_at, timeout_seconds, samples, lock)
            for worker_id in range(concurrency)
        ]
    )
    elapsed_seconds = perf_counter() - started_at
    return samples, elapsed_seconds


def summarize_samples(samples, elapsed_seconds, concurrency, duration_seconds, warmup_seconds):
    latencies = [row["latency_ms"] for row in samples]
    successes = [row for row in samples if row["ok"]]
    failures = [row for row in samples if not row["ok"]]
    stats = sample_stats(latencies)
    summary = {
        "concurrency": concurrency,
        "duration_seconds": duration_seconds,
        "warmup_seconds": warmup_seconds,
        "elapsed_seconds": elapsed_seconds,
        "total_requests": len(samples),
        "successful_requests": len(successes),
        "failed_requests": len(failures),
        "success_rate_pct": (len(successes) / len(samples) * 100) if samples else 0.0,
        "error_rate_pct": (len(failures) / len(samples) * 100) if samples else 0.0,
        "throughput_rps": len(samples) / elapsed_seconds if elapsed_seconds else 0.0,
        **stats,
    }
    return summary


def write_csv(path, rows, fieldnames):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


async def main():
    parser = argparse.ArgumentParser(description="Run HTTP load test against Neo4j Security Proxy.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--concurrency-levels", default="1,5,10,20")
    parser.add_argument("--duration", type=float, default=60.0)
    parser.add_argument("--warmup", type=float, default=10.0)
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--output-prefix", default="artifacts/load_test")
    args = parser.parse_args()

    levels = [int(item.strip()) for item in args.concurrency_levels.split(",") if item.strip()]
    if any(level <= 0 for level in levels):
        raise SystemExit("Concurrency levels must be positive integers")

    all_samples = []
    summaries = []
    executor = ThreadPoolExecutor(max_workers=max(levels))
    loop = asyncio.get_running_loop()
    loop.set_default_executor(executor)
    try:
        for concurrency in levels:
            print(f"Running load profile: concurrency={concurrency}, duration={args.duration}s, warmup={args.warmup}s")
            samples, elapsed_seconds = await run_profile(
                args.base_url,
                concurrency,
                args.duration,
                args.warmup,
                args.timeout,
            )
            summary = summarize_samples(samples, elapsed_seconds, concurrency, args.duration, args.warmup)
            summaries.append(summary)
            for row in samples:
                row["concurrency"] = concurrency
            all_samples.extend(samples)
            print(
                f"concurrency={concurrency}: requests={summary['total_requests']}, "
                f"rps={summary['throughput_rps']:.2f}, p95={summary['p95_ms']:.2f} ms, "
                f"errors={summary['error_rate_pct']:.2f}%"
            )
    finally:
        executor.shutdown(wait=True)

    prefix = Path(args.output_prefix)
    sample_fields = [
        "concurrency",
        "worker_id",
        "finished_at",
        "scenario",
        "user_id",
        "status_code",
        "ok",
        "latency_ms",
        "result_count",
        "decision",
        "error",
    ]
    summary_fields = list(summaries[0].keys())
    write_csv(prefix.with_name(prefix.name + "_samples.csv"), all_samples, sample_fields)
    write_csv(prefix.with_name(prefix.name + "_summary.csv"), summaries, summary_fields)
    with prefix.with_name(prefix.name + "_summary.json").open("w", encoding="utf-8") as file:
        json.dump(summaries, file, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    asyncio.run(main())
