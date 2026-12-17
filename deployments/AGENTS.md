# Deployment notes

MVP target is Docker Compose only. Kubernetes, Terraform, and managed cloud
come after the MVP (log ideas under "Later" in `docs/TODO-HARDENING.md`).

## Services (`docker-compose.yml`, edited by the orchestrator)

| Service | Image/build | Notes |
| --- | --- | --- |
| `postgres` | postgres:16 | volume `snare-pg` |
| `redis` | redis:7 | streams + locks |
| `migrate` | Dockerfile (target `api`) | one-shot `alembic upgrade head`; api, worker and mcp wait for it |
| `api` | Dockerfile (target `api`) | uvicorn (no migrations at start) |
| `worker` | Dockerfile (target `api`) | `python -m snare.engine.worker` |
| `mcp` | Dockerfile (target `api`) | Snare MCP server |
| `trap` | sensors/Dockerfile (target `trap`) | ports 8081 (http), 5433 (db) |
| `ssh` | sensors/Dockerfile (target `ssh`) | port 2222 |
| `ui` | frontend/Dockerfile | Next.js standalone |
| `caddy` | caddy:2 | `/` → ui, `/api` → api, trap hostnames → trap |

- Sensor containers get their token from `SNARE_SENSOR_TOKEN_*` in `.env`,
  created by `just seed` (which prints them) or by the enroll dialog.
- Honeypot containers run as non-root, read-only filesystem, no extra
  capabilities, and on a network separate from postgres/redis except the
  path to the API through Caddy.
- Booleans in Compose use `${VAR:-default}`.
- Health checks on api, worker (redis ping), ui, trap.
