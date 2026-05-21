import argparse
import csv
from pathlib import Path


def read_rows(path):
    with Path(path).open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


def to_float(row, key):
    return float(row.get(key) or 0)


def to_int(row, key):
    return int(float(row.get(key) or 0))


def scale(value, min_value, max_value, target_min, target_max):
    if max_value == min_value:
        return (target_min + target_max) / 2
    return target_min + (value - min_value) / (max_value - min_value) * (target_max - target_min)


def line_chart(rows, series, title, y_label, output_path):
    width = 900
    height = 520
    margin_left = 90
    margin_right = 40
    margin_top = 70
    margin_bottom = 80
    plot_width = width - margin_left - margin_right
    plot_height = height - margin_top - margin_bottom

    x_values = [to_int(row, "concurrency") for row in rows]
    y_values = [to_float(row, key) for key, _label, _color in series for row in rows]
    min_x, max_x = min(x_values), max(x_values)
    min_y, max_y = 0, max(y_values) * 1.15 if y_values else 1

    def x_coord(value):
        return scale(value, min_x, max_x, margin_left, margin_left + plot_width)

    def y_coord(value):
        return scale(value, min_y, max_y, margin_top + plot_height, margin_top)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        f'<text x="{width / 2}" y="34" text-anchor="middle" font-family="Times New Roman" font-size="24">{title}</text>',
        f'<line x1="{margin_left}" y1="{margin_top + plot_height}" x2="{margin_left + plot_width}" y2="{margin_top + plot_height}" stroke="black"/>',
        f'<line x1="{margin_left}" y1="{margin_top}" x2="{margin_left}" y2="{margin_top + plot_height}" stroke="black"/>',
        f'<text x="{width / 2}" y="{height - 24}" text-anchor="middle" font-family="Times New Roman" font-size="18">Число одновременных клиентов</text>',
        f'<text x="24" y="{height / 2}" text-anchor="middle" transform="rotate(-90 24 {height / 2})" font-family="Times New Roman" font-size="18">{y_label}</text>',
    ]

    for row in rows:
        x = x_coord(to_int(row, "concurrency"))
        parts.append(f'<line x1="{x:.1f}" y1="{margin_top + plot_height}" x2="{x:.1f}" y2="{margin_top + plot_height + 6}" stroke="black"/>')
        parts.append(f'<text x="{x:.1f}" y="{margin_top + plot_height + 26}" text-anchor="middle" font-family="Times New Roman" font-size="14">{to_int(row, "concurrency")}</text>')

    for step in range(6):
        value = min_y + (max_y - min_y) * step / 5
        y = y_coord(value)
        parts.append(f'<line x1="{margin_left - 6}" y1="{y:.1f}" x2="{margin_left}" y2="{y:.1f}" stroke="black"/>')
        parts.append(f'<line x1="{margin_left}" y1="{y:.1f}" x2="{margin_left + plot_width}" y2="{y:.1f}" stroke="#dddddd"/>')
        parts.append(f'<text x="{margin_left - 10}" y="{y + 5:.1f}" text-anchor="end" font-family="Times New Roman" font-size="13">{value:.1f}</text>')

    legend_x = margin_left + plot_width - 190
    legend_y = margin_top + 6
    for index, (key, label, color) in enumerate(series):
        points = []
        for row in rows:
            x = x_coord(to_int(row, "concurrency"))
            y = y_coord(to_float(row, key))
            points.append(f"{x:.1f},{y:.1f}")
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{color}"/>')
        parts.append(f'<polyline points="{" ".join(points)}" fill="none" stroke="{color}" stroke-width="3"/>')
        y = legend_y + index * 24
        parts.append(f'<line x1="{legend_x}" y1="{y}" x2="{legend_x + 24}" y2="{y}" stroke="{color}" stroke-width="3"/>')
        parts.append(f'<text x="{legend_x + 32}" y="{y + 5}" font-family="Times New Roman" font-size="15">{label}</text>')

    parts.append("</svg>")
    Path(output_path).write_text("\n".join(parts), encoding="utf-8")


