# Демонстрация брокера событий безопасности

## Цель

Проверить, что брокер сообщений используется не только на уровне кода, но и в реальном сценарии обработки запроса:

```text
HTTP API прокси -> Redis queue -> consumer -> audit_log.csv
```

## Условия

- Neo4j запущена через `neo4j.service`;
- Redis запущен в Docker-контейнере `diploma-redis`;
- очередь Redis: `neo4j.security.audit.demo`;
- API запущен с `EVENT_BROKER_BACKEND=redis`;
- consumer запущен командой `scripts/run_event_consumer.py`.

## Проверка состояния брокера до запросов

```json
{"backend":"redis","running":true,"queue":"neo4j.security.audit.demo","published":0}
```

Длина очереди до запросов:

```text
0
```

## Выполненные запросы

### Разрешенный запрос

Пользователь: `alice_it`.

```cypher
MATCH (d:Document) RETURN d.title AS title ORDER BY title
```

Результат:

```text
decision=allow
status=success
result_count=3
policy=DeveloperProjectDocumentRead
```

### Негативный запрос

Пользователь: `unknown_user`.

```cypher
MATCH (d:Document) RETURN d.title AS title ORDER BY title
```

Результат:

```text
decision=deny
status=success
result_count=0
```

## Проверка состояния брокера после запросов

```json
{"backend":"redis","running":true,"queue":"neo4j.security.audit.demo","published":2}
```

Длина очереди после обработки consumer:

```text
0
```

## Итоговый audit log

```csv
timestamp,user_id,action,decision,status,target_labels,policies,query_hash,result_count,transformation_time_ms,execution_time_ms
2026-05-18T22:35:07.596941+00:00,unknown_user,READ,deny,success,Document,,9ecd3a88cde880b5,0,917.887,172.783
2026-05-18T22:35:08.560098+00:00,alice_it,READ,allow,success,Document,DeveloperProjectDocumentRead,9ecd3a88cde880b5,3,619.988,342.022
```

## Вывод

Требование добавления брокера сообщений закрыто на уровне архитектуры и демонстрационного сценария. Прокси-сервис публикует события безопасности в Redis, а отдельный consumer обрабатывает эти события и записывает журнал аудита. Это отделяет основной контур обработки пользовательского запроса от фонового контура аудита.
