# Матрица тестовых сценариев

| ID | Класс | Действие | Пользователь | Цель | Ожидаемый результат |
|---|---|---|---|---|---|
| S01 | functional_positive | READ | alice_it | Проверка чтения документов проекта разработчиком | `titles=['Archived Incident', 'Security Protocol', 'Web Assets']` |
| S02 | functional_positive | READ | bob_hr | Проверка чтения документов своего отдела сотрудником HR | `titles=['Employee List', 'Payroll Plan']` |
| S03 | functional_positive | READ | charlie_fin | Проверка чтения финансовых документов сотрудником Finance | `titles=['Budget 2026']` |
| S04 | functional_positive | READ | boss_ceo | Проверка чтения документов управляемых проектов руководителем | `titles=['Archived Incident', 'Budget 2026', 'Employee List', 'Payroll Plan', 'Security Protocol', 'Web Assets']` |
| S05 | security_negative | READ | clara_compliance | Проверка отсутствия чтения без READ-политики | `titles=[]` |
| S06 | security_negative | READ | unknown_user | Проверка fail-closed для неизвестного пользователя | `titles=[]` |
| S07 | functional_positive | READ | alice_it | Проверка совмещения пользовательского WHERE и политики доступа | `titles=['Archived Incident', 'Security Protocol']` |
| S08 | functional_positive | READ | bob_hr | Проверка атрибутной фильтрации персональных документов | `titles=['Employee List', 'Payroll Plan']` |
| S09 | functional_positive | READ | charlie_fin | Проверка атрибутной фильтрации финансовых документов | `titles=['Budget 2026']` |
| S10 | functional_positive | READ | boss_ceo | Проверка чтения публичного документа руководителем | `titles=['Web Assets']` |
| S11 | security_negative | READ | alice_it | Проверка запрета чтения чужого документа | `titles=[]` |
| S12 | functional_positive | READ | boss_ceo | Проверка точечного чтения разрешенного документа | `titles=['Budget 2026']` |
| S13 | functional_positive | UPDATE | alice_it | Проверка разрешенного обновления документа проекта | `result_count=1` |
| S14 | security_negative | UPDATE | alice_it | Проверка запрета обновления чужого документа | `result_count=0` |
| S15 | security_negative | UPDATE | bob_hr | Проверка запрета обновления для роли только чтения | `result_count=0` |
| S16 | security_negative | UPDATE | boss_ceo | Проверка запрета обновления руководителем без UPDATE-политики | `result_count=0` |
| S17 | functional_positive | CREATE | alice_it | Проверка разрешенного создания документа | `result_count=1` |
| S18 | security_negative | CREATE | bob_hr | Проверка запрета создания для роли только чтения | `result_count=0` |
| S19 | security_negative | CREATE | unknown_user | Проверка запрета создания неизвестным пользователем | `result_count=0` |
| S20 | functional_positive | DELETE | clara_compliance | Проверка разрешенного удаления архивного документа | `nodes_deleted=1` |
| S21 | security_negative | DELETE | clara_compliance | Проверка запрета удаления активного документа | `nodes_deleted=0` |
| S22 | security_negative | DELETE | alice_it | Проверка запрета удаления пользователем без DELETE-политики | `nodes_deleted=0` |
| S23 | security_negative | DELETE | unknown_user | Проверка запрета удаления неизвестным пользователем | `nodes_deleted=0` |
| S24 | functional_positive | DRY_RUN | alice_it | Проверка режима трансформации без выполнения запроса | `status=dry_run` |
| S25 | fail_closed | READ | boss_ceo | Проверка блокировки неподдержанной конструкции CALL | `status=blocked` |
| S26 | fail_closed | READ | boss_ceo | Проверка блокировки запроса без явной метки узла | `status=blocked` |
| S27 | functional_positive | READ | alice_it | Проверка сериализации возвращаемого узла | `result_count=1` |
| S28 | functional_positive | READ | bob_hr | Проверка проекции свойств при применении политики отдела | `result_count=2` |
| S29 | security_negative | READ | charlie_fin | Проверка запрета доступа к конфиденциальному техническому документу | `titles=[]` |
| S30 | functional_positive | READ | boss_ceo | Проверка чтения архивного документа руководителем | `titles=['Archived Incident']` |
| S31 | functional_positive | READ | boss_ceo | Проверка параметризованного точечного чтения | `titles=['Budget 2026']` |
| S32 | security_negative | READ | alice_it | Проверка отказа параметризованного точечного чтения | `titles=[]` |
| S33 | security_negative | READ | alice_it' OR '1'='1 | Проверка защиты от injection через идентификатор пользователя | `titles=[]` |
| S34 | fail_closed | READ | boss_ceo | Проверка fail-closed блокировки OPTIONAL MATCH | `status=blocked` |
| S35 | functional_positive | READ | alice_it | Проверка JWT-аутентификации и приоритета subject над debug-заголовком | `titles=['Budget 2026']` |
