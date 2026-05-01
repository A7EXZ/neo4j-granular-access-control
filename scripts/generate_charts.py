import csv
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
ARTIFACTS_DIR = ROOT_DIR / "artifacts"


QUERY_LABELS = {
    "point_lookup_denied": "запрещенный точечный поиск",
    "read_all_accessible": "чтение доступных документов",
    "selective_type_filter": "фильтр по типу документа",
}


MODE_LABELS = {
    "raw_direct_mean_ms": "без политик",
    "secured_direct_mean_ms": "защищенный запрос",
    "proxy_mean_ms": "через прокси",
}


def read_csv(path):
    with path.open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


def query_label(name):
    return QUERY_LABELS.get(name, name)


def bar_svg(rows, value_key, title, output_path):
    width = 1200
    bar_height = 28
    gap = 12
    left = 260
    top = 70
    height = top + len(rows) * (bar_height + gap) + 50
    values = [float(row[value_key]) for row in rows]
    max_value = max(max(values), 20, 1)
    scale = (width - left - 80) / max_value

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<style>text{font-family:Arial,sans-serif;font-size:14px;fill:#000}.title{font-size:22px;font-weight:bold}.axis{stroke:#777}.bar{fill:#2f80ed}.limit{stroke:#d33;stroke-dasharray:6 4}</style>',
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#fff"/>',
        f'<text class="title" x="24" y="34">{title}</text>',
    ]

    limit_x = left + 20 * scale
    lines.append(f'<line class="limit" x1="{limit_x:.1f}" y1="50" x2="{limit_x:.1f}" y2="{height - 30}"/>')
    lines.append(f'<text x="{limit_x + 6:.1f}" y="62">порог 20 %</text>')

    for index, row in enumerate(rows):
        y = top + index * (bar_height + gap)
        value = float(row[value_key])
        bar_width = max(value * scale, 1) if value > 0 else 1
        color = "#2f80ed" if value <= 20 else "#d33"
        lines.append(f'<text x="20" y="{y + 19}">{row["name"]}</text>')
        lines.append(f'<rect x="{left}" y="{y}" width="{bar_width:.1f}" height="{bar_height}" fill="{color}"/>')
        lines.append(f'<text x="{left + bar_width + 8:.1f}" y="{y + 19}">{value:.2f}%</text>')

    lines.append("</svg>")
    output_path.write_text("\n".join(lines), encoding="utf-8")


def grouped_latency_svg(rows, output_path):
    width = 1300
    group_height = 62
    left = 260
    top = 70
    height = top + len(rows) * group_height + 60
    keys = [
        ("raw_direct_mean_ms", MODE_LABELS["raw_direct_mean_ms"], "#8e8e8e"),
        ("secured_direct_mean_ms", MODE_LABELS["secured_direct_mean_ms"], "#27ae60"),
        ("proxy_mean_ms", MODE_LABELS["proxy_mean_ms"], "#2f80ed"),
    ]
    max_value = max(float(row[key]) for row in rows for key, _, _ in keys)
    scale = (width - left - 140) / max(max_value, 1)

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<style>text{font-family:Arial,sans-serif;font-size:13px;fill:#000}.title{font-size:22px;font-weight:bold}.legend{font-size:14px}</style>',
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#fff"/>',
        '<text class="title" x="24" y="34">Сравнение задержек выполнения запросов</text>',
    ]
    legend_x = 690
    for i, (_, label, color) in enumerate(keys):
        x = legend_x + i * 190
        lines.append(f'<rect x="{x}" y="18" width="18" height="18" fill="{color}"/>')
        lines.append(f'<text class="legend" x="{x + 24}" y="32">{label}</text>')

    for index, row in enumerate(rows):
        base_y = top + index * group_height
        lines.append(f'<text x="20" y="{base_y + 28}">{row["name"]}</text>')
        for offset, (key, label, color) in enumerate(keys):
            y = base_y + offset * 16
            value = float(row[key])
            bar_width = max(value * scale, 1)
            lines.append(f'<rect x="{left}" y="{y}" width="{bar_width:.1f}" height="12" fill="{color}"/>')
            lines.append(f'<text x="{left + bar_width + 8:.1f}" y="{y + 11}">{value:.2f} мс</text>')

    lines.append("</svg>")
    output_path.write_text("\n".join(lines), encoding="utf-8")


