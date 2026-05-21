# Neo4j Granular Access Control Proxy

Исследовательский прототип гранулярного контроля доступа для графовой СУБД Neo4j на основе ReBAC/GBAC. Прокси-сервис принимает Cypher-запросы, идентифицирует пользователя, анализирует запрос, подбирает политики доступа, переписывает запрос с учетом графовых паттернов безопасности и выполняет его через контролируемый контур.

Финальная версия использует Redis не только как брокер событий аудита, но и как брокер основного контура выполнения запросов: HTTP API помещает защищенный запрос в очередь, query worker выполняет его в Neo4j и возвращает результат через reply-очередь.

## Возможности прототипа

- переписывание Cypher-запросов с внедрением условий доступа;
- получение политик из графа политик в Neo4j;
- выполнение запросов через прокси-слой и Redis-backed request broker;
- режим `dry_run` для просмотра переписанного запроса без выполнения;
- классификация действий `READ`, `CREATE`, `UPDATE`, `DELETE`;
- fail-closed поведение для неизвестных пользователей, неподдержанных конструкций и запросов без меток;
- публикация событий аудита в брокер сообщений (`in_memory` или Redis);
- выполнение запросов к Neo4j через брокер основного контура (`direct`, `in_memory` или Redis);
- тестовый граф и набор из 35 сценариев для второго этапа дипломной работы;
- benchmark прямого доступа к Neo4j и доступа через прокси;
- HTTP load test с одновременными клиентами, RPS, error rate и latency percentiles.

## Итоговые результаты экспериментов

Основные воспроизводимые артефакты находятся в `artifacts/`.

| Направление проверки | Результат |
|---|---|
| Функциональные и security-сценарии | 35 из 35 сценариев завершились ожидаемым результатом |
| Performance benchmark | средний overhead прокси-слоя `1.66 %`, максимальный overhead `9.60 %` |
| Scaling benchmark | проверено поведение на синтетических графах `small` и `medium` |
| Redis-брокер основного контура | запрос проходит цепочку `FastAPI -> Redis request queue -> query worker -> Neo4j -> Redis reply queue` |
| Нагрузочное тестирование полного контура | обработано `77747` HTTP-запросов, error rate `0 %` |
| Лабораторная емкость по SLO | до `320` одновременных клиентов при `379.82 RPS`, `p95 = 904.19 мс`, `p99 = 945.31 мс` |
| Стресс-зона | профиль `360` клиентов: `p95 = 1015.43 мс`, то есть выше SLO `1000 мс` |

Итоговая SLO-сводка: `artifacts/performance_acceptance.md`.
Полная таблица финального нагрузочного тестирования: `artifacts/request_broker_combined_load_test_summary.csv`.
Графики и Markdown-отчет по финальному нагрузочному тестированию: `artifacts/request_broker_combined_load/`.

## Подготовка окружения

```bash
git clone https://github.com/A7EXZ/neo4j-granular-access-control.git
cd neo4j-granular-access-control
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

По умолчанию события аудита проходят через in-memory очередь. Для проверки внешнего брокера событий можно использовать Redis:

```bash
EVENT_BROKER_BACKEND=redis
EVENT_BROKER_URL=redis://localhost:6379/0
EVENT_BROKER_QUEUE=neo4j.security.audit
```

Consumer событий:

```bash
venv/bin/python scripts/run_event_consumer.py
```

Статус брокера:

```bash
curl http://127.0.0.1:8000/api/v1/broker/status
```

## Redis-брокер основного контура

Помимо очереди аудита прототип поддерживает брокер выполнения запросов к Neo4j. В этом режиме публичный API не обращается к Neo4j напрямую: после анализа и модификации Cypher прокси публикует execution job в Redis-очередь, worker забирает задание, выполняет запрос в Neo4j и возвращает результат через reply-очередь. Такой режим отделяет прием HTTP-запросов от контролируемого выполнения запросов к БД и позволяет ограничивать глубину очереди, число worker-ов и таймаут ожидания результата.

Запуск API с Redis в основном контуре:

```bash
REQUEST_BROKER_BACKEND=redis \
REQUEST_BROKER_URL=redis://localhost:6379/0 \
REQUEST_BROKER_QUEUE=neo4j.security.requests \
REQUEST_BROKER_WORKERS=4 \
REQUEST_BROKER_EMBEDDED_WORKERS=True \
REQUEST_BROKER_MAX_QUEUE=10000 \
REQUEST_BROKER_TIMEOUT_SECONDS=10 \
venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Для более строгой схемы с отдельным процессом worker API можно запустить без встроенных worker-ов:

```bash
REQUEST_BROKER_BACKEND=redis \
REQUEST_BROKER_EMBEDDED_WORKERS=False \
venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

А в другом терминале запустить исполнителей очереди:

```bash
venv/bin/python scripts/run_request_worker.py --workers 4
```

Для одновременной проверки Redis как брокера выполнения запросов и брокера аудита можно добавить:

```bash
EVENT_BROKER_BACKEND=redis \
EVENT_BROKER_QUEUE=neo4j.security.audit
```

Статус `/api/v1/broker/status` возвращает две секции: `request_broker` для основного контура выполнения запросов и `audit_broker` для фоновой обработки событий аудита.

## Нагрузочное тестирование

HTTP load test выполняет запросы к публичному API прокси несколькими одновременными клиентами. Для финального эксперимента использовался полный контур: FastAPI, JWT-аутентификация, анализ и модификация Cypher, Redis-брокер выполнения запросов, query worker, Neo4j, Redis-брокер событий аудита и audit consumer.

```bash
venv/bin/python scripts/load_test.py \
  --base-url http://127.0.0.1:8000 \
  --concurrency-levels 1,5,10,20,40,80,120,160,240,320,360,400,480,640 \
  --duration 15 \
  --warmup 5 \
  --output-prefix artifacts/request_broker_combined_load_test
```

Результаты:

- `artifacts/request_broker_combined_load_test_summary.csv`;
- `artifacts/request_broker_combined_load/`;
- `artifacts/performance_acceptance.md`;
- `artifacts/performance_slo_sensitivity.md`.

Сгенерировать Markdown-отчет и графики можно так:

```bash
venv/bin/python scripts/generate_load_test_report.py \
  --summary artifacts/request_broker_combined_load_test_summary.csv \
  --output-dir artifacts/request_broker_combined_load

venv/bin/python scripts/evaluate_performance_acceptance.py \
  --summary artifacts/request_broker_combined_load_test_summary.csv

venv/bin/python scripts/evaluate_slo_sensitivity.py \
  --summary artifacts/request_broker_combined_load_test_summary.csv
```

## Документы для диплома

- `docs/testing_methodology.md` — методология и методика экспериментальной оценки;
- `docs/load_testing.md` — методика HTTP-нагрузочного тестирования;
- `docs/message_broker.md` — описание Redis-брокера основного контура и событий аудита;
- `docs/lab_stand.md` — описание лабораторного стенда;
- `docs/threat_model.md` — модель угроз;
- `docs/formal_model.md` — формальная модель контроля доступа;
- `docs/performance_acceptance_methodology.md` — обоснование перехода от процентного overhead к SLO-оценке;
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
