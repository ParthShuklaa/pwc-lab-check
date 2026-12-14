from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_create_claim():
    r = client.post("/claims", json={"title": "Taxi", "amount_inr": 450})
    assert r.status_code == 201 and r.json()["id"] >= 1


def test_policy_limit_returns_422():
    r = client.post("/claims", json={"title": "Laptop", "amount_inr": 90000})
    assert r.status_code == 422
