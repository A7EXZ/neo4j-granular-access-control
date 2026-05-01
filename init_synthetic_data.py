import argparse
from dataclasses import dataclass

from neo4j import GraphDatabase

from app.config import settings


@dataclass
class SyntheticProfile:
    name: str
    users: int
    departments: int
    projects: int
    documents: int


PROFILES = {
    "small": SyntheticProfile("small", users=20, departments=5, projects=20, documents=200),
    "medium": SyntheticProfile("medium", users=100, departments=10, projects=100, documents=2_000),
    "large": SyntheticProfile("large", users=250, departments=20, projects=250, documents=10_000),
}


def chunked_range(size, chunk_size):
    for start in range(0, size, chunk_size):
        yield list(range(start, min(start + chunk_size, size)))


def init_synthetic_db(profile_name: str = "medium", chunk_size: int = 1000):
    profile = PROFILES[profile_name]
    driver = GraphDatabase.driver(
        settings.NEO4J_URI_DATA,
        auth=(settings.NEO4J_USER_DATA, settings.NEO4J_PASSWORD_DATA),
    )

    try:
        with driver.session() as session:
            print(f"Очистка базы данных для synthetic profile={profile.name}...")
            session.run("MATCH (n) DETACH DELETE n")

            print("Создание пользователей, отделов, проектов...")
            session.run(
                """
                UNWIND range(0, $departments - 1) AS i
                CREATE (:Department {id: 'DEP_' + toString(i), name: 'Department ' + toString(i)})
                """,
                departments=profile.departments,
            )
            session.run(
                """
                UNWIND range(0, $projects - 1) AS i
                CREATE (:Project {
                    id: 'P_' + toString(i),
                    name: 'Project ' + toString(i),
                    level: CASE i % 3 WHEN 0 THEN 'Public' WHEN 1 THEN 'Internal' ELSE 'Secret' END
                })
                """,
                projects=profile.projects,
            )
            session.run(
                """
                UNWIND range(0, $users - 1) AS i
                CREATE (:User {id: 'synthetic_user_' + toString(i), name: 'Synthetic User ' + toString(i)})
                """,
                users=profile.users,
            )

            print("Создание документов батчами...")
            for batch in chunked_range(profile.documents, chunk_size):
                session.run(
                    """
                    UNWIND $ids AS i
                    CREATE (:Document {
                        id: 'SD_' + toString(i),
                        title: 'Synthetic Document ' + toString(i),
                        type: CASE i % 4 WHEN 0 THEN 'Technical' WHEN 1 THEN 'Personal' WHEN 2 THEN 'Financial' ELSE 'Media' END,
                        sensitivity: CASE i % 3 WHEN 0 THEN 'Public' WHEN 1 THEN 'Internal' ELSE 'Secret' END
                    })
                    """,
                    ids=batch,
                )

            print("Создание связей данных...")
            session.run(
                """
                MATCH (u:User), (d:Department)
                WHERE toInteger(split(u.id, '_')[-1]) % $departments = toInteger(split(d.id, '_')[-1])
                CREATE (u)-[:MEMBER_OF]->(d)
                """,
                departments=profile.departments,
            )
            session.run(
                """
                MATCH (u:User), (p:Project)
                WHERE toInteger(split(u.id, '_')[-1]) % $projects = toInteger(split(p.id, '_')[-1]) % $projects
                   OR (toInteger(split(u.id, '_')[-1]) + 17) % $projects = toInteger(split(p.id, '_')[-1])
                CREATE (u)-[:WORKS_ON]->(p)
                """,
                projects=profile.projects,
            )
            session.run(
                """
                MATCH (p:Project), (d:Document)
                WHERE toInteger(split(d.id, '_')[-1]) % $projects = toInteger(split(p.id, '_')[-1])
                CREATE (p)-[:HAS_ACCESS_TO]->(d)
                """,
                projects=profile.projects,
            )
            session.run(
                """
                MATCH (d:Document), (dep:Department)
                WHERE toInteger(split(d.id, '_')[-1]) % $departments = toInteger(split(dep.id, '_')[-1])
                CREATE (d)-[:OWNED_BY]->(dep)
                """,
                departments=profile.departments,
            )

            print("Создание политик synthetic benchmark...")
            session.run(
                """
                CREATE (r_dev:Role {name: 'Developer'}),
                       (r_dept:Role {name: 'DepartmentMember'}),
                       (t_doc:Target {label: 'Document'})

                CREATE (pol_dev_read:Policy {name: 'SyntheticDeveloperProjectRead', action: 'READ'}),
                       (pat_dev_read:Pattern {cypher_fragment: '(u)-[:WORKS_ON]->(:Project)-[:HAS_ACCESS_TO]->(target)'})
                CREATE (pol_dev_read)-[:APPLIES_TO]->(t_doc),
                       (pol_dev_read)-[:REQUIRES_PATTERN]->(pat_dev_read),
                       (r_dev)-[:ALLOWS]->(pol_dev_read)

                CREATE (pol_dept_read:Policy {name: 'SyntheticDepartmentRead', action: 'READ'}),
                       (pat_dept_read:Pattern {cypher_fragment: '(u)-[:MEMBER_OF]->(:Department)<-[:OWNED_BY]-(target)'})
                CREATE (pol_dept_read)-[:APPLIES_TO]->(t_doc),
                       (pol_dept_read)-[:REQUIRES_PATTERN]->(pat_dept_read),
                       (r_dept)-[:ALLOWS]->(pol_dept_read)
                """
            )
            session.run(
                """
                MATCH (u:User), (r_dev:Role {name: 'Developer'}), (r_dept:Role {name: 'DepartmentMember'})
                WHERE toInteger(split(u.id, '_')[-1]) % 2 = 0
                CREATE (u)-[:HAS_ROLE]->(r_dev)
                WITH r_dept
                MATCH (u:User)
                WHERE toInteger(split(u.id, '_')[-1]) % 2 = 1
                CREATE (u)-[:HAS_ROLE]->(r_dept)
                """
            )

            print("Создание индексов...")
            session.run("CREATE INDEX synthetic_user_id IF NOT EXISTS FOR (u:User) ON (u.id)")
            session.run("CREATE INDEX synthetic_document_id IF NOT EXISTS FOR (d:Document) ON (d.id)")
            session.run("CREATE INDEX synthetic_project_id IF NOT EXISTS FOR (p:Project) ON (p.id)")

            counts = session.run(
                """
                MATCH (n)
                RETURN labels(n)[0] AS label, count(n) AS count
                ORDER BY label
                """
            )
            for record in counts:
                print(f"{record['label']}: {record['count']}")
    finally:
        driver.close()

    print(f"Synthetic profile {profile.name} initialized.")


def main():
    parser = argparse.ArgumentParser(description="Initialize synthetic graph for scaling benchmark.")
    parser.add_argument("--profile", choices=sorted(PROFILES), default="medium")
    parser.add_argument("--chunk-size", type=int, default=1000)
    args = parser.parse_args()

    init_synthetic_db(args.profile, args.chunk_size)


if __name__ == "__main__":
    main()
