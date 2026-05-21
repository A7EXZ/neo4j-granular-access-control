# Демонстрация Redis-брокера основного контура

## Проверяемое требование

Проверялось не только наличие Redis для фонового аудита, но и использование брокера сообщений в основном контуре обработки пользовательского запроса. В проверяемом режиме Cypher-запрос после анализа и модификации помещается в Redis-очередь, затем worker забирает задание, выполняет запрос в Neo4j и возвращает результат в reply-очередь.

## Проверенный контур

```text
client -> FastAPI proxy -> Redis request queue -> query worker -> Neo4j
       <- FastAPI proxy <- Redis reply queue   <- query worker <-
```

## Smoke-test

API был запущен с параметрами:

```bash
REQUEST_BROKER_BACKEND=redis
REQUEST_BROKER_WORKERS=4
REQUEST_BROKER_MAX_QUEUE=10000
REQUEST_BROKER_TIMEOUT_SECONDS=10
EVENT_BROKER_BACKEND=redis
```

После выполнения тестового Cypher-запроса endpoint `/api/v1/broker/status` показал:

```json
{
  "request_broker": {
    "backend": "redis",
    "running": true,
    "queue": "neo4j.security.requests",
    "workers": 4,
    "submitted": 1,
    "completed": 1,
    "failed": 0,
    "timed_out": 0,
    "overloaded": 0
  }
}
```

Это подтверждает, что запрос был поставлен в Redis-очередь и обработан query worker-ом.

## Проверка под нагрузкой

Короткий нагрузочный прогон через Redis-брокер основного контура:

| Одновременные клиенты | Запросов | RPS | p95, мс | Ошибки |
|---:|---:|---:|---:|---:|
| 1 | 913 | 114.10 | 10.58 | 0.00 % |
| 10 | 1518 | 189.14 | 67.26 | 0.00 % |
| 40 | 1484 | 182.46 | 262.64 | 0.00 % |
| 80 | 1568 | 187.98 | 470.60 | 0.00 % |

После прогона статус брокера показал:

```json
{
  "submitted": 6849,
  "completed": 6849,
  "failed": 0,
  "timed_out": 0,
  "overloaded": 0
}
```

## Разделение процессов

Также проверен режим, при котором API не запускает встроенные worker-ы:

```bash
REQUEST_BROKER_BACKEND=redis
REQUEST_BROKER_EMBEDDED_WORKERS=False
```

Worker запускался отдельным процессом:

```bash
venv/bin/python scripts/run_request_worker.py --queue neo4j.security.requests.external_test --workers 2
```

Тестовый запрос `MATCH (d:Document) RETURN count(d) AS count` был успешно обработан через внешнюю Redis-очередь и отдельный worker-процесс.

## Интерпретация

Redis теперь используется не только для событий аудита. В основном контуре он выполняет функцию брокера заданий выполнения запросов, ограничивает глубину очереди и позволяет отделить прием HTTP-запросов от выполнения обращений к Neo4j. При перегрузке прототип может возвращать управляемые ответы `503` или `504`, а не неограниченно накапливать работу внутри обработчиков API.
