from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_policy_question_returns_sources():
    response = client.post(
        "/ask",
        json={"question": "How many casual leave days are available?"},
    )
    assert response.status_code == 200
    assert "sources" in response.json()


def test_demo_leave_balance():
    response = client.get("/leave-balance/demo_employee")
    assert response.status_code == 200
    assert response.json()["balances"]["casual"] == 8


def test_leave_request_validation():
    response = client.post(
        "/leave-requests",
        json={
            "employee_id": "demo_employee",
            "leave_type": "casual",
            "start_date": "2026-12-10",
            "end_date": "2026-12-11",
            "reason": "Personal work",
        },
    )
    assert response.status_code == 201
    assert response.json()["status"] == "pending_review"
