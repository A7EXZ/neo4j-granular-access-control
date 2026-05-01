# Матрица политик безопасности

| Роль | Политика | Действие | Target | Graph pattern |
|---|---|---|---|---|
| DocumentCreator | DocumentCreate | CREATE | Document | `true` |
| ComplianceOfficer | ArchivedDocumentDelete | DELETE | Document | `(u)-[:HAS_CLEARANCE]->(:Clearance {level: "Compliance"}) AND (target)-[:TAGGED_AS]->(:Tag {name: "Archived"})` |
| DepartmentMember | DepartmentOwnedDocumentRead | READ | Document | `(u)-[:MEMBER_OF]->(:Department)<-[:OWNED_BY]-(target)` |
| Developer | DeveloperProjectDocumentRead | READ | Document | `(u)-[:WORKS_ON]->(:Project)-[:HAS_ACCESS_TO]->(target)` |
| Executive | ExecutiveManagedDocumentRead | READ | Document | `(u)-[:MANAGES]->(:Project)-[:HAS_ACCESS_TO]->(target)` |
| DocumentEditor | ProjectDocumentUpdate | UPDATE | Document | `(u)-[:WORKS_ON]->(:Project)-[:HAS_ACCESS_TO]->(target)` |
