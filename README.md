# Neo4j Security Proxy

Исследовательский прототип гранулярного контроля доступа для Neo4j на основе ReBAC/GBAC.

## Возможности MVP+

- переписывание Cypher-запросов с внедрением условий доступа;
- получение политик из графа политик в Neo4j;
- выполнение запросов через прокси-слой;
- режим `dry_run` для просмотра переписанного запроса без выполнения;
- классификация действий `READ`, `CREATE`, `UPDATE`, `DELETE`;
- fail-closed поведение для неизвестных пользователей, неподдержанных конструкций и запросов без меток;
- тестовый граф и набор из 35 сценариев для второго этапа дипломной работы;
- benchmark прямого доступа к Neo4j и доступа через прокси.

## Подготовка окружения

```bash
git clone https://github.com/A7EXZ/neo4j-security-proxy.git
cd neo4j-security-proxy
python3 -m venv venv
venv/bin/pip install -r requirements.txt
```

Локальные настройки хранятся в `.env`. Шаблон находится в `.env.example`.

Для локального Neo4j используется `bolt://127.0.0.1:7687`, потому что в текущем окружении `bolt://localhost:7687` может подвисать на подключении.

## Инициализация тестового графа

Команда ниже полностью очищает текущую Neo4j-базу и создает тестовый граф данных и граф политик:

```bash
venv/bin/python init_complex_data.py
```

Создаются:

- 6 пользователей;
- 4 отдела;
- 4 проекта;
- 6 документов;
- 6 политик безопасности;
- роли для чтения, создания, обновления и удаления документов.

## Запуск API

```bash
venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Пример dry-run запроса:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/cypher \
  -H 'Content-Type: application/json' \
  -H 'x-user-id: alice_it' \
  -d '{"query":"MATCH (d:Document) RETURN d.title","dry_run":true}'
```

Создание JWT для demo/API:

```bash
TOKEN=$(venv/bin/python scripts/create_jwt.py alice_it)
```

Пример выполнения через прокси:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/cypher \
  -H 'Content-Type: application/json' \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"query":"MATCH (d:Document) RETURN d.title AS title ORDER BY title"}'
```

## Тесты

Автономные unit-тесты:

```bash
venv/bin/pytest -q
```

Полный воспроизводимый эксперимент:

```bash
venv/bin/python scripts/run_experiment.py --iterations 50 --warmup 10
```

Эта команда пересоздает граф, экспортирует матрицы политик и сценариев, запускает тесты, 35 интеграционных сценариев, benchmark, scaling benchmark, SVG-графики и итоговую сводку.

Сценарии второго этапа с реальной Neo4j:

```bash
venv/bin/python scripts/run_scenarios.py --reset-each
```

Результаты сохраняются в `artifacts/scenario_results.csv`.

Матрица политик:

```bash
venv/bin/python scripts/export_policy_matrix.py
```

Результаты сохраняются в `artifacts/policy_matrix.csv` и `artifacts/policy_matrix.md`.

Матрица сценариев для отчета:

```bash
venv/bin/python scripts/export_scenario_matrix.py
```

Результаты сохраняются в `artifacts/scenario_matrix.csv` и `artifacts/scenario_matrix.md`.

## Benchmark

```bash
venv/bin/python scripts/benchmark.py --reset --iterations 50 --warmup 10
```

Результаты сохраняются в `artifacts/benchmark_results.csv`, сырые измерения по итерациям — в `artifacts/benchmark_results_samples.csv`.

Benchmark считает три значения:

- `raw_direct_mean_ms` — исходный запрос напрямую к Neo4j без политик;
- `secured_direct_mean_ms` — переписанный защищенный запрос напрямую к Neo4j;
- `proxy_mean_ms` — полный путь через прокси: переписывание, применение политик, выполнение.

Для оценки накладных расходов прокси используется `proxy_overhead_pct`, то есть сравнение `proxy_mean_ms` с `secured_direct_mean_ms`. Отдельное поле `security_cost_pct` показывает цену самих условий безопасности в Cypher. Кроме среднего значения сохраняются медиана, p95 и стандартное отклонение.

Сводка экспериментальной оценки:

```bash
venv/bin/python scripts/export_experiment_summary.py
```

Результат сохраняется в `artifacts/experiment_summary.md`.

Графики benchmark:

```bash
venv/bin/python scripts/generate_charts.py
```

Результаты:

- `artifacts/benchmark_proxy_overhead.svg`;
- `artifacts/benchmark_security_cost.svg`;
- `artifacts/benchmark_latency.svg`.

Scaling benchmark:

```bash
venv/bin/python scripts/scaling_benchmark.py --profiles small medium --iterations 10
venv/bin/python scripts/generate_charts.py
```

Результаты:

- `artifacts/scaling_benchmark.csv`;
- `artifacts/scaling_latency.svg`.

Несколько независимых серий benchmark:

```bash
venv/bin/python scripts/run_benchmark_series.py --series 3 --iterations 30 --warmup 10
```

Агрегированный результат сохраняется в `artifacts/benchmark_series_summary.csv`.

## Explain и аудит

Пример explain-запроса:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/explain \
  -H 'Content-Type: application/json' \
  -H 'x-user-id: alice_it' \
  -d '{"query":"MATCH (d:Document {id: '\''D1'\''}) RETURN d.title AS title"}'
```

Каждое решение доступа пишется в `artifacts/audit_log.csv`: пользователь, действие, решение, политики, hash запроса, число результатов и timings.

## Документы для диплома

- `docs/testing_methodology.md` — методология и методика экспериментальной оценки;
- `docs/lab_stand.md` — описание лабораторного стенда;
- `docs/threat_model.md` — модель угроз;
- `docs/formal_model.md` — формальная модель контроля доступа;
- `docs/traceability_matrix.md` — трассируемость требований;
- `docs/diagrams.md` — Mermaid-диаграммы;
- `docs/executive_summary.md` — краткая сводка экспериментального пакета;
- `docs/enhancement_coverage.md` — покрытие дополнительных усилений;
- `docs/roadmap_completion.md` — закрытие направлений дальнейших исследований из первой защиты;
- `docs/stage2_compliance.md` — соответствие требованиям второго этапа.

## Ограничения прототипа

Прототип намеренно поддерживает ограниченное подмножество Cypher, достаточное для экспериментальной проверки подхода:

- базовые запросы `MATCH ... RETURN`;
- фильтрация через `WHERE`;
- простые `CREATE`, `SET`, `DELETE`;
- запросы с явно указанными метками узлов.

Сложные конструкции `CALL`, `UNION`, `LOAD CSV`, запросы без меток и нераспознанные формы блокируются по принципу fail-closed.
