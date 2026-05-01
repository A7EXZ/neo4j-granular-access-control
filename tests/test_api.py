import asyncio

from app.main import root


def test_root_endpoint_reports_service_running():
    response = asyncio.run(root())

    assert response == {
        "message": "Welcome to Neo4j Security Proxy",
        "status": "running",
    }
