# Query Management Backend

A Python backend service for managing projects and the queries ("IFs") that belong to them.
Query creation is handled by an external service, so each query goes through a creation
status (`PENDING` -> `SUCCEEDED` / `FAILED`) that is tracked asynchronously with Celery and Redis.
Once a query has succeeded it can be executed with parameters, and every execution is saved in a history.

Built as a learning project. The external service is simulated locally by `fake_ifaas.py`.

## Tech stack

- Python, Flask (REST API)
- SQLAlchemy 2.0 + SQLite
- marshmallow and pydantic (input validation)
- Celery + Redis (asynchronous status checks with retries)
- requests (client for the external service)
- pytest (unit and integration tests)

## Architecture

The code is split into layers:

| File | Role |
|---|---|
| `app.py` | Flask routes and error handlers |
| `bl.py` | Business logic |
| `dal.py` | Data access (all database queries) |
| `db.py` | SQLAlchemy models: Project, Query, Execution |
| `errors.py` | Custom exception hierarchy mapped to HTTP status codes |
| `ifaas_client.py` | Client for the external service (timeouts, error mapping) |
| `tasks.py` | Celery task that polls the creation status, with retries |
| `refresh_def.py` | Shared client and the status-refresh logic |
| `fake_ifaas.py`, `fake_service.py` | Local simulation of the external service |

### How query creation works

1. `POST /projects/<project>/ifs` sends the query to the external service and saves it with a transaction id.
2. The query is stored as `PENDING` and a Celery task is queued.
3. The task polls the service. It retries until the status is final, and marks the query `FAILED` if all retries are used.
4. If the external service or Redis is unavailable when the query is created, the query is saved as `FAILED` and the API still answers `201`.

## API

| Method | Path | Description |
|---|---|---|
| POST | `/projects` | Create a project |
| GET | `/projects` | List all projects |
| GET | `/projects/<project>` | Get one project |
| PUT | `/projects/<project>` | Edit name and/or description |
| DELETE | `/projects/<project>` | Delete an empty project (`409` if it still has queries) |
| POST | `/projects/<project>/ifs` | Create a query (returns its `creation_status`) |
| DELETE | `/projects/<project>/ifs/<query>` | Delete a query |
| POST | `/projects/<project>/ifs/<query>/refresh` | Refresh the creation status manually |
| POST | `/projects/<project>/ifs/<query>/executions` | Execute a query (body: parameters) |
| GET | `/projects/<project>/ifs/<query>/executions` | Execution history, newest first |

Errors are returned as JSON with a matching status code (`400` invalid input, `404` not found,
`409` conflict, `502` external service failure).

## Running locally

You need Python 3 and Redis.

```
pip install -r requirements.txt
```

Open four terminals in the project folder:

1. **Redis** (on Windows, for example inside WSL): `redis-server`
2. **Fake external service** (port 5001): `python fake_ifaas.py`
3. **Celery worker**: `python -m celery -A tasks worker --loglevel=info --pool=solo`
4. **API** (port 5000): `python app.py`

Quick example:

```
curl -X POST http://localhost:5000/projects -H "Content-Type: application/json" -d "{\"name\": \"america\", \"description\": \"demo\"}"
curl -X POST http://localhost:5000/projects/america/ifs -H "Content-Type: application/json" -d "{\"name\": \"adults\", \"properties\": {\"expression\": \"age >= 18\"}}"
```

`manual_check.py` runs the full flow against the running services.

## Tests

```
python -m pytest tests -v
```

The `tests` folder contains the selected cases from the test plan:

- **Unit (5):** Celery task decisions (no retry on success, retry while pending, retry and warning when the service is down), and whether the task is queued when a query is created.
- **Integration (2):** duplicate project name returns `409`, and exhausted retries mark the query `FAILED` in the database.

The unit tests mock the external service and the Celery calls, so they need neither Redis nor the worker.
Each test starts from a clean database (see `tests/conftest.py`).
