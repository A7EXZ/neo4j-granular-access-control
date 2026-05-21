from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor
from docx.text.paragraph import Paragraph
from docx.oxml import OxmlElement


ROOT = Path(__file__).resolve().parents[1]
DOCX = ROOT.parent / "Николаев_ВКР_финальный_черновик.docx"
PNG = ROOT / "artifacts" / "report_figures" / "png"


def paragraph_after(paragraph: Paragraph, text: str = "", style: str | None = None) -> Paragraph:
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    result = Paragraph(new_p, paragraph._parent)
    if style:
        result.style = style
    if text:
        run = result.add_run(text)
        run.font.name = "Times New Roman"
        run.font.size = Pt(14)
        run.font.color.rgb = RGBColor(0, 0, 0)
    return result


def format_paragraph(paragraph: Paragraph, first_line: bool = True) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = paragraph.paragraph_format
    pf.line_spacing = 1.5
    if first_line:
        pf.first_line_indent = Cm(1.25)
    for run in paragraph.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(14)
        run.font.color.rgb = RGBColor(0, 0, 0)
        run.bold = False


def format_caption(paragraph: Paragraph) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = paragraph.paragraph_format
    pf.line_spacing = 1.5
    pf.first_line_indent = None
    for run in paragraph.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(14)
        run.font.color.rgb = RGBColor(0, 0, 0)
        run.bold = False


def find_paragraph(doc: Document, needle: str) -> Paragraph:
    for paragraph in doc.paragraphs:
        if needle in paragraph.text:
            return paragraph
    raise RuntimeError(f"Paragraph not found: {needle}")


def insert_figure_after(
    anchor: Paragraph,
    ref_text: str,
    image_name: str,
    caption_text: str,
    after_text: str | None = None,
    width_cm: float = 15.5,
) -> Paragraph:
    ref = paragraph_after(anchor, ref_text, "Body Text")
    format_paragraph(ref)

    image_p = paragraph_after(ref)
    image_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    image_p.add_run().add_picture(str(PNG / image_name), width=Cm(width_cm))

    cap = paragraph_after(image_p, caption_text, "Caption")
    format_caption(cap)

    last = cap
    if after_text:
        after = paragraph_after(cap, after_text, "Body Text")
        format_paragraph(after)
        last = after
    return last


def main() -> None:
    doc = Document(DOCX)

    insert_figure_after(
        find_paragraph(doc, "Финальная версия прототипа включает API-слой"),
        "Архитектура финальной версии прокси-сервиса представлена на рисунке 3.",
        "architecture.png",
        "Рисунок 3 – Архитектура финальной версии прокси-сервиса",
        "Представленная схема показывает, что применение политик доступа, выполнение защищенного запроса и аудит решений сосредоточены в едином прокси-слое.",
    )

    insert_figure_after(
        find_paragraph(doc, "Для выполнения защищенных запросов был выделен компонент QueryExecutor"),
        "Последовательность обработки запроса через прокси-сервис представлена на рисунке 4.",
        "request_pipeline.png",
        "Рисунок 4 – Последовательность обработки запроса через прокси-сервис",
        "Такая последовательность позволяет отделить этапы идентификации, анализа запроса, получения политик и выполнения защищенного Cypher-запроса.",
    )

    insert_figure_after(
        find_paragraph(doc, "Схема тестового графа строится вокруг узла пользователя"),
        "Обобщенная схема тестового графа данных представлена на рисунке 5.",
        "test_graph_schema.png",
        "Рисунок 5 – Обобщенная схема тестового графа данных",
        "Схема отражает основные маршруты доступа, используемые при проверке проектных, организационных и compliance-политик.",
    )

    insert_figure_after(
        find_paragraph(doc, "Граф политик включает узлы User, Role, Policy, Target и Pattern"),
        "Структура графа политик представлена на рисунке 6.",
        "policy_graph_schema.png",
        "Рисунок 6 – Структура графа политик",
        "Такое представление позволяет хранить политики в той же графовой парадигме, что и предметные данные.",
        width_cm=13.5,
    )

    insert_figure_after(
        find_paragraph(doc, "Общая логика эксперимента основана на сопоставлении ожидаемого решения доступа"),
        "Конвейер экспериментальной оценки прототипа представлен на рисунке 7.",
        "experiment_pipeline.png",
        "Рисунок 7 – Конвейер экспериментальной оценки прототипа",
        "Конвейер фиксирует порядок воспроизводимого эксперимента от инициализации графа до формирования итоговых артефактов.",
    )

    insert_figure_after(
        find_paragraph(doc, "Средний proxy overhead по основной серии составил 1,66 %"),
        "Накладные расходы прокси-сервиса по benchmark-сценариям представлены на рисунке 8.",
        "benchmark_proxy_overhead.png",
        "Рисунок 8 – Накладные расходы прокси-сервиса по benchmark-сценариям",
        "График используется как диагностическое представление относительных накладных расходов; приемка производительности выполняется по SLO-критерию нагрузочного тестирования.",
    )

    insert_figure_after(
        find_paragraph(doc, "Некоторые значения security_cost_pct являются отрицательными"),
        "Сравнение задержек в режимах raw_direct, secured_direct и proxy представлено на рисунке 9.",
        "benchmark_latency.png",
        "Рисунок 9 – Сравнение задержек исходного, защищенного и прокси-запроса",
        "Такое сравнение используется для разделения стоимости самих условий безопасности и дополнительных расходов прокси-слоя.",
    )

    insert_figure_after(
        find_paragraph(doc, "Scaling benchmark показал ожидаемое различие между запросами"),
        "Результаты scaling benchmark в графическом виде представлены на рисунке 10.",
        "scaling_latency.png",
        "Рисунок 10 – Задержки выполнения запросов на синтетических графах",
        "График демонстрирует рост времени для запросов, зависящих от объема обрабатываемых данных, и стабильность точечной отрицательной проверки.",
    )

    appendix_anchor = find_paragraph(doc, "Указанные графики предназначены для визуального сопровождения результатов главы 4")
    last = appendix_anchor
    appendix_figures = [
        (
            "benchmark_proxy_overhead.png",
            "Рисунок 11 – Накладные расходы прокси-сервиса по benchmark-сценариям",
        ),
        (
            "benchmark_security_cost.png",
            "Рисунок 12 – Стоимость условий безопасности в защищенном Cypher-запросе",
        ),
        (
            "benchmark_latency.png",
            "Рисунок 13 – Сравнение задержек исходного, защищенного и прокси-запроса",
        ),
        (
            "scaling_latency.png",
            "Рисунок 14 – Результаты scaling benchmark на синтетических графах",
        ),
    ]
    for image_name, caption_text in appendix_figures:
        image_p = paragraph_after(last)
        image_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        image_p.add_run().add_picture(str(PNG / image_name), width=Cm(15.5))
        cap = paragraph_after(image_p, caption_text, "Caption")
        format_caption(cap)
        last = cap

    doc.save(DOCX)
    print(DOCX)


if __name__ == "__main__":
    main()
