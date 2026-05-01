import argparse
import csv
import subprocess
import sys
from pathlib import Path
from statistics import mean, stdev


ROOT_DIR = Path(__file__).resolve().parents[1]
PYTHON = ROOT_DIR / "venv" / "bin" / "python"
ARTIFACTS_DIR = ROOT_DIR / "artifacts"


def read_csv(path):
    with path.open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


def main():
    parser = argparse.ArgumentParser(description="Run several independent benchmark series and aggregate them.")
    parser.add_argument("--series", type=int, default=3)
    parser.add_argument("--iterations", type=int, default=30)
    parser.add_argument("--warmup", type=int, default=10)
    args = parser.parse_args()

    ARTIFACTS_DIR.mkdir(exist_ok=True)
    all_rows = []

    for series_index in range(1, args.series + 1):
        output = ARTIFACTS_DIR / f"benchmark_series_{series_index}.csv"
        command = [
            str(PYTHON),
            "scripts/benchmark.py",
            "--reset",
            "--iterations",
            str(args.iterations),
            "--warmup",
            str(args.warmup),
            "--output",
            str(output),
        ]
        print(f"\n>>> series {series_index}: {' '.join(command)}")
        subprocess.run(command, cwd=ROOT_DIR, check=True)
        for row in read_csv(output):
            row["series"] = series_index
            all_rows.append(row)

    grouped = {}
    for row in all_rows:
        grouped.setdefault(row["name"], {"pct": [], "abs": []})
        grouped[row["name"]]["pct"].append(float(row["proxy_overhead_pct"]))
        grouped[row["name"]]["abs"].append(float(row["proxy_mean_ms"]) - float(row["secured_direct_mean_ms"]))

    aggregate_rows = []
    for name, values_by_metric in grouped.items():
        values = values_by_metric["pct"]
        absolute_values = values_by_metric["abs"]
        aggregate_rows.append(
            {
                "name": name,
                "series": args.series,
                "iterations_per_series": args.iterations,
                "proxy_overhead_mean_pct": f"{mean(values):.2f}",
                "proxy_overhead_stddev_pct": f"{stdev(values):.2f}" if len(values) > 1 else "0.00",
                "proxy_overhead_min_pct": f"{min(values):.2f}",
                "proxy_overhead_max_pct": f"{max(values):.2f}",
                "proxy_overhead_mean_abs_ms": f"{mean(absolute_values):.3f}",
                "proxy_overhead_max_abs_ms": f"{max(absolute_values):.3f}",
                "mean_meets_20pct_proxy_overhead": mean(values) <= 20.0,
            }
        )

    output = ARTIFACTS_DIR / "benchmark_series_summary.csv"
    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=aggregate_rows[0].keys())
        writer.writeheader()
        writer.writerows(aggregate_rows)

    print(f"\nSaved {output}")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
