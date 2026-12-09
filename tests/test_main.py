
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200


def test_plan_endpoint():
    response = client.post("/plan", json={})
    assert response.status_code in [200, 400, 422]