def write_report(rows, output_path):
    best_rps = max(rows, key=lambda row: to_float(row, "throughput_rps"))
    worst_latency = max(rows, key=lambda row: to_float(row, "p95_ms"))
    max_error = max(rows, key=lambda row: to_float(row, "error_rate_pct"))
    total_requests = sum(to_int(row, "total_requests") for row in rows)
    total_failed = sum(to_int(row, "failed_requests") for row in rows)
    first_plateau = next(
        (
            row
            for row in rows
            if to_float(row, "throughput_rps") >= to_float(best_rps, "throughput_rps") * 0.95
        ),
        best_rps,
    )

    lines = [
        "# Сводка нагрузочного тестирования",
        "",
        "## Условия",
        "",
        "Нагрузочное тестирование выполняется через публичный HTTP API прокси-сервиса. В отличие от микробенчмарка отдельных запросов, данный тест моделирует конкурентную работу нескольких клиентов и оценивает пропускную способность, задержки и долю ошибок.",
        "",
        "Во время теста использовался полный контур прототипа: HTTP API, анализ и модификация Cypher, Redis-брокер выполнения запросов, отдельный query worker, обращение к Neo4j, публикация событий аудита в Redis и обработка событий отдельным consumer.",
        "",
        "## Результаты по профилям",
        "",
        "| Одновременные клиенты | Запросов | RPS | Ошибки, % | Средняя, мс | Медиана, мс | p95, мс | p99, мс |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            "| {concurrency} | {total_requests} | {throughput_rps:.2f} | {error_rate_pct:.2f} | "
            "{mean_ms:.2f} | {median_ms:.2f} | {p95_ms:.2f} | {p99_ms:.2f} |".format(
                concurrency=to_int(row, "concurrency"),
                total_requests=to_int(row, "total_requests"),
                throughput_rps=to_float(row, "throughput_rps"),
                error_rate_pct=to_float(row, "error_rate_pct"),
                mean_ms=to_float(row, "mean_ms"),
                median_ms=to_float(row, "median_ms"),
                p95_ms=to_float(row, "p95_ms"),
                p99_ms=to_float(row, "p99_ms"),
            )
        )

    lines.extend(
        [
            "",
            "## Интерпретация",
            "",
            f"- Максимальная наблюдаемая пропускная способность: {to_float(best_rps, 'throughput_rps'):.2f} RPS при {to_int(best_rps, 'concurrency')} одновременных клиентах.",
            f"- Наибольшее значение p95: {to_float(worst_latency, 'p95_ms'):.2f} мс при {to_int(worst_latency, 'concurrency')} одновременных клиентах.",
            "- Результаты интерпретируются как лабораторная оценка прототипа. Для промышленного внедрения требуется отдельный профиль нагрузки на реальных данных, мониторинг ресурсов и заданные SLA.",
        ]
    )
    lines.insert(-1, f"- Всего в финальной сводке учтено {total_requests} HTTP-запросов.")
    if total_failed == 0:
        lines.insert(-1, "- Ошибочные HTTP-запросы в измеряемых сериях не зафиксированы.")
    else:
        lines.insert(-1, f"- Максимальная доля ошибок: {to_float(max_error, 'error_rate_pct'):.2f} % при {to_int(max_error, 'concurrency')} одновременных клиентах.")
        lines.insert(-1, f"- Всего зафиксировано ошибочных запросов: {total_failed}.")
    lines.insert(
        -1,
        f"- Плато пропускной способности начинается примерно с {to_int(first_plateau, 'concurrency')} одновременных клиентов: дальнейший рост числа клиентов в основном увеличивает задержку, а не RPS.",
    )
    Path(output_path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Generate load test charts and Markdown report.")
    parser.add_argument("--summary", default="artifacts/load_test_summary.csv")
    parser.add_argument("--output-dir", default="artifacts")
    args = parser.parse_args()

    rows = read_rows(args.summary)
    if not rows:
        raise SystemExit("Load test summary is empty")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    rows = sorted(rows, key=lambda row: to_int(row, "concurrency"))

    line_chart(
        rows,
        [("throughput_rps", "RPS", "#1f77b4")],
        "Пропускная способность прокси-сервиса",
        "Запросов в секунду",
        output_dir / "load_test_throughput.svg",
    )
    line_chart(
        rows,
        [
            ("median_ms", "median", "#2ca02c"),
            ("p95_ms", "p95", "#d62728"),
            ("p99_ms", "p99", "#9467bd"),
        ],
        "Задержка ответа при росте конкурентности",
        "Задержка, мс",
        output_dir / "load_test_latency.svg",
    )
    line_chart(
        rows,
        [("error_rate_pct", "error rate", "#ff7f0e")],
        "Доля ошибочных запросов",
        "Ошибки, %",
        output_dir / "load_test_errors.svg",
    )
    write_report(rows, output_dir / "load_test_report.md")
    print(f"Saved load test report to {output_dir / 'load_test_report.md'}")


if __name__ == "__main__":
    main()
