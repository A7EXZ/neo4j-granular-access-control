# Покрытие согласованных усилений диплома

| # | Усиление | Статус | Артефакты |
|---:|---|---|---|
| 1 | Автоматические графики benchmark | Выполнено | `scripts/generate_charts.py`, `artifacts/*.svg` |
| 2 | Таблица политик | Выполнено | `scripts/export_policy_matrix.py`, `artifacts/policy_matrix.*` |
| 3 | Модель угроз | Выполнено | `docs/threat_model.md` |
| 4 | Trace/audit log | Выполнено | `app/core/audit_logger.py`, `artifacts/audit_log.csv` |
| 5 | Explain-режим API | Выполнено | `/api/v1/explain`, `explanation` в ответе |
| 6 | Формальная модель | Выполнено | `docs/formal_model.md` |
| 7 | Матрица трассируемости | Выполнено | `docs/traceability_matrix.md` |
| 8 | Классификация тестов по методам | Выполнено | `docs/testing_methodology.md`, `scenario_matrix.*` |
| 9 | Контроль воспроизводимости | Выполнено | `scripts/run_experiment.py` |
| 10 | Несколько серий benchmark | Выполнено | `scripts/run_benchmark_series.py`, `benchmark_series_summary.csv` |
| 11 | Объяснимые политики в PolicyManager | Выполнено | `get_security_policies`, `applied_policies` |
| 12 | Параметризованные запросы | Выполнено | `S31`, `S32` |
| 13 | Защита от user_id injection | Выполнено | `$security_user_id`, `S33` |
| 14 | Несколько меток узла | Выполнено для базового случая | unit-тест multi-label |
| 15 | `OPTIONAL MATCH` fail-closed | Выполнено | `S34` |
| 16 | Endpoint `/api/v1/explain` | Выполнено | `app/main.py` |
| 17 | Аудит в CSV | Выполнено | `artifacts/audit_log.csv` |
| 18 | Mermaid-диаграммы | Выполнено | `docs/diagrams.md` |
| 19 | Demo script | Выполнено | `scripts/demo.py` |
| 20 | Executive summary | Выполнено | `docs/executive_summary.md`, `artifacts/experiment_summary.md` |
| 21 | Synthetic graph и scaling benchmark | Выполнено | `init_synthetic_data.py`, `scripts/scaling_benchmark.py`, `artifacts/scaling_benchmark.csv` |
| 22 | JWT вместо SSO/OIDC как минимальная интеграция идентификации | Выполнено | `app/core/auth.py`, `scripts/create_jwt.py`, `tests/test_auth.py` |
