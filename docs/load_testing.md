# Нагрузочное тестирование

## Цель

Ранее в проекте использовался benchmark отдельных запросов. Он позволял сравнить `raw_direct`, `secured_direct` и `proxy`, но не моделировал параллельную работу нескольких клиентов через HTTP API.

Для закрытия этой границы добавлен отдельный load test. Его цель — оценить поведение прокси-сервиса при параллельной нагрузке:

- пропускную способность в запросах в секунду;
- процент ошибок;
- среднюю, медианную, p95 и p99 задержку;
- изменение задержек при росте числа одновременных клиентов.

## Команда запуска

Перед запуском необходимо поднять Neo4j, Redis, инициализировать тестовый граф и запустить API. Для проверки финального контура API запускается без встроенных исполнителей запросов, а выполнение запросов к Neo4j выносится в отдельный Redis-backed worker:

```bash
venv/bin/python init_complex_data.py

venv/bin/python scripts/run_request_worker.py \
  --queue neo4j.security.requests.load \
  --workers 4

venv/bin/python scripts/run_event_consumer.py \
  --queue neo4j.security.audit.load \
  --audit-log artifacts/request_broker_full_load_audit_log.csv

REQUEST_BROKER_BACKEND=redis \
REQUEST_BROKER_EMBEDDED_WORKERS=False \
REQUEST_BROKER_QUEUE=neo4j.security.requests.load \
REQUEST_BROKER_MAX_QUEUE=20000 \
REQUEST_BROKER_TIMEOUT_SECONDS=20 \
EVENT_BROKER_BACKEND=redis \
EVENT_BROKER_QUEUE=neo4j.security.audit.load \
venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Нагрузочный тест:

```bash
venv/bin/python scripts/load_test.py \
  --base-url http://127.0.0.1:8000 \
  --concurrency-levels 1,5,10,20,40,80,120,160,240,320 \
  --duration 15 \
  --warmup 5 \
  --timeout 25 \
  --output-prefix artifacts/request_broker_full_load_test
```

## Артефакты

Результаты сохраняются в:

- `artifacts/request_broker_full_load_test_samples.csv` — сырые измерения по каждому HTTP-запросу;
- `artifacts/request_broker_full_load_test_summary.csv` — агрегированная таблица по уровням параллелизма;
- `artifacts/request_broker_full_load_test_summary.json` — та же сводка в JSON;
- `artifacts/request_broker_full_load_audit_log.csv` — журнал аудита, обработанный через Redis consumer;
- `artifacts/request_broker_full_load/` — графики и Markdown-сводка по результатам.

## Метрики

В сводке фиксируются:

- `concurrency` — число одновременных клиентских воркеров;
- `total_requests` — общее число запросов за измеряемый интервал;
- `successful_requests` и `failed_requests` — число успешных и ошибочных запросов;
- `success_rate_pct` и `error_rate_pct` — доля успешных и ошибочных запросов;
- `throughput_rps` — пропускная способность в запросах в секунду;
- `mean_ms`, `median_ms`, `p95_ms`, `p99_ms` — показатели задержки;
- `stddev_ms` — разброс задержек;
- `min_ms`, `max_ms` — минимальное и максимальное время ответа.

## Warm-up

Перед измеряемым интервалом выполняется warm-up. Его результаты не включаются в итоговую статистику. Это снижает влияние холодного старта приложения, состояния соединений, кэшей и JVM Neo4j.

## Ограничения

Данный load test является лабораторным. Он не заменяет промышленное нагрузочное тестирование, потому что выполняется на локальном стенде и использует фиксированный набор запросов. Для промышленного внедрения потребуется отдельный профиль нагрузки на реальных данных, с целевыми SLA и мониторингом ресурсов CPU, RAM, диска, сети, Neo4j и Redis.
