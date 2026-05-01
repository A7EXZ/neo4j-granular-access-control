import csv
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
ARTIFACTS_DIR = ROOT_DIR / "artifacts"


def read_csv(path):
    with path.open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


def group_count(rows, key):
    result = {}
    for row in rows:
        value = row[key]
        result[value] = result.get(value, 0) + 1
    return result


def main():
    scenario_rows = read_csv(ARTIFACTS_DIR / "scenario_results.csv")
    benchmark_rows = read_csv(ARTIFACTS_DIR / "benchmark_results.csv")
    series_path = ARTIFACTS_DIR / "benchmark_series_summary.csv"
    series_rows = read_csv(series_path) if series_path.exists() else []
    scaling_path = ARTIFACTS_DIR / "scaling_benchmark.csv"
    scaling_rows = read_csv(scaling_path) if scaling_path.exists() else []

    passed = [row for row in scenario_rows if row["passed"] == "True"]
    failed = [row for row in scenario_rows if row["passed"] != "True"]
    proxy_overheads = [float(row["proxy_overhead_pct"]) for row in benchmark_rows]
    max_proxy_overhead = max(proxy_overheads)
    avg_proxy_overhead = sum(proxy_overheads) / len(proxy_overheads)

    output_path = ARTIFACTS_DIR / "experiment_summary.md"
    with output_path.open("w", encoding="utf-8") as file:
        file.write("# Сводка экспериментальной оценки\n\n")
        file.write("## Функциональные и security-сценарии\n\n")
        file.write(f"- Всего сценариев: {len(scenario_rows)}\n")
        file.write(f"- Пройдено: {len(passed)}\n")
        file.write(f"- Не пройдено: {len(failed)}\n\n")

        file.write("### Распределение сценариев по классам\n\n")
        file.write("| Класс | Количество |\n")
        file.write("|---|---:|\n")
        for category, count in sorted(group_count(scenario_rows, "category").items()):
            file.write(f"| {category} | {count} |\n")

        file.write("\n### Распределение сценариев по действиям\n\n")
        file.write("| Действие | Количество |\n")
        file.write("|---|---:|\n")
        for action, count in sorted(group_count(scenario_rows, "action").items()):
            file.write(f"| {action} | {count} |\n")

        file.write("\n## Производительность\n\n")
        file.write(f"- Benchmark-сценариев: {len(benchmark_rows)}\n")
        file.write(f"- Средний proxy overhead: {avg_proxy_overhead:.2f}%\n")
        file.write(f"- Максимальный proxy overhead: {max_proxy_overhead:.2f}%\n")
        file.write("- Критерий `proxy_overhead_pct <= 20%`: ")
        file.write("выполнен\n\n" if max_proxy_overhead <= 20 else "не выполнен\n\n")

        file.write("| Сценарий | Категория | Mean raw, ms | Mean secured, ms | Mean proxy, ms | Proxy overhead, % |\n")
        file.write("|---|---|---:|---:|---:|---:|\n")
        for row in benchmark_rows:
            file.write(
                f"| {row['name']} | {row['category']} | {row['raw_direct_mean_ms']} | "
                f"{row['secured_direct_mean_ms']} | {row['proxy_mean_ms']} | {row['proxy_overhead_pct']} |\n"
            )

        if series_rows:
            file.write("\n## Независимые серии benchmark\n\n")
            file.write("Процентный overhead для микрозапросов интерпретируется совместно с абсолютной разницей времени в миллисекундах.\n\n")
            file.write("| Сценарий | Средний overhead, % | Макс. overhead, % | Средняя абсолютная разница, ms | Макс. абсолютная разница, ms |\n")
            file.write("|---|---:|---:|---:|---:|\n")
            for row in series_rows:
                file.write(
                    f"| {row['name']} | {row['proxy_overhead_mean_pct']} | {row['proxy_overhead_max_pct']} | "
                    f"{row['proxy_overhead_mean_abs_ms']} | {row['proxy_overhead_max_abs_ms']} |\n"
                )

        if scaling_rows:
            file.write("\n## Scaling benchmark\n\n")
            file.write("| Профиль | Документов | Запрос | Mean, ms | Median, ms | Result count |\n")
            file.write("|---|---:|---|---:|---:|---:|\n")
            for row in scaling_rows:
                file.write(
                    f"| {row['profile']} | {row['documents']} | {row['query']} | "
                    f"{row['mean_ms']} | {row['median_ms']} | {row['result_count']} |\n"
                )

    print(f"Saved {output_path}")


if __name__ == "__main__":
    main()
