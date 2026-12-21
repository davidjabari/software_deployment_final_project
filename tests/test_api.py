import pytest
from fastapi.testclient import TestClient

from app.main import app, reset_store

client = TestClient(app, raise_server_exceptions=False)


@pytest.fixture(autouse=True)
def clean_store():
    reset_store()


def test_health_returns_ok():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_create_and_get_todo():
    r = client.post("/todos", json={"title": "finish ESOF401"})
    assert r.status_code == 201
    todo_id = r.json()["id"]

    r = client.get(f"/todos/{todo_id}")
    assert r.status_code == 200
    assert r.json()["title"] == "finish ESOF401"
    assert r.json()["done"] is False


def test_list_todos():
    client.post("/todos", json={"title": "a"})
    client.post("/todos", json={"title": "b"})
    r = client.get("/todos")
    assert r.status_code == 200
    assert len(r.json()) == 2


def test_delete_todo():
    todo_id = client.post("/todos", json={"title": "temp"}).json()["id"]
    assert client.delete(f"/todos/{todo_id}").status_code == 204
    assert client.get(f"/todos/{todo_id}").status_code == 404


def test_missing_todo_returns_404():
    assert client.get("/todos/999").status_code == 404


def test_empty_title_is_rejected():
    assert client.post("/todos", json={"title": ""}).status_code == 422


def test_simulated_error_returns_500():
    assert client.get("/simulate-error").status_code == 500


def test_metrics_endpoint_exposes_counters():
    client.get("/health")
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "http_requests_total" in r.text
    assert "http_request_duration_seconds" in r.text
