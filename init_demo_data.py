from neo4j import GraphDatabase

from app.config import settings


def init_demo_db():
    driver = GraphDatabase.driver(
        settings.NEO4J_URI_DATA,
        auth=(settings.NEO4J_USER_DATA, settings.NEO4J_PASSWORD_DATA),
    )

    try:
        with driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")

            session.run(
                """
                CREATE (u:User {id: 'user_123'})
                CREATE (r:Role {name: 'Employee'})
                CREATE (p:Policy {name: 'DocumentAccess'})
                CREATE (t:Target {label: 'Document'})
                CREATE (pat:Pattern {cypher_fragment: '(u)-[:WORKS_ON]->(:Project)-[:HAS_ACCESS_TO]->(target)'})

                CREATE (u)-[:HAS_ROLE]->(r)
                CREATE (r)-[:ALLOWS]->(p)
                CREATE (p)-[:APPLIES_TO]->(t)
                CREATE (p)-[:REQUIRES_PATTERN]->(pat)
                """
            )

            session.run(
                """
                CREATE (u:User {id: 'user_123', name: 'Иван'})
                CREATE (p1:Project {name: 'Секретный проект'})
                CREATE (p2:Project {name: 'Публичный проект'})
                CREATE (d1:Document {title: 'Секретный отчет', content: 'Конфиденциально'})
                CREATE (d2:Document {title: 'Общий отчет', content: 'Для всех'})

                CREATE (u)-[:WORKS_ON]->(p1)
                CREATE (p1)-[:HAS_ACCESS_TO]->(d1)
                """
            )
    finally:
        driver.close()

    print("Демонстрационные данные созданы.")


if __name__ == "__main__":
    init_demo_db()
