# Сводка экспериментальной оценки

## Функциональные и security-сценарии

- Всего сценариев: 35
- Пройдено: 35
- Не пройдено: 0

### Распределение сценариев по классам

| Класс | Количество |
|---|---:|
| fail_closed | 3 |
| functional_positive | 18 |
| security_negative | 14 |

### Распределение сценариев по действиям

| Действие | Количество |
|---|---:|
| CREATE | 3 |
| DELETE | 4 |
| READ | 24 |
| UPDATE | 4 |

## Производительность

- Benchmark-сценариев: 10
- Средний proxy overhead: 1.66%
- Максимальный proxy overhead: 9.60%
- Процентный overhead используется как диагностическая метрика; приемка производительности выполняется по SLO-критерию нагрузочного тестирования.

| Сценарий | Категория | Mean raw, ms | Mean secured, ms | Mean proxy, ms | Proxy overhead, % |
|---|---|---:|---:|---:|---:|
| alice_read_all | positive_read | 2.015 | 2.078 | 2.003 | -3.61 |
| boss_read_all | positive_read | 1.658 | 1.862 | 1.902 | 2.16 |
| bob_read_personal | positive_read_with_where | 1.344 | 1.513 | 1.535 | 1.44 |
| charlie_point_lookup_allowed | point_lookup_allowed | 1.256 | 1.355 | 1.355 | 0.03 |
| alice_point_lookup_denied | point_lookup_denied | 1.124 | 1.030 | 1.129 | 9.60 |
| unknown_read_denied | negative_read | 1.437 | 1.125 | 1.120 | -0.52 |
| boss_count_documents | aggregate_read | 1.300 | 1.588 | 1.634 | 2.86 |
| bob_projected_ids | projection_read | 1.541 | 1.511 | 1.531 | 1.34 |
| alice_technical_filter | selective_read | 1.347 | 1.565 | 1.553 | -0.73 |
| compliance_no_read_policy | negative_read | 1.383 | 0.967 | 1.006 | 3.98 |

## Независимые серии benchmark

Процентный overhead для микрозапросов интерпретируется совместно с абсолютной разницей времени в миллисекундах.

| Сценарий | Средний overhead, % | Макс. overhead, % | Средняя абсолютная разница, ms | Макс. абсолютная разница, ms |
|---|---:|---:|---:|---:|
| alice_read_all | 8.41 | 12.16 | 0.157 | 0.236 |
| boss_read_all | 3.08 | 8.88 | 0.051 | 0.199 |
| bob_read_personal | -0.56 | 0.11 | -0.011 | 0.002 |
| charlie_point_lookup_allowed | 4.35 | 6.83 | 0.069 | 0.103 |
| alice_point_lookup_denied | -6.01 | -2.17 | -0.099 | -0.036 |
| unknown_read_denied | 5.14 | 8.22 | 0.068 | 0.109 |
| boss_count_documents | 84.37 | 95.57 | 1.564 | 1.788 |
| bob_projected_ids | 7.42 | 11.02 | 0.152 | 0.220 |
| alice_technical_filter | -0.26 | 7.18 | -0.014 | 0.124 |
| compliance_no_read_policy | 3.69 | 5.46 | 0.051 | 0.070 |

## Scaling benchmark

| Профиль | Документов | Запрос | Mean, ms | Median, ms | Result count |
|---|---:|---|---:|---:|---:|
| small | 200 | read_all_accessible | 5.258 | 4.696 | 20 |
| small | 200 | selective_type_filter | 4.448 | 4.044 | 10 |
| small | 200 | point_lookup_denied | 2.189 | 2.413 | 0 |
| medium | 2000 | read_all_accessible | 41.335 | 42.811 | 40 |
| medium | 2000 | selective_type_filter | 16.037 | 13.869 | 20 |
| medium | 2000 | point_lookup_denied | 1.823 | 1.734 | 0 |

## Нагрузочное тестирование по SLO-критерию

- SLO задержки: p95 <= 1000 мс
- SLO надежности: error rate <= 1.00%
- Максимальный пройденный профиль: 240 конкурентных клиентов
- Пропускная способность на этом профиле: 269.64 RPS
- p95 на этом профиле: 943.71 мс
