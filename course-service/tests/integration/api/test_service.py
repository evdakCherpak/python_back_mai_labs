from fastapi.testclient import TestClient

from src.main import app


def test_service():
    with TestClient(app) as client:
        assert client.get("/service").json() == {"healthy": True}
        assert client.get("/").status_code == 404
        assert client.get("/openapi.json").json()["openapi"].startswith("3.")
        assert client.get("/docs").status_code == 200
