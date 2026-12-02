"""Task Tracker API - sample application for the DevOps capstone.

Exposes: REST endpoints, /health, /ready and Prometheus /metrics.
Logs are emitted as JSON so Loki/Promtail can parse them easily.
"""
import json
import logging
import os
import time
import uuid

from flask import Flask, Response, g, jsonify, request
from prometheus_client import (CONTENT_TYPE_LATEST, Counter, Histogram,
                               generate_latest)

APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
APP_SLOT = os.getenv("APP_SLOT", "local")  # blue / green / local


class JsonFormatter(logging.Formatter):
    def format(self, record):
        payload = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "msg": record.getMessage(),
            "version": APP_VERSION,
            "slot": APP_SLOT,
        }
        for key in ("method", "path", "status", "duration_ms", "request_id"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        return json.dumps(payload)


handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
logger = logging.getLogger("taskapp")
logger.setLevel(os.getenv("LOG_LEVEL", "INFO"))
logger.addHandler(handler)
logger.propagate = False

REQUESTS = Counter("http_requests_total", "Total HTTP requests",
                   ["method", "endpoint", "status"])
LATENCY = Histogram("http_request_duration_seconds", "Request latency",
                    ["endpoint"])

app = Flask(__name__)
TASKS = {}


@app.before_request
def start_timer():
    g.start = time.time()
    g.request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))


@app.after_request
def record(response):
    duration = time.time() - g.start
    endpoint = request.url_rule.rule if request.url_rule else "unmatched"
    REQUESTS.labels(request.method, endpoint, response.status_code).inc()
    LATENCY.labels(endpoint).observe(duration)
    if endpoint != "/metrics":
        logger.info("request", extra={
            "method": request.method, "path": request.path,
            "status": response.status_code,
            "duration_ms": round(duration * 1000, 2),
            "request_id": g.request_id})
    response.headers["X-Request-ID"] = g.request_id
    return response


@app.get("/")
def index():
    return jsonify(service="task-tracker", version=APP_VERSION, slot=APP_SLOT)


@app.get("/health")
def health():
    return jsonify(status="ok"), 200


@app.get("/ready")
def ready():
    return jsonify(status="ready"), 200


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


@app.get("/api/tasks")
def list_tasks():
    return jsonify(list(TASKS.values()))


@app.post("/api/tasks")
def create_task():
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    if not title:
        return jsonify(error="title is required"), 400
    task_id = str(uuid.uuid4())
    TASKS[task_id] = {"id": task_id, "title": title, "done": False}
    return jsonify(TASKS[task_id]), 201


@app.put("/api/tasks/<task_id>")
def update_task(task_id):
    task = TASKS.get(task_id)
    if not task:
        return jsonify(error="not found"), 404
    data = request.get_json(silent=True) or {}
    task["done"] = bool(data.get("done", task["done"]))
    return jsonify(task)


@app.delete("/api/tasks/<task_id>")
def delete_task(task_id):
    if TASKS.pop(task_id, None) is None:
        return jsonify(error="not found"), 404
    return "", 204


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
