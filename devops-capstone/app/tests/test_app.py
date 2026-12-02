import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from main import app  # noqa: E402


def client():
    app.config["TESTING"] = True
    return app.test_client()


def test_health():
    r = client().get("/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"


def test_metrics_exposed():
    c = client()
    c.get("/")
    r = c.get("/metrics")
    assert r.status_code == 200
    assert b"http_requests_total" in r.data


def test_task_crud():
    c = client()
    r = c.post("/api/tasks", json={"title": "write report"})
    assert r.status_code == 201
    tid = r.get_json()["id"]
    assert c.put(f"/api/tasks/{tid}", json={"done": True}).get_json()["done"]
    assert c.delete(f"/api/tasks/{tid}").status_code == 204
    assert c.delete(f"/api/tasks/{tid}").status_code == 404


def test_validation():
    assert client().post("/api/tasks", json={}).status_code == 400
