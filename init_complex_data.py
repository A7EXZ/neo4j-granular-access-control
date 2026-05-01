from neo4j import GraphDatabase

from app.config import settings


def init_complex_db():
    driver = GraphDatabase.driver(
        settings.NEO4J_URI_DATA,
        auth=(settings.NEO4J_USER_DATA, settings.NEO4J_PASSWORD_DATA),
    )

    try:
        with driver.session() as session:
            print("Очистка базы данных...")
            session.run("MATCH (n) DETACH DELETE n")

            print("Создание тестового графа данных...")
            session.run(
                """
                CREATE (it:Department {id: 'DEP_IT', name: 'IT'}),
                       (hr:Department {id: 'DEP_HR', name: 'HR'}),
                       (fin:Department {id: 'DEP_FIN', name: 'Finance'}),
                       (sec:Department {id: 'DEP_SEC', name: 'Security'})

                CREATE (security:Project {id: 'P1', name: 'Security Core', level: 'Secret'}),
                       (web:Project {id: 'P2', name: 'Public Web', level: 'Public'}),
                       (audit:Project {id: 'P3', name: 'Annual Audit', level: 'Internal'}),
                       (payroll:Project {id: 'P4', name: 'Payroll Migration', level: 'Personal'})

                CREATE (d1:Document {id: 'D1', title: 'Security Protocol', type: 'Technical', sensitivity: 'Secret'}),
                       (d2:Document {id: 'D2', title: 'Employee List', type: 'Personal', sensitivity: 'Confidential'}),
                       (d3:Document {id: 'D3', title: 'Budget 2026', type: 'Financial', sensitivity: 'Internal'}),
                       (d4:Document {id: 'D4', title: 'Web Assets', type: 'Media', sensitivity: 'Public'}),
                       (d5:Document {id: 'D5', title: 'Payroll Plan', type: 'Personal', sensitivity: 'Confidential'}),
                       (d6:Document {id: 'D6', title: 'Archived Incident', type: 'Technical', sensitivity: 'Archived'})

                CREATE (archived:Tag {name: 'Archived'}),
                       (compliance:Clearance {level: 'Compliance'})

                CREATE (security)-[:HAS_ACCESS_TO]->(d1),
                       (web)-[:HAS_ACCESS_TO]->(d4),
                       (audit)-[:HAS_ACCESS_TO]->(d2),
                       (audit)-[:HAS_ACCESS_TO]->(d3),
                       (payroll)-[:HAS_ACCESS_TO]->(d5),
                       (security)-[:HAS_ACCESS_TO]->(d6)

                CREATE (d1)-[:OWNED_BY]->(sec),
                       (d2)-[:OWNED_BY]->(hr),
                       (d3)-[:OWNED_BY]->(fin),
                       (d4)-[:OWNED_BY]->(it),
                       (d5)-[:OWNED_BY]->(hr),
                       (d6)-[:OWNED_BY]->(sec),
                       (d6)-[:TAGGED_AS]->(archived)

                CREATE (alice:User {id: 'alice_it', name: 'Alice'}),
                       (bob:User {id: 'bob_hr', name: 'Bob'}),
                       (charlie:User {id: 'charlie_fin', name: 'Charlie'}),
                       (boss:User {id: 'boss_ceo', name: 'CEO'}),
                       (clara:User {id: 'clara_compliance', name: 'Clara'}),
                       (unknown:User {id: 'unknown_user', name: 'Unknown'})

                CREATE (alice)-[:MEMBER_OF]->(it),
                       (bob)-[:MEMBER_OF]->(hr),
                       (charlie)-[:MEMBER_OF]->(fin),
                       (clara)-[:MEMBER_OF]->(sec),
                       (clara)-[:HAS_CLEARANCE]->(compliance)

                CREATE (alice)-[:WORKS_ON]->(security),
                       (alice)-[:WORKS_ON]->(web),
                       (bob)-[:WORKS_ON]->(payroll),
                       (charlie)-[:WORKS_ON]->(audit)

                CREATE (boss)-[:MANAGES]->(security),
                       (boss)-[:MANAGES]->(web),
                       (boss)-[:MANAGES]->(audit),
                       (boss)-[:MANAGES]->(payroll)
                """
            )

            print("Создание графа политик...")
            session.run(
                """
                CREATE (r_dev:Role {name: 'Developer'}),
                       (r_exec:Role {name: 'Executive'}),
                       (r_dept:Role {name: 'DepartmentMember'}),
                       (r_editor:Role {name: 'DocumentEditor'}),
                       (r_creator:Role {name: 'DocumentCreator'}),
                       (r_compliance:Role {name: 'ComplianceOfficer'})

                CREATE (t_doc:Target {label: 'Document'})

                CREATE (pol_dev_read:Policy {name: 'DeveloperProjectDocumentRead', action: 'READ'}),
                       (pat_dev_read:Pattern {cypher_fragment: '(u)-[:WORKS_ON]->(:Project)-[:HAS_ACCESS_TO]->(target)'})
                CREATE (pol_dev_read)-[:APPLIES_TO]->(t_doc),
                       (pol_dev_read)-[:REQUIRES_PATTERN]->(pat_dev_read),
                       (r_dev)-[:ALLOWS]->(pol_dev_read)

                CREATE (pol_exec_read:Policy {name: 'ExecutiveManagedDocumentRead', action: 'READ'}),
                       (pat_exec_read:Pattern {cypher_fragment: '(u)-[:MANAGES]->(:Project)-[:HAS_ACCESS_TO]->(target)'})
                CREATE (pol_exec_read)-[:APPLIES_TO]->(t_doc),
                       (pol_exec_read)-[:REQUIRES_PATTERN]->(pat_exec_read),
                       (r_exec)-[:ALLOWS]->(pol_exec_read)

                CREATE (pol_dept_read:Policy {name: 'DepartmentOwnedDocumentRead', action: 'READ'}),
                       (pat_dept_read:Pattern {cypher_fragment: '(u)-[:MEMBER_OF]->(:Department)<-[:OWNED_BY]-(target)'})
                CREATE (pol_dept_read)-[:APPLIES_TO]->(t_doc),
                       (pol_dept_read)-[:REQUIRES_PATTERN]->(pat_dept_read),
                       (r_dept)-[:ALLOWS]->(pol_dept_read)

                CREATE (pol_editor_update:Policy {name: 'ProjectDocumentUpdate', action: 'UPDATE'}),
                       (pat_editor_update:Pattern {cypher_fragment: '(u)-[:WORKS_ON]->(:Project)-[:HAS_ACCESS_TO]->(target)'})
                CREATE (pol_editor_update)-[:APPLIES_TO]->(t_doc),
                       (pol_editor_update)-[:REQUIRES_PATTERN]->(pat_editor_update),
                       (r_editor)-[:ALLOWS]->(pol_editor_update)

                CREATE (pol_creator_create:Policy {name: 'DocumentCreate', action: 'CREATE'}),
                       (pat_creator_create:Pattern {cypher_fragment: 'true'})
                CREATE (pol_creator_create)-[:APPLIES_TO]->(t_doc),
                       (pol_creator_create)-[:REQUIRES_PATTERN]->(pat_creator_create),
                       (r_creator)-[:ALLOWS]->(pol_creator_create)

                CREATE (pol_compliance_delete:Policy {name: 'ArchivedDocumentDelete', action: 'DELETE'}),
                       (pat_compliance_delete:Pattern {cypher_fragment: '(u)-[:HAS_CLEARANCE]->(:Clearance {level: \"Compliance\"}) AND (target)-[:TAGGED_AS]->(:Tag {name: \"Archived\"})'})
                CREATE (pol_compliance_delete)-[:APPLIES_TO]->(t_doc),
                       (pol_compliance_delete)-[:REQUIRES_PATTERN]->(pat_compliance_delete),
                       (r_compliance)-[:ALLOWS]->(pol_compliance_delete)
                """
            )

            print("Назначение ролей пользователям...")
            session.run(
                """
                MATCH (alice:User {id: 'alice_it'}), (bob:User {id: 'bob_hr'}),
                      (charlie:User {id: 'charlie_fin'}), (boss:User {id: 'boss_ceo'}),
                      (clara:User {id: 'clara_compliance'}),
                      (r_dev:Role {name: 'Developer'}), (r_exec:Role {name: 'Executive'}),
                      (r_dept:Role {name: 'DepartmentMember'}), (r_editor:Role {name: 'DocumentEditor'}),
                      (r_creator:Role {name: 'DocumentCreator'}), (r_compliance:Role {name: 'ComplianceOfficer'})
                CREATE (alice)-[:HAS_ROLE]->(r_dev),
                       (alice)-[:HAS_ROLE]->(r_editor),
                       (alice)-[:HAS_ROLE]->(r_creator),
                       (bob)-[:HAS_ROLE]->(r_dept),
                       (charlie)-[:HAS_ROLE]->(r_dept),
                       (boss)-[:HAS_ROLE]->(r_exec),
                       (clara)-[:HAS_ROLE]->(r_compliance)
                """
            )

            print("Создание индексов...")
            session.run("CREATE INDEX user_id IF NOT EXISTS FOR (u:User) ON (u.id)")
            session.run("CREATE INDEX document_id IF NOT EXISTS FOR (d:Document) ON (d.id)")
            session.run("CREATE INDEX policy_action IF NOT EXISTS FOR (p:Policy) ON (p.action)")
    finally:
        driver.close()

    print("Комплексная база данных успешно инициализирована.")


if __name__ == "__main__":
    init_complex_db()