def scaling_svg(rows, output_path):
    width = 1300
    height = 520
    left = 75
    top = 60
    plot_width = 770
    plot_height = 360
    queries = sorted({row["query"] for row in rows})
    colors = ["#2f80ed", "#27ae60", "#d35400", "#8e44ad"]
    max_docs = max(int(row["documents"]) for row in rows)
    max_ms = max(float(row["mean_ms"]) for row in rows)

    def x_for(documents):
        return left + (int(documents) / max_docs) * plot_width

    def y_for(ms):
        return top + plot_height - (float(ms) / max_ms) * plot_height

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<style>text{font-family:Arial,sans-serif;font-size:13px;fill:#000}.title{font-size:22px;font-weight:bold}.axis{stroke:#555}.grid{stroke:#ddd}</style>',
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#fff"/>',
        '<text class="title" x="24" y="34">Масштабирование: число документов и задержка прокси</text>',
        f'<line class="axis" x1="{left}" y1="{top + plot_height}" x2="{left + plot_width}" y2="{top + plot_height}"/>',
        f'<line class="axis" x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_height}"/>',
        f'<text x="{left + plot_width - 115}" y="{top + plot_height + 42}">Документы, шт.</text>',
        f'<text x="20" y="{top - 15}">Среднее, мс</text>',
    ]

    for documents in sorted({int(row["documents"]) for row in rows}):
        x = x_for(documents)
        lines.append(f'<line class="grid" x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top + plot_height}"/>')
        lines.append(f'<text x="{x - 18:.1f}" y="{top + plot_height + 22}">{documents}</text>')

    label_offsets = {
        "point_lookup_denied": (7, 16),
        "read_all_accessible": (7, -9),
        "selective_type_filter": (7, 3),
    }

    for index, query in enumerate(queries):
        color = colors[index % len(colors)]
        query_rows = sorted([row for row in rows if row["query"] == query], key=lambda row: int(row["documents"]))
        points = " ".join(f'{x_for(row["documents"]):.1f},{y_for(row["mean_ms"]):.1f}' for row in query_rows)
        lines.append(f'<polyline fill="none" stroke="{color}" stroke-width="3" points="{points}"/>')
        for row in query_rows:
            x = x_for(row["documents"])
            y = y_for(row["mean_ms"])
            dx, dy = label_offsets.get(query, (7, -7))
            lines.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{color}"/>')
            lines.append(f'<text x="{x + dx:.1f}" y="{y + dy:.1f}">{float(row["mean_ms"]):.1f}</text>')
        legend_y = 70 + index * 28
        lines.append(f'<rect x="890" y="{legend_y - 12}" width="14" height="14" fill="{color}"/>')
        lines.append(f'<text x="912" y="{legend_y}">{query_label(query)}</text>')

    lines.append("</svg>")
    output_path.write_text("\n".join(lines), encoding="utf-8")


def main():
    rows = read_csv(ARTIFACTS_DIR / "benchmark_results.csv")
    bar_svg(rows, "proxy_overhead_pct", "Накладные расходы прокси по сценариям", ARTIFACTS_DIR / "benchmark_proxy_overhead.svg")
    bar_svg(rows, "security_cost_pct", "Стоимость условий безопасности по сценариям", ARTIFACTS_DIR / "benchmark_security_cost.svg")
    grouped_latency_svg(rows, ARTIFACTS_DIR / "benchmark_latency.svg")
    scaling_path = ARTIFACTS_DIR / "scaling_benchmark.csv"
    if scaling_path.exists():
        scaling_svg(read_csv(scaling_path), ARTIFACTS_DIR / "scaling_latency.svg")
    print("Saved benchmark SVG charts")


if __name__ == "__main__":
    main()
