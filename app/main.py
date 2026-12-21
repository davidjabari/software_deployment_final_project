"""Small to-do list API for the ESOF401 final assignment.

Endpoints
  GET    /todos            list all to-dos
  POST   /todos            create a to-do
  GET    /todos/{id}       get one to-do
  DELETE /todos/{id}       delete a to-do
  GET    /health           health check (used by Docker and the pipeline)
  GET    /metrics          Prometheus metrics
  GET    /simulate-error   always fails with 500, used to create error traffic
"""
import logging
import threading
import time

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from pydantic import BaseModel, Field

from app.logger import STUDENT_ID, STUDENT_NAME, get_logger, log

APP_VERSION = "1.0.0"
logger = get_logger()
app = FastAPI(title=f"To-do API - {STUDENT_NAME} ({STUDENT_ID})", version=APP_VERSION)
START_TIME = time.time()

# ---------- Prometheus metrics ----------
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5),
)
TODOS_GAUGE = Gauge("todos_current", "Number of to-dos currently stored")


# ---------- in-memory storage ----------
class TodoIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    done: bool = False


class Todo(TodoIn):
    id: int


_todos: dict[int, Todo] = {}
_next_id = 1
_lock = threading.Lock()


def reset_store() -> None:
    """Used by the tests to start from an empty list."""
    global _next_id
    with _lock:
        _todos.clear()
        _next_id = 1
        TODOS_GAUGE.set(0)


# ---------- middleware: metrics + access log for every request ----------
@app.middleware("http")
async def observe_requests(request: Request, call_next):
    start = time.perf_counter()
    try:
        response = await call_next(request)
        status = response.status_code
    except Exception as exc:
        status = 500
        log(logger, logging.ERROR, "unhandled exception", method=request.method,
            path=request.url.path, error=f"{type(exc).__name__}: {exc}")
        response = JSONResponse({"detail": "internal server error"}, status_code=500)
    duration = time.perf_counter() - start

    # use the route template (/todos/{todo_id}) so every id does not become its own series
    route = request.scope.get("route")
    path = route.path if route is not None else "unmatched"
    if path != "/metrics":
        REQUEST_COUNT.labels(request.method, path, str(status)).inc()
        REQUEST_LATENCY.labels(request.method, path).observe(duration)
        level = logging.ERROR if status >= 500 else logging.WARNING if status >= 400 else logging.INFO
        log(logger, level, "request handled", method=request.method, path=request.url.path,
            status=status, duration_ms=round(duration * 1000, 2))
    return response


# ---------- endpoints ----------
@app.get("/health")
def health():
    return {
        "status": "ok",
        "version": APP_VERSION,
        "uptime_seconds": round(time.time() - START_TIME, 1),
        "todos": len(_todos),
        "student_id": STUDENT_ID,
    }


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/todos", response_model=list[Todo])
def list_todos():
    return list(_todos.values())


@app.post("/todos", response_model=Todo, status_code=201)
def create_todo(item: TodoIn):
    global _next_id
    with _lock:
        todo = Todo(id=_next_id, **item.model_dump())
        _todos[todo.id] = todo
        _next_id += 1
        TODOS_GAUGE.set(len(_todos))
    log(logger, logging.INFO, "todo created", todo_id=todo.id, title=todo.title)
    return todo


@app.get("/todos/{todo_id}", response_model=Todo)
def get_todo(todo_id: int):
    todo = _todos.get(todo_id)
    if todo is None:
        log(logger, logging.WARNING, "todo not found", todo_id=todo_id)
        raise HTTPException(status_code=404, detail="todo not found")
    return todo


@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(todo_id: int):
    with _lock:
        if _todos.pop(todo_id, None) is None:
            log(logger, logging.WARNING, "delete failed, todo not found", todo_id=todo_id)
            raise HTTPException(status_code=404, detail="todo not found")
        TODOS_GAUGE.set(len(_todos))
    log(logger, logging.INFO, "todo deleted", todo_id=todo_id)
    return Response(status_code=204)


@app.get("/simulate-error")
def simulate_error():
    raise RuntimeError("simulated failure for the observability demo")


log(logger, logging.INFO, "application started", version=APP_VERSION, student=STUDENT_NAME)
