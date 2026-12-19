from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from src.bootstrap import create_app
from src.config import Settings


def test_published_contract_matches_the_checked_in_operations():
    contract = yaml.safe_load(Path("openapi.yaml").read_text())
    with TestClient(create_app(Settings(database_url="memory"))) as client:
        served = client.get("/openapi.json").json()
        assert (
            served["paths"]["/api/v1/submissions"]["post"]["responses"]
            == contract["paths"]["/api/v1/submissions"]["post"]["responses"]
        )
        assert {k for k in served["paths"] if k.startswith("/api/v1")} == set(contract["paths"])
        assert "run_id" in contract["components"]["schemas"]["Submission"]["properties"]


def test_missing_token_returns_a_correlated_english_problem():
    with TestClient(create_app(Settings(database_url="memory"))) as client:
        response = client.get("/api/v1/courses")
        assert response.status_code == 401
        assert response.json()["request_id"] == response.headers["X-Request-ID"]
        assert response.json()["message"] == "Valid bearer token required"
