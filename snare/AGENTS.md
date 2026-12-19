# Control plane agent notes

Rules for `snare/` (except `snare/engine/`, which has its own file).
Conventions mirror Tracecat's backend, trimmed for MVP speed.

## Python standards

- Python 3.12+, builtin generics, PEP 695 generics for new generic code.
- Imports at module scope. Use `if TYPE_CHECKING:` for cycles.
- `StrEnum` or `Literal` for finite value sets (decoy types, statuses,
  severities, roles).
- No untyped dicts for structured data: Pydantic models or dataclasses;
  `TypedDict` only when dict semantics are needed. `config JSONB` columns are
  validated by a per-type Pydantic model on the way in and out.
- `@dataclass(frozen=True, slots=True)` for value objects.
- `snare.json_codec` for JSON (standard library; no native JSON dependency in the path of attacker data). `loguru` for logging.
- Short docstrings on public functions; no essays.

## Module layout

Each resource package (`decoys/`, `sensors/`, ...) has:

- `router.py`: transport only, uses auth dependency types.
- `service.py`: business logic, inherits `BaseService` from
  `snare/service.py`, gets `session` and `role` (user, workspace, scopes).
- `schemas.py`: request/response models (`XCreate`, `XUpdate`, `XRead`).
- `types.py`: domain types.

Import direction: `db.models` → `types` → `schemas` → `service` → `router`.
`snare/db/models.py` holds SQLAlchemy tables only (frozen contract).

## Auth and tenancy

- Users: JWT (HS256, `SNARE__JWT_SECRET`) in httpOnly cookie
  `snare_session`; also accepted as `Authorization: Bearer`.
- API keys: `dk_<prefix>_<secret>`, stored as SHA-256 hash; scope is one
  workspace.
- Sensors: `ds_<secret>` token, stored hashed; requests also carry
  `X-Snare-Signature` HMAC over the body.
- Dependencies in `snare/auth/dependencies.py`: `CurrentUser`,
  `WorkspaceRole` (member of path workspace), `WorkspaceAdmin`,
  `SensorIdentity`. Routes use these types, never ad hoc checks.
- Every service query filters by `workspace_id` from the role. Never accept
  `workspace_id` from a request body.

## Database

- SQLAlchemy 2 async, `asyncpg`. UUID v7 primary keys (`uuid6` package).
- Push filtering, sorting, and aggregation into SQL. Use `RETURNING` and
  PostgreSQL upserts.
- Cursor pagination on every list endpoint: cursor = base64 of
  `(created_at, id)`; default limit 50, max 200.
- Overview aggregates use `date_trunc` buckets in SQL, not Python loops.

## Decoy generators

`snare/decoys/generators/<type>.py` each expose:

```python
class Generator(Protocol):
    type: DecoyType
    config_model: type[BaseModel]

    def generate(self, decoy: DecoyDraft, ctx: GeneratorContext) -> GeneratedMaterial: ...
    def artifact(self, decoy: Decoy, ctx: GeneratorContext) -> Artifact: ...
```

- `canary_id`: 10-char base32, embedded in every URL, token, key, and doc.
- Fake AWS keys: `AKIA` + 16 uppercase base32 chars, secret 40 chars.
  Artifact is a `credentials` + `config` pair with `endpoint_url` set to the
  trap host.
- Document generator embeds an instruction canary token, recorded in
  `token_public.instruction_canary`.
- Secrets are shown once in the create response and the artifact endpoint;
  only hashes are stored when the trap can validate by hash, otherwise store
  encrypted with `SNARE__ENCRYPTION_KEY` (Fernet).
- Registry: `GENERATORS: dict[DecoyType, Generator]` plus the
  `/decoy-types` catalog with each config model's JSON Schema.

## Ingest

- `POST /ingest/v1/events`: verify sensor token and HMAC, validate against
  `snare/ingest/schemas.py`, resolve `canary_id` → decoy, bulk insert
  events, bump decoy `trigger_count`/`last_triggered_at`, publish each
  event to Redis stream `snare:events`. Return `202`.
- `GET /ingest/v1/config`: active decoys for that sensor with the public
  material the trap needs (paths, hostnames, token hashes, bait tool list).
- Ingest must stay fast: no engine work in the request path.

## Integrations (CRUD side)

Config models per type in `integrations/types.py`. Secrets inside config are
encrypted at rest. The `test` endpoint sends a synthetic alert through the
engine's notifier module (`snare.engine.notify`), which `engine-dev` owns.

## MCP server

`snare/mcp/server.py` with `fastmcp`, authenticated by API key. Tools call
services, never raw SQL: `list_sessions`, `get_session`, `list_alerts`,
`get_alert`, `list_decoys`, `get_decoy`, `get_attack_graph`,
`create_decoy`.

## Config

`snare/config.py`: all env vars prefixed `SNARE__`, numeric via
`int(os.environ.get(...) or default)`, booleans via an `env_bool` helper.
Required secrets raise at startup if missing (no empty-string defaults).

## MVP shortcuts allowed

- No email verification, no password reset, no rate limiting (log them).
- Minimal tests: only what `tests/smoke` needs.
- Audit log written for create/update/delete only.
