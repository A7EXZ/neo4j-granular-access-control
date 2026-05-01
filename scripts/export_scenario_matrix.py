import csv
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from tests.scenario_catalog import SCENARIOS


SCENARIO_CLASSIFICATION = {
    "S01": ("functional_positive", "READ", "Проверка чтения документов проекта разработчиком"),
    "S02": ("functional_positive", "READ", "Проверка чтения документов своего отдела сотрудником HR"),
    "S03": ("functional_positive", "READ", "Проверка чтения финансовых документов сотрудником Finance"),
    "S04": ("functional_positive", "READ", "Проверка чтения документов управляемых проектов руководителем"),
    "S05": ("security_negative", "READ", "Проверка отсутствия чтения без READ-политики"),
    "S06": ("security_negative", "READ", "Проверка fail-closed для неизвестного пользователя"),
    "S07": ("functional_positive", "READ", "Проверка совмещения пользовательского WHERE и политики доступа"),
    "S08": ("functional_positive", "READ", "Проверка атрибутной фильтрации персональных документов"),
    "S09": ("functional_positive", "READ", "Проверка атрибутной фильтрации финансовых документов"),
    "S10": ("functional_positive", "READ", "Проверка чтения публичного документа руководителем"),
    "S11": ("security_negative", "READ", "Проверка запрета чтения чужого документа"),
    "S12": ("functional_positive", "READ", "Проверка точечного чтения разрешенного документа"),
    "S13": ("functional_positive", "UPDATE", "Проверка разрешенного обновления документа проекта"),
    "S14": ("security_negative", "UPDATE", "Проверка запрета обновления чужого документа"),
    "S15": ("security_negative", "UPDATE", "Проверка запрета обновления для роли только чтения"),
    "S16": ("security_negative", "UPDATE", "Проверка запрета обновления руководителем без UPDATE-политики"),
    "S17": ("functional_positive", "CREATE", "Проверка разрешенного создания документа"),
    "S18": ("security_negative", "CREATE", "Проверка запрета создания для роли только чтения"),
    "S19": ("security_negative", "CREATE", "Проверка запрета создания неизвестным пользователем"),
    "S20": ("functional_positive", "DELETE", "Проверка разрешенного удаления архивного документа"),
    "S21": ("security_negative", "DELETE", "Проверка запрета удаления активного документа"),
    "S22": ("security_negative", "DELETE", "Проверка запрета удаления пользователем без DELETE-политики"),
    "S23": ("security_negative", "DELETE", "Проверка запрета удаления неизвестным пользователем"),
    "S24": ("functional_positive", "DRY_RUN", "Проверка режима трансформации без выполнения запроса"),
    "S25": ("fail_closed", "READ", "Проверка блокировки неподдержанной конструкции CALL"),
    "S26": ("fail_closed", "READ", "Проверка блокировки запроса без явной метки узла"),
    "S27": ("functional_positive", "READ", "Проверка сериализации возвращаемого узла"),
    "S28": ("functional_positive", "READ", "Проверка проекции свойств при применении политики отдела"),
    "S29": ("security_negative", "READ", "Проверка запрета доступа к конфиденциальному техническому документу"),
    "S30": ("functional_positive", "READ", "Проверка чтения архивного документа руководителем"),
    "S31": ("functional_positive", "READ", "Проверка параметризованного точечного чтения"),
    "S32": ("security_negative", "READ", "Проверка отказа параметризованного точечного чтения"),
    "S33": ("security_negative", "READ", "Проверка защиты от injection через идентификатор пользователя"),
    "S34": ("fail_closed", "READ", "Проверка fail-closed блокировки OPTIONAL MATCH"),
    "S35": ("functional_positive", "READ", "Проверка JWT-аутентификации и приоритета subject над debug-заголовком"),
}


def expected_result(scenario):
    if "expected_titles" in scenario:
        return f"titles={scenario['expected_titles']}"
    if "expected_result_count" in scenario:
        return f"result_count={scenario['expected_result_count']}"
    if "expected_nodes_deleted" in scenario:
        return f"nodes_deleted={scenario['expected_nodes_deleted']}"
    if "expected_status" in scenario:
        return f"status={scenario['expected_status']}"
    return ""


def main():
    output_dir = ROOT_DIR / "artifacts"
    output_dir.mkdir(exist_ok=True)
    csv_path = output_dir / "scenario_matrix.csv"
    md_path = output_dir / "scenario_matrix.md"

    rows = []
    for scenario in SCENARIOS:
        category, action, purpose = SCENARIO_CLASSIFICATION[scenario["id"]]
        rows.append(
            {
                "id": scenario["id"],
                "category": category,
                "action": action,
                "user_id": scenario["user_id"],
                "purpose": purpose,
                "query": scenario["query"],
                "parameters": scenario.get("parameters", {}),
                "expected_result": expected_result(scenario),
            }
        )

    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    with md_path.open("w", encoding="utf-8") as file:
        file.write("# Матрица тестовых сценариев\n\n")
        file.write("| ID | Класс | Действие | Пользователь | Цель | Ожидаемый результат |\n")
        file.write("|---|---|---|---|---|---|\n")
        for row in rows:
            file.write(
                f"| {row['id']} | {row['category']} | {row['action']} | {row['user_id']} | "
                f"{row['purpose']} | `{row['expected_result']}` |\n"
            )

    print(f"Saved {csv_path}")
    print(f"Saved {md_path}")


if __name__ == "__main__":
    main()
