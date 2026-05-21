from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts" / "report_figures"


def write_svg(name: str, svg: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(svg, encoding="utf-8")


def box(x: int, y: int, w: int, h: int, text: str) -> str:
    lines = text.split("\\n")
    text_svg = []
    first_y = y + h / 2 - (len(lines) - 1) * 11
    for i, line in enumerate(lines):
        text_svg.append(
            f'<text x="{x + w / 2}" y="{first_y + i * 22}" '
            f'text-anchor="middle" dominant-baseline="middle">{line}</text>'
        )
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="0" ry="0"/>'
        + "".join(text_svg)
    )


def arrow(x1: int, y1: int, x2: int, y2: int, label: str = "") -> str:
    midx = (x1 + x2) / 2
    midy = (y1 + y2) / 2 - 8
    label_svg = (
        f'<text x="{midx}" y="{midy}" text-anchor="middle" class="small">{label}</text>'
        if label
        else ""
    )
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" marker-end="url(#arrow)"/>'
        + label_svg
    )


def svg_wrap(width: int, height: int, body: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<defs>
  <marker id="arrow" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto" markerUnits="strokeWidth">
    <path d="M0,0 L0,6 L9,3 z" fill="#000"/>
  </marker>
</defs>
<style>
  rect {{ fill: #fff; stroke: #000; stroke-width: 1.5; }}
  .bg {{ stroke: none; }}
  line {{ stroke: #000; stroke-width: 1.5; }}
  text {{ font-family: "Times New Roman", serif; font-size: 18px; fill: #000; }}
  .small {{ font-size: 14px; }}
  .title {{ font-size: 20px; font-weight: bold; }}
</style>
<rect class="bg" x="0" y="0" width="{width}" height="{height}"/>
{body}
</svg>
"""


def main() -> None:
    architecture = svg_wrap(
        1250,
        420,
        box(35, 150, 160, 80, "Клиентское\\nприложение")
        + arrow(195, 190, 275, 190, "запрос")
        + box(275, 130, 170, 120, "FastAPI\\nпрокси")
        + arrow(445, 160, 530, 105)
        + box(530, 55, 170, 90, "Анализатор\\nи модификатор")
        + arrow(700, 100, 790, 100, "политики")
        + box(790, 55, 250, 90, "Менеджер политик\\nГраф политик Neo4j")
        + arrow(445, 225, 530, 285)
        + box(530, 240, 170, 90, "Исполнитель\\nзапросов")
        + arrow(700, 285, 790, 285, "Cypher")
        + box(790, 240, 250, 90, "Граф данных Neo4j")
        + arrow(360, 250, 360, 335, "событие")
        + box(265, 335, 190, 55, "Redis-брокер\\nсобытий")
        + arrow(455, 362, 535, 362)
        + box(535, 335, 180, 55, "Consumer\\nаудита")
        + arrow(715, 362, 795, 362)
        + box(795, 335, 190, 55, "Журнал аудита\\nCSV"),
    )
    write_svg("architecture.svg", architecture)

    pipeline = svg_wrap(
        1200,
        300,
        box(30, 105, 130, 70, "1. Запрос\\nк API")
        + arrow(160, 140, 240, 140)
        + box(240, 105, 140, 70, "2. JWT\\nпроверка")
        + arrow(380, 140, 460, 140)
        + box(460, 105, 160, 70, "3. Анализ\\nCypher")
        + arrow(620, 140, 700, 140)
        + box(700, 105, 160, 70, "4. Выбор\\nполитик")
        + arrow(860, 140, 940, 140)
        + box(940, 105, 170, 70, "5. Модификация\\nи выполнение")
        + arrow(1025, 175, 1025, 235)
        + box(925, 235, 200, 45, "6. Ответ и аудит")
        + arrow(540, 105, 540, 60)
        + box(450, 15, 180, 45, "Безопасный отказ"),
    )
    write_svg("request_pipeline.svg", pipeline)

    test_graph = svg_wrap(
        1100,
        460,
        box(60, 170, 150, 70, "Пользователь\\nUser")
        + box(60, 330, 170, 70, "Допуск\\nClearance")
        + box(330, 70, 170, 70, "Проект\\nProject")
        + box(620, 70, 170, 70, "Документ\\nDocument")
        + box(880, 70, 160, 70, "Тег\\nTag")
        + box(450, 330, 190, 70, "Подразделение\\nDepartment")
        + arrow(210, 188, 330, 105, "WORKS_ON")
        + arrow(210, 222, 330, 135, "MANAGES")
        + arrow(500, 105, 620, 105, "HAS_ACCESS_TO")
        + arrow(790, 105, 880, 105, "TAGGED_AS")
        + arrow(210, 240, 450, 365, "MEMBER_OF")
        + arrow(705, 140, 545, 330, "OWNED_BY")
        + arrow(135, 240, 135, 330, "HAS_CLEARANCE"),
    )
    write_svg("test_graph_schema.svg", test_graph)

    policy_graph = svg_wrap(
        950,
        260,
        box(40, 95, 140, 70, "Пользователь\\nUser")
        + arrow(180, 130, 260, 130, "HAS_ROLE")
        + box(260, 95, 140, 70, "Роль\\nRole")
        + arrow(400, 130, 480, 130, "ALLOWS")
        + box(480, 95, 150, 70, "Политика\\nPolicy")
        + arrow(630, 115, 720, 75, "APPLIES_TO")
        + box(720, 40, 160, 70, "Цель\\nTarget")
        + arrow(630, 145, 720, 185, "REQUIRES")
        + box(720, 150, 160, 70, "Паттерн\\nPattern"),
    )
    write_svg("policy_graph_schema.svg", policy_graph)

    experiment = svg_wrap(
        1450,
        300,
        box(25, 115, 170, 70, "Инициализация\\nграфа")
        + arrow(195, 150, 250, 150)
        + box(250, 115, 150, 70, "Экспорт\\nматриц")
        + arrow(400, 150, 455, 150)
        + box(455, 115, 150, 70, "Модульные\\nтесты")
        + arrow(605, 150, 660, 150)
        + box(660, 115, 160, 70, "35 сценариев\\nдоступа")
        + arrow(820, 150, 875, 150)
        + box(875, 115, 150, 70, "Оценка\\nзадержек")
        + arrow(1025, 150, 1080, 150)
        + box(1080, 115, 180, 70, "Оценка\\nмасштабирования")
        + arrow(1260, 150, 1315, 150)
        + box(1315, 115, 105, 70, "Выводы"),
    )
    write_svg("experiment_pipeline.svg", experiment)


if __name__ == "__main__":
    main()
