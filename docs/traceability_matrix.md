# Матрица трассируемости требований

| Требование | Реализация | Проверка | Артефакт |
|---|---|---|---|
| Гранулярный контроль доступа к документам | ReBAC-фильтры в `QueryRewriter` | `S01-S12`, `S27-S30` | `scenario_results.csv` |
| Политики на чтение | `DeveloperProjectDocumentRead`, `ExecutiveManagedDocumentRead`, `DepartmentOwnedDocumentRead` | `S01-S12`, `S29-S32` | `policy_matrix.csv` |
| Политика на создание | `DocumentCreate` | `S17-S19` | `scenario_results.csv` |
| Политика на обновление | `ProjectDocumentUpdate` | `S13-S16` | `scenario_results.csv` |
| Политика на удаление | `ArchivedDocumentDelete` | `S20-S23` | `scenario_results.csv` |
| Fail-closed для неизвестных пользователей | отсутствие политик приводит к `WHERE false` | `S06`, `S19`, `S23` | `scenario_results.csv` |
| Fail-closed для неподдержанного Cypher | блокировка `CALL`, `OPTIONAL MATCH` и запросов без меток | `S25`, `S26`, `S34` | `scenario_results.csv` |
| Защита от injection через user_id | `$security_user_id` как параметр Cypher | `S33` | `scenario_results.csv` |
| Объяснимость решений доступа | `/api/v1/explain`, `applied_policies`, `decision` | unit/API проверки, demo | `audit_log.csv` |
| Аудит решений доступа | `AuditLogger` | генерация `audit_log.csv` при сценариях | `artifacts/audit_log.csv` |
| Оценка производительности | `scripts/benchmark.py` | 10 benchmark-сценариев | `benchmark_results.csv` |
| Воспроизводимость эксперимента | `scripts/run_experiment.py` | полный pipeline | `artifacts/` |

