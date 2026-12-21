# To-do API: Deploy and Observe (ESOF401 Final Assignment)

**Student:** Daoud Izzeldeen Daoud Jab · **Student ID:** 20232022205

A small to-do list API written in Python (FastAPI). It is packaged with Docker, built and tested by a GitHub Actions pipeline, monitored with Prometheus and Grafana, and its logs go to Grafana Loki.

| Phase | Tool | Config file |
|---|---|---|
| Packaging | Docker + Docker Compose | `Dockerfile`, `docker-compose.yml` |
| Deployment (CI/CD) | GitHub Actions | `.github/workflows/ci-cd.yml` |
| Monitoring | Prometheus + Grafana | `monitoring/prometheus/*.yml`, `monitoring/grafana/**` |
| Logging (bonus) | Grafana Loki + Grafana Alloy | `logging/loki/loki-config.yml`, `logging/alloy/config.alloy` |

![Architecture](docs/architecture.png)

## API endpoints

| Method | Path | What it does |
|---|---|---|
| GET | `/todos` | List all to-dos |
| POST | `/todos` | Create a to-do, body: `{"title": "buy milk"}` |
| GET | `/todos/{id}` | Get one to-do (404 if missing) |
| DELETE | `/todos/{id}` | Delete a to-do |
| GET | `/health` | Health check: status, version, uptime |
| GET | `/metrics` | Prometheus metrics |
| GET | `/simulate-error` | Always returns 500. Only used to create error traffic for the demo |

Interactive API docs: http://localhost:8000/docs

## Requirements

- Docker Desktop (or Docker Engine + Compose v2), at least 8 GB RAM
- Python 3.10+ (only to run the tests or the traffic script outside Docker)

## Run everything

```bash
git clone https://github.com/<your-username>/<repo-name>.git
cd <repo-name>
cp .env.example .env        # optional: change the Grafana password here
docker compose up -d --build
docker compose ps           # all 5 containers should be "running"
```

| Service | URL | Login |
|---|---|---|
| To-do API | http://localhost:8000 | - |
| Prometheus | http://localhost:9090 | - |
| Grafana | http://localhost:3000 | admin / admin (or the value in `.env`) |
| Loki API | http://localhost:3100/ready | - |
| Alloy UI | http://localhost:12345 | - |

## Generate traffic

```bash
python scripts/generate_traffic.py 300
```

This sends about 300 requests: normal creates, reads and deletes, plus some 404s, 422s (empty title) and 500s (`/simulate-error`).

## See the results

1. **Dashboard:** Grafana → Dashboards → ESOF401 → *To-do API - Daoud Izzeldeen Daoud Jab (20232022205)*. It has request rate, p95 response time, error rate, stored to-dos, logs per level and a live log panel.
2. **Filter logs by level:** use the *Level* dropdown at the top of the dashboard, or go to Grafana → Explore → Loki and run:
   - `{job="todo-api", level="error"}`: only errors
   - `{job="todo-api"} |= "not found"`: text search
   - `{job="todo-api"} | json | status >= 400`: parse the JSON and filter on a field
3. **Alerts:** Prometheus → Alerts. `HighErrorRate` fires when more than 10% of requests fail. Calling `/simulate-error` many times in a row triggers it:
   ```bash
   for i in $(seq 1 50); do curl -s localhost:8000/simulate-error > /dev/null; done
   ```
4. **Pipeline:** GitHub → Actions tab → *CI/CD*. Every push to `main` runs build → test → package and pushes the image to `ghcr.io/<owner>/<repo>`.

## Run the tests locally

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -v
```

## Stop

```bash
docker compose down        # stop
docker compose down -v     # stop and delete stored metrics, logs and Grafana data
```

## Troubleshooting

- **No logs in Grafana:** check http://localhost:12345 (Alloy UI). All components should be green. On Windows, Docker Desktop must expose `/var/run/docker.sock` (this is the default with the WSL2 backend).
- **Prometheus target is DOWN:** open http://localhost:9090/targets. The API container must be called `todo-api` and be running.
- **Port already in use:** change the left side of the port mapping in `docker-compose.yml`, e.g. `"8080:8000"`.

## Secrets

No passwords or tokens are committed. The Grafana password comes from `.env` (ignored by git), and the pipeline uses the built-in `GITHUB_TOKEN` secret to push to GHCR.
