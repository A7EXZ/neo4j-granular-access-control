import argparse
import csv
from pathlib import Path


def read_rows(path):
    with Path(path).open(encoding="utf-8") as file:
        return sorted(list(csv.DictReader(file)), key=lambda row: int(float(row["concurrency"])))


def capacity_for(rows, latency_slo_ms, max_error_rate_pct):
    passing = [
        row
        for row in rows
        if float(row["p95_ms"]) <= latency_slo_ms and float(row["error_rate_pct"]) <= max_error_rate_pct
    ]
    return max(passing, key=lambda row: int(float(row["concurrency"]))) if passing else None


def main():
    parser = argparse.ArgumentParser(description="Evaluate how load-test capacity changes with different latency SLOs.")
    parser.add_argument("--summary", default="artifacts/load_test_full_summary.csv")
    parser.add_argument("--latency-slos-ms", default="200,500,900,1000,1100")
    parser.add_argument("--max-error-rate-pct", type=float, default=1.0)
    parser.add_argument("--output", default="artifacts/performance_slo_sensitivity.md")
    args = parser.parse_args()

    rows = read_rows(args.summary)
    slos = [float(item.strip()) for item in args.latency_slos_ms.split(",") if item.strip()]
    lines = [
        "# Чувствительность оценки емкости к SLO задержки",
        "",
        f"Критерий надежности во всех вариантах: error rate <= {args.max_error_rate_pct:.2f}%.",
        "",
        "| SLO p95, мс | Максимальное число одновременных клиентов | RPS | p95, мс | Интерпретация |",
        "|---:|---:|---:|---:|---|",
    ]
    for slo in slos:
        best = capacity_for(rows, slo, args.max_error_rate_pct)
        if best:
            interpretation = "пройденный профиль"
            lines.append(
                f"| {slo:.0f} | {int(float(best['concurrency']))} | "
                f"{float(best['throughput_rps']):.2f} | {float(best['p95_ms']):.2f} | {interpretation} |"
            )
        else:
            lines.append(f"| {slo:.0f} | не пройдено | - | - | нет профиля, удовлетворяющего SLO |")

    Path(args.output).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
