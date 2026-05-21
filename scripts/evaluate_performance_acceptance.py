import argparse
import csv
import json
from pathlib import Path


def read_rows(path):
    with Path(path).open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


def to_float(row, key):
    return float(row.get(key) or 0)


def to_int(row, key):
    return int(float(row.get(key) or 0))


def evaluate(summary_rows, latency_slo_ms, max_error_rate_pct):
    evaluated = []
    passing = []
    for row in summary_rows:
        p95_ms = to_float(row, "p95_ms")
        error_rate_pct = to_float(row, "error_rate_pct")
        passed = p95_ms <= latency_slo_ms and error_rate_pct <= max_error_rate_pct
        item = {
            "concurrency": to_int(row, "concurrency"),
            "throughput_rps": to_float(row, "throughput_rps"),
            "p95_ms": p95_ms,
            "p99_ms": to_float(row, "p99_ms"),
            "error_rate_pct": error_rate_pct,
            "passed": passed,
        }
        evaluated.append(item)
        if passed:
            passing.append(item)

    capacity = max(passing, key=lambda item: item["concurrency"]) if passing else None
    return {
        "latency_slo_ms": latency_slo_ms,
        "max_error_rate_pct": max_error_rate_pct,
        "capacity_concurrency": None if capacity is None else capacity["concurrency"],
        "capacity_rps": None if capacity is None else capacity["throughput_rps"],
        "capacity_p95_ms": None if capacity is None else capacity["p95_ms"],
        "profiles": evaluated,
    }


def write_markdown(result, output_path):
    lines = [
        "# Оценка производительности по SLO-критерию",
        "",
        "## Критерии",
        "",
        f"- SLI задержки: p95 времени ответа HTTP API прокси не выше {result['latency_slo_ms']:.0f} мс.",
        f"- SLI надежности: доля ошибочных HTTP-запросов не выше {result['max_error_rate_pct']:.2f} %.",
        "",
        "## Результаты",
        "",
        "| Одновременные клиенты | RPS | p95, мс | p99, мс | Ошибки, % | Статус |",
        "|---:|---:|---:|---:|---:|---|",
    ]
    for row in result["profiles"]:
        lines.append(
            "| {concurrency} | {throughput_rps:.2f} | {p95_ms:.2f} | {p99_ms:.2f} | {error_rate_pct:.2f} | {status} |".format(
                concurrency=row["concurrency"],
                throughput_rps=row["throughput_rps"],
                p95_ms=row["p95_ms"],
                p99_ms=row["p99_ms"],
                error_rate_pct=row["error_rate_pct"],
                status="пройдено" if row["passed"] else "не пройдено",
            )
        )
    lines.extend(["", "## Вывод", ""])
    if result["capacity_concurrency"] is None:
        lines.append("На проверенных профилях нагрузка не удовлетворила заданным SLO-критериям.")
    else:
        lines.append(
            "Максимальный проверенный профиль, удовлетворяющий SLO-критериям: "
            f"{result['capacity_concurrency']} одновременных клиентов, "
            f"{result['capacity_rps']:.2f} RPS, p95={result['capacity_p95_ms']:.2f} мс."
        )
        lines.append(
            "Следующий профиль с большим числом одновременных клиентов рассматривается как стресс-зона, если он превышает SLO по p95 задержки."
        )
    Path(output_path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Evaluate load test results against latency/error SLO.")
    parser.add_argument("--summary", default="artifacts/load_test_full_summary.csv")
    parser.add_argument("--latency-slo-ms", type=float, default=1000.0)
    parser.add_argument("--max-error-rate-pct", type=float, default=1.0)
    parser.add_argument("--output-json", default="artifacts/performance_acceptance.json")
    parser.add_argument("--output-md", default="artifacts/performance_acceptance.md")
    args = parser.parse_args()

    rows = sorted(read_rows(args.summary), key=lambda row: to_int(row, "concurrency"))
    result = evaluate(rows, args.latency_slo_ms, args.max_error_rate_pct)
    Path(args.output_json).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    write_markdown(result, args.output_md)
    print(f"Saved {args.output_md}")


if __name__ == "__main__":
    main()
