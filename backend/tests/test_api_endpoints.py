import pytest
from fastapi.testclient import TestClient
from backend.app import app
from backend.database import init_db
from backend.demo_data.seed_data import seed_database


@pytest.fixture(scope="module")
def client():
    init_db()
    seed_database()
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def auth_headers(client):
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "prakhar@riskmanager.ai", "password": "Password123!"}
    )
    assert login_resp.status_code == 200, f"Login failed: {login_resp.text}"
    token = login_resp.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "HEALTHY"


def test_auth_login_successful(client):
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "prakhar@riskmanager.ai", "password": "Password123!"}
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "access_token" in data
    assert data["email"] == "prakhar@riskmanager.ai"


def test_dashboard_endpoint(client, auth_headers):
    response = client.get("/api/v1/dashboard", headers=auth_headers)
    assert response.status_code == 200
    res_json = response.json()
    assert "data" in res_json
    data = res_json["data"]
    assert "pending_tokens" in data
    assert "recent_activity" in data


def test_investigations_list_endpoint(client, auth_headers):
    response = client.get("/api/v1/investigations", headers=auth_headers)
    assert response.status_code == 200
    res_json = response.json()
    assert "data" in res_json
    data = res_json["data"]
    assert isinstance(data, list)
    assert len(data) > 0


def test_settings_endpoint(client, auth_headers):
    response = client.get("/api/v1/settings", headers=auth_headers)
    assert response.status_code == 200
    res_json = response.json()
    assert "data" in res_json
    data = res_json["data"]
    assert "models" in data
    assert "llm_health" in data
    assert data["llm_health"]["fallback_engine"] == "DeterministicFinancialRulesEngine"
