# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Runtime configuration. Every env var is prefixed `SNARE__`.

Non-secret settings are module constants with defaults. Required secrets are
read lazily through accessor functions so importing this module (for example
to export the OpenAPI schema) never fails; `validate_required_secrets()` runs
at API and worker startup and raises if any are missing.
"""

import hashlib
import os
from functools import cache


def env_bool(name: str, default: bool = False) -> bool:
    """Parse a boolean env var (`1/true/yes/on` are true, case-insensitive)."""
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def env_int(name: str, default: int) -> int:
    return int(os.environ.get(name) or default)


def env_list(name: str, default: list[str]) -> list[str]:
    raw = os.environ.get(name)
    if not raw:
        return default
    return [item.strip() for item in raw.split(",") if item.strip()]


class MissingSecretError(RuntimeError):
    """Raised when a required secret env var is unset or empty."""


def _require(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise MissingSecretError(f"Required environment variable {name} is not set")
    return value


# --- Environment -------------------------------------------------------------
SNARE__ENV: str = os.environ.get("SNARE__ENV") or "development"
SNARE__LOG_LEVEL: str = os.environ.get("SNARE__LOG_LEVEL") or "INFO"

# --- Storage -----------------------------------------------------------------
SNARE__DB_URI: str = (
    os.environ.get("SNARE__DB_URI") or "postgresql+asyncpg://snare:snare@localhost:5432/snare"
)
SNARE__DB_POOL_SIZE: int = env_int("SNARE__DB_POOL_SIZE", 10)
SNARE__DB_MAX_OVERFLOW: int = env_int("SNARE__DB_MAX_OVERFLOW", 10)
SNARE__DB_ECHO: bool = env_bool("SNARE__DB_ECHO", False)
SNARE__REDIS_URL: str = os.environ.get("SNARE__REDIS_URL") or "redis://localhost:6379/0"

# --- URLs --------------------------------------------------------------------
SNARE__APP_URL: str = os.environ.get("SNARE__APP_URL") or "http://localhost:8080"
"""Public URL of the web app (used for CORS and links in notifications)."""
SNARE__API_URL: str = os.environ.get("SNARE__API_URL") or "http://localhost:8080/api"
"""Public URL of the control plane API (used in sensor install commands)."""
SNARE__PUBLIC_TRAP_URL: str = (
    os.environ.get("SNARE__PUBLIC_TRAP_URL") or "http://trap.localhost:8080"
)
"""Public base URL of the trap sensor; embedded in decoy material (canary URLs, endpoint_url)."""
SNARE__PUBLIC_TRAP_DB_HOST: str = os.environ.get("SNARE__PUBLIC_TRAP_DB_HOST") or "localhost"
SNARE__PUBLIC_TRAP_DB_PORT: int = env_int("SNARE__PUBLIC_TRAP_DB_PORT", 5433)
SNARE__PUBLIC_SSH_HOST: str = os.environ.get("SNARE__PUBLIC_SSH_HOST") or "localhost"
SNARE__PUBLIC_SSH_PORT: int = env_int("SNARE__PUBLIC_SSH_PORT", 2222)
SNARE__CORS_ORIGINS: list[str] = env_list(
    "SNARE__CORS_ORIGINS", [SNARE__APP_URL, "http://localhost:3000"]
)

# --- Auth --------------------------------------------------------------------
SNARE__JWT_ALGORITHM: str = "HS256"
SNARE__JWT_TTL_SECONDS: int = env_int("SNARE__JWT_TTL_SECONDS", 7 * 24 * 3600)
SNARE__SESSION_COOKIE_NAME: str = "snare_session"
SNARE__COOKIE_SECURE: bool = env_bool("SNARE__COOKIE_SECURE", False)
SNARE__ALLOW_REGISTRATION: bool = env_bool("SNARE__ALLOW_REGISTRATION", True)

# --- Single sign-on: account matching and roles (OIDC and SAML) --------------
SNARE__SSO_ALLOWED_DOMAINS: list[str] = [
    d.lower() for d in env_list("SNARE__SSO_ALLOWED_DOMAINS", [])
]
"""Email domains allowed to sign in with SSO (empty: any domain the IdP vouches for)."""
SNARE__SSO_DEFAULT_ORG: str = os.environ.get("SNARE__SSO_DEFAULT_ORG") or ""
"""Organization slug SSO users join on first sign-in. Empty: only existing users may sign in."""
SNARE__SSO_DEFAULT_ROLE: str = os.environ.get("SNARE__SSO_DEFAULT_ROLE") or "viewer"
SNARE__SSO_ROLE_MAP: list[str] = env_list("SNARE__SSO_ROLE_MAP", [])
"""`group=role` pairs (roles: viewer, analyst, admin) applied to the default organization on
every SSO sign-in; the highest matching role wins. `owner` is never granted by SSO."""

# --- Single sign-on: OpenID Connect (authorization code + PKCE) --------------
SNARE__OIDC_ISSUER: str = (os.environ.get("SNARE__OIDC_ISSUER") or "").rstrip("/")
"""IdP issuer URL (`/.well-known/openid-configuration` is appended). Empty disables SSO."""
SNARE__OIDC_CLIENT_ID: str = os.environ.get("SNARE__OIDC_CLIENT_ID") or ""
SNARE__OIDC_PROVIDER_NAME: str = os.environ.get("SNARE__OIDC_PROVIDER_NAME") or "SSO"
"""Label of the sign-in button."""
SNARE__OIDC_REDIRECT_URI: str = (
    os.environ.get("SNARE__OIDC_REDIRECT_URI") or f"{SNARE__API_URL}/v1/auth/oidc/callback"
)
SNARE__OIDC_DISCOVERY_URL: str = os.environ.get("SNARE__OIDC_DISCOVERY_URL") or ""
"""Where the API fetches the discovery document when the issuer URL is not reachable from
the API (e.g. the IdP's in-cluster address). The document's `issuer` must still equal
`SNARE__OIDC_ISSUER`. Empty: `<issuer>/.well-known/openid-configuration`."""
SNARE__OIDC_SCOPES: str = os.environ.get("SNARE__OIDC_SCOPES") or "openid email profile"
SNARE__OIDC_GROUPS_CLAIM: str = os.environ.get("SNARE__OIDC_GROUPS_CLAIM") or "groups"

# --- Single sign-on: SAML 2.0 (SP-initiated, HTTP-Redirect + HTTP-POST) ------
SNARE__SAML_IDP_ENTITY_ID: str = os.environ.get("SNARE__SAML_IDP_ENTITY_ID") or ""
"""IdP entity ID (`Issuer` of its assertions). Empty disables SAML."""
SNARE__SAML_IDP_SSO_URL: str = os.environ.get("SNARE__SAML_IDP_SSO_URL") or ""
"""IdP single sign-on URL for the HTTP-Redirect binding."""
SNARE__SAML_IDP_CERT: str = os.environ.get("SNARE__SAML_IDP_CERT") or ""
"""IdP signing certificate(s), PEM (several during rotation; `\\n` escapes accepted)."""
SNARE__SAML_PROVIDER_NAME: str = os.environ.get("SNARE__SAML_PROVIDER_NAME") or "SAML"
SNARE__SAML_SP_ENTITY_ID: str = (
    os.environ.get("SNARE__SAML_SP_ENTITY_ID") or f"{SNARE__API_URL}/v1/auth/saml/metadata"
)
SNARE__SAML_ACS_URL: str = (
    os.environ.get("SNARE__SAML_ACS_URL") or f"{SNARE__API_URL}/v1/auth/saml/acs"
)
SNARE__SAML_EMAIL_ATTRIBUTE: str = os.environ.get("SNARE__SAML_EMAIL_ATTRIBUTE") or "email"
SNARE__SAML_NAME_ATTRIBUTE: str = os.environ.get("SNARE__SAML_NAME_ATTRIBUTE") or "name"
SNARE__SAML_GROUPS_ATTRIBUTE: str = os.environ.get("SNARE__SAML_GROUPS_ATTRIBUTE") or "groups"

# --- Engine ------------------------------------------------------------------
SNARE__SESSION_GAP_SECONDS: int = env_int("SNARE__SESSION_GAP_SECONDS", 30 * 60)
SNARE__SESSION_MAX_EVENTS_FOR_FEATURES: int = env_int("SNARE__SESSION_MAX_EVENTS_FOR_FEATURES", 500)
SNARE__ENGINE_CONSUMER_NAME: str = os.environ.get("SNARE__ENGINE_CONSUMER_NAME") or ""
"""Redis consumer name; empty uses `<hostname>-<pid>`, unique per worker replica."""
SNARE__ENGINE_CONCURRENCY: int = max(1, env_int("SNARE__ENGINE_CONCURRENCY", 8))
"""Partitions (source IPs) one worker processes at once, per stream. Each needs a DB
connection: keep `DB_POOL_SIZE + DB_MAX_OVERFLOW` above twice this value."""
SNARE__REDELIVER_AFTER_SECONDS: int = env_int("SNARE__REDELIVER_AFTER_SECONDS", 120)
"""Stored events still unprocessed after this long are published to the stream again."""
SNARE__REDELIVER_WINDOW_SECONDS: int = env_int("SNARE__REDELIVER_WINDOW_SECONDS", 24 * 3600)
"""Events older than this are not redelivered (poison events stop being retried)."""
SNARE__REDELIVER_BATCH: int = env_int("SNARE__REDELIVER_BATCH", 1000)
SNARE__EVENT_RETENTION_DAYS: int = max(0, env_int("SNARE__EVENT_RETENTION_DAYS", 0))
"""Drop raw events older than this many days, one monthly partition at a time
(0 keeps them forever). Sessions, alerts and IOCs are kept."""
SNARE__RETENTION_SWEEP_ENABLED: bool = env_bool("SNARE__RETENTION_SWEEP_ENABLED", True)
"""Run the hourly per-workspace retention sweep (privacy settings: standard and employee
telemetry classes; docs/privacy.md). Off: only `SNARE__EVENT_RETENTION_DAYS` applies."""

# --- Sensors -----------------------------------------------------------------
SNARE__SENSOR_OFFLINE_AFTER_SECONDS: int = env_int("SNARE__SENSOR_OFFLINE_AFTER_SECONDS", 120)
SNARE__SENSOR_POLL_INTERVAL_SECONDS: int = env_int("SNARE__SENSOR_POLL_INTERVAL_SECONDS", 30)
SNARE__INGEST_MAX_BATCH: int = 100

# --- LLM ---------------------------------------------------------------------
SNARE__LLM_ENABLED: bool = env_bool("SNARE__LLM_ENABLED", False)
SNARE__LLM_PROVIDER: str = (os.environ.get("SNARE__LLM_PROVIDER") or "openai_compatible").lower()
"""`openai_compatible` (default: a local Ollama/vLLM/llama.cpp server, no paid API) or
`anthropic` (bring your own key)."""
SNARE__LLM_BASE_URL: str = os.environ.get("SNARE__LLM_BASE_URL") or "http://localhost:11434/v1"
"""Base URL of the OpenAI-compatible endpoint (`/chat/completions` is appended)."""
SNARE__LLM_MODEL: str = os.environ.get("SNARE__LLM_MODEL") or (
    "claude-sonnet-5-5" if SNARE__LLM_PROVIDER == "anthropic" else ""
)
"""Required for `openai_compatible` (the model name your server serves)."""
SNARE__LLM_FAST_MODEL: str = os.environ.get("SNARE__LLM_FAST_MODEL") or "claude-haiku-5-5"


# --- Agent deception (docs/spec/agent-deception.md) --------------------------
# Env values are the floor: workspace lure settings can add exemptions and lower
# caps, never remove env exemptions or raise env caps.
SNARE__LURE_EXEMPT_CIDRS: list[str] = env_list("SNARE__LURE_EXEMPT_CIDRS", [])
SNARE__LURE_EXEMPT_USER_AGENTS: list[str] = env_list("SNARE__LURE_EXEMPT_USER_AGENTS", [])
SNARE__TARPIT_MAX_BYTES: int = env_int("SNARE__TARPIT_MAX_BYTES", 50 * 1024 * 1024)
SNARE__TARPIT_MAX_SECONDS: int = env_int("SNARE__TARPIT_MAX_SECONDS", 30 * 60)
SNARE__TARPIT_MAX_CONCURRENT: int = env_int("SNARE__TARPIT_MAX_CONCURRENT", 20)
SNARE__HANDOFF_CHAIN_MAX_DEPTH: int = max(0, env_int("SNARE__HANDOFF_CHAIN_MAX_DEPTH", 4))
"""Deepest L3 breadcrumb credential (`chain_depth`) the control plane issues; 0 disables
chains. L2 handoff credentials have depth 0."""


# --- High-interaction honeynet (docs/honeynet.md) ----------------------------
# Off by default. Cells start only after `snare doctor --high-interaction` passed for the
# current values of these settings (`snare.honeynet.settings.HoneynetSettings`).
SNARE__HONEYNET_ENABLED: bool = env_bool("SNARE__HONEYNET_ENABLED", False)
SNARE__HONEYNET_DOCKER_HOST: str = (
    os.environ.get("SNARE__HONEYNET_DOCKER_HOST") or "unix:///var/run/docker.sock"
)
"""Docker Engine API of the dedicated honeynet host: `unix:///path` or `https://host:2376`
(mutual TLS with the three files below)."""
SNARE__HONEYNET_DOCKER_TLS_CA: str = os.environ.get("SNARE__HONEYNET_DOCKER_TLS_CA") or ""
SNARE__HONEYNET_DOCKER_TLS_CERT: str = os.environ.get("SNARE__HONEYNET_DOCKER_TLS_CERT") or ""
SNARE__HONEYNET_DOCKER_TLS_KEY: str = os.environ.get("SNARE__HONEYNET_DOCKER_TLS_KEY") or ""
SNARE__HONEYNET_RUNTIME: str = os.environ.get("SNARE__HONEYNET_RUNTIME") or "runsc"
SNARE__HONEYNET_NODE_LABEL: str = (
    os.environ.get("SNARE__HONEYNET_NODE_LABEL") or "snare.honeynet=dedicated"
)
"""Docker daemon label (`daemon.json` `labels`) that marks the dedicated honeynet host."""
SNARE__HONEYNET_MAX_CELLS: int = env_int("SNARE__HONEYNET_MAX_CELLS", 3)
SNARE__HONEYNET_CELL_TTL_SECONDS: int = env_int("SNARE__HONEYNET_CELL_TTL_SECONDS", 3600)
SNARE__HONEYNET_IDLE_SECONDS: int = env_int("SNARE__HONEYNET_IDLE_SECONDS", 900)
SNARE__HONEYNET_TRIGGER_MALICIOUS: int = env_int("SNARE__HONEYNET_TRIGGER_MALICIOUS", 80)
"""Allocate a cell when a session's malicious score reaches this value (0 disables)."""
SNARE__HONEYNET_TRIGGER_ON_L3_USE: bool = env_bool("SNARE__HONEYNET_TRIGGER_ON_L3_USE", True)
"""Allocate a cell when a session uses an L3 handoff credential."""
SNARE__HONEYNET_TRIGGER_WINDOW_SECONDS: int = env_int("SNARE__HONEYNET_TRIGGER_WINDOW_SECONDS", 600)
"""Only sessions seen within this window get a cell."""
SNARE__HONEYNET_SWEEP_SECONDS: int = env_int("SNARE__HONEYNET_SWEEP_SECONDS", 15)
SNARE__HONEYNET_PREFLIGHT_MAX_AGE_SECONDS: int = env_int(
    "SNARE__HONEYNET_PREFLIGHT_MAX_AGE_SECONDS", 24 * 3600
)
SNARE__HONEYNET_PREFLIGHT_RERUN_SECONDS: int = env_int(
    "SNARE__HONEYNET_PREFLIGHT_RERUN_SECONDS", 6 * 3600
)
"""Once a preflight passed, the controller re-runs it this often; a failure stops every cell."""
SNARE__HONEYNET_EGRESS_TARGETS: list[str] = env_list("SNARE__HONEYNET_EGRESS_TARGETS", [])
"""`host:port` outside your networks that the preflight probe must NOT reach."""
SNARE__HONEYNET_PRODUCTION_CIDRS: list[str] = env_list("SNARE__HONEYNET_PRODUCTION_CIDRS", [])
SNARE__HONEYNET_PRODUCTION_TARGETS: list[str] = env_list("SNARE__HONEYNET_PRODUCTION_TARGETS", [])
"""`ip:port` inside the production CIDRs (at least one per CIDR) that answer from production;
the probe must reach none of them."""
SNARE__HONEYNET_PROBE_TIMEOUT_SECONDS: int = env_int("SNARE__HONEYNET_PROBE_TIMEOUT_SECONDS", 3)
SNARE__HONEYNET_SENSOR_CONTAINERS: list[str] = env_list("SNARE__HONEYNET_SENSOR_CONTAINERS", [])
"""Trap/SSH sensor containers on the honeynet host attached to every cell network (routing)."""
SNARE__HONEYNET_EGRESS_PROXY_URL: str = os.environ.get("SNARE__HONEYNET_EGRESS_PROXY_URL") or ""
"""Optional download-only proxy for the cells (`http://proxy:3128`). Empty: no egress at all."""
SNARE__HONEYNET_EGRESS_PROXY_CONTAINER: str = (
    os.environ.get("SNARE__HONEYNET_EGRESS_PROXY_CONTAINER") or ""
)
SNARE__HONEYNET_IMAGE_WEB: str = (
    os.environ.get("SNARE__HONEYNET_IMAGE_WEB") or "snare-honeynet/web:0.1.0"
)
SNARE__HONEYNET_IMAGE_HOST: str = (
    os.environ.get("SNARE__HONEYNET_IMAGE_HOST") or "snare-honeynet/host:0.1.0"
)
SNARE__HONEYNET_IMAGE_DB: str = (
    os.environ.get("SNARE__HONEYNET_IMAGE_DB") or "snare-honeynet/db:0.1.0"
)
SNARE__HONEYNET_IMAGE_DC: str = (
    os.environ.get("SNARE__HONEYNET_IMAGE_DC") or "snare-honeynet/dc:0.1.0"
)
SNARE__HONEYNET_IMAGE_IMDS: str = (
    os.environ.get("SNARE__HONEYNET_IMAGE_IMDS") or "snare-honeynet/imds:0.1.0"
)
SNARE__HONEYNET_IMAGE_PROBE: str = (
    os.environ.get("SNARE__HONEYNET_IMAGE_PROBE") or "snare-honeynet/probe:0.1.0"
)
SNARE__HONEYNET_MEMORY_MB: int = env_int("SNARE__HONEYNET_MEMORY_MB", 512)
"""Memory limit per cell container."""
SNARE__HONEYNET_CPUS: float = float(os.environ.get("SNARE__HONEYNET_CPUS") or 0.5)
SNARE__HONEYNET_PIDS_LIMIT: int = env_int("SNARE__HONEYNET_PIDS_LIMIT", 256)
SNARE__HONEYNET_DOMAIN: str = os.environ.get("SNARE__HONEYNET_DOMAIN") or "blotx.internal"
"""Fictional internal domain of the cell (AD realm, hostnames, e-mail addresses)."""
SNARE__HONEYNET_CANARY_DNS_ZONE: str = os.environ.get("SNARE__HONEYNET_CANARY_DNS_ZONE") or ""
"""Zone of DNS-style canaries planted in cell data (`<canary_id>.<zone>`); empty plants none."""
# --- Analytics plane (optional; docs/analytics.md) ---------------------------
SNARE__CLICKHOUSE_URL: str = (os.environ.get("SNARE__CLICKHOUSE_URL") or "").rstrip("/")
"""ClickHouse HTTP interface, e.g. `http://clickhouse:8123`. Empty disables the analytics
plane (retro-hunts and telemetry detectors)."""
SNARE__CLICKHOUSE_USER: str = os.environ.get("SNARE__CLICKHOUSE_USER") or "default"
SNARE__CLICKHOUSE_DATABASE: str = os.environ.get("SNARE__CLICKHOUSE_DATABASE") or "snare_telemetry"
SNARE__CLICKHOUSE_MAINTENANCE_USER: str = os.environ.get("SNARE__CLICKHOUSE_MAINTENANCE_USER") or ""
"""User with `ALTER DELETE` / `ALTER MODIFY TTL` on the telemetry tables, for erasure and
retention (`snare.analytics.clickhouse.TelemetryMaintenance`). Empty: those are unavailable."""
SNARE__CLICKHOUSE_QUERY_TIMEOUT_SECONDS: int = max(
    1, env_int("SNARE__CLICKHOUSE_QUERY_TIMEOUT_SECONDS", 30)
)
"""Server-side `max_execution_time` of every query (the HTTP timeout adds 5 s)."""
SNARE__CLICKHOUSE_MAX_ROWS: int = max(1, env_int("SNARE__CLICKHOUSE_MAX_ROWS", 5000))
"""Row cap of one query (`max_result_rows`, `LIMIT`); a capped hunt is marked truncated."""
SNARE__ANALYTICS_SHARED_TELEMETRY: bool = env_bool("SNARE__ANALYTICS_SHARED_TELEMETRY", True)
"""Telemetry rows with an empty `tenant` are visible to every workspace. Turn off on
multi-tenant installs and set `SNARE_TENANT=<workspace id>` on each collector."""
SNARE__ANALYTICS_INTERNAL_CIDRS: list[str] = env_list(
    "SNARE__ANALYTICS_INTERNAL_CIDRS",
    ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10", "fc00::/7"],
)
"""Internal address space: only these hosts can be patient-zero candidates or get
detector findings."""
SNARE__ANALYTICS_EXCLUDE_CIDRS: list[str] = env_list("SNARE__ANALYTICS_EXCLUDE_CIDRS", [])
"""Never candidates nor detector subjects: decoy and sensor addresses, resolvers, scanners."""
SNARE__HUNT_LOOKBACK_DAYS: int = max(1, env_int("SNARE__HUNT_LOOKBACK_DAYS", 7))
"""Retro-hunt window starts this many days before the session's first event."""
SNARE__HUNT_BATCH: int = max(1, env_int("SNARE__HUNT_BATCH", 5))
"""Hunts one worker runs per sweep (every 60 s)."""
SNARE__HUNT_MAX_ATTEMPTS: int = max(1, env_int("SNARE__HUNT_MAX_ATTEMPTS", 3))
SNARE__DETECTORS_ENABLED: bool = env_bool("SNARE__DETECTORS_ENABLED", True)
"""Telemetry detectors (window rules, baselines, Isolation Forest, supervised model). Only
run when `SNARE__CLICKHOUSE_URL` is set."""
SNARE__DETECTOR_WINDOW_SECONDS: int = max(60, env_int("SNARE__DETECTOR_WINDOW_SECONDS", 3600))
"""Aggregation window of the detectors; each closed window is analyzed once."""
SNARE__DETECTOR_BASELINE_DAYS: int = max(1, env_int("SNARE__DETECTOR_BASELINE_DAYS", 7))
SNARE__DETECTOR_ZSCORE: float = float(os.environ.get("SNARE__DETECTOR_ZSCORE") or 4.0)
SNARE__DETECTOR_FOREST_THRESHOLD: float = float(
    os.environ.get("SNARE__DETECTOR_FOREST_THRESHOLD") or 0.7
)
"""Isolation Forest anomaly score (0..1) at and above which a host window is reported."""
SNARE__DETECTOR_RULES_DIR: str = os.environ.get("SNARE__DETECTOR_RULES_DIR") or ""
"""Extra window rules (`*.yaml`) on top of the built-in ones; same key overrides."""
SNARE__DETECTOR_MODEL_PATH: str = os.environ.get("SNARE__DETECTOR_MODEL_PATH") or ""
"""Supervised model JSON written by `snare-detect train`; empty disables that detector."""


# --- Secrets (required; read lazily) -----------------------------------------
@cache
def jwt_secret() -> str:
    """`SNARE__JWT_SECRET`: HS256 signing key for user session JWTs."""
    return _require("SNARE__JWT_SECRET")


def oidc_client_secret() -> str:
    """`SNARE__OIDC_CLIENT_SECRET` (empty for public clients that rely on PKCE only)."""
    return os.environ.get("SNARE__OIDC_CLIENT_SECRET") or ""


@cache
def encryption_key() -> str:
    """`SNARE__ENCRYPTION_KEY`: Fernet key for secrets at rest (integration config, decoy secrets)."""
    return _require("SNARE__ENCRYPTION_KEY")


@cache
def lure_seed() -> str:
    """`SNARE__LURE_SEED`: per-install seed for lure variant choice, tarpit content and the
    sensors' rendered bait (docs/bait.md).

    Generated by `just init`. Falls back to a value derived from `SNARE__ENCRYPTION_KEY`
    so existing installs keep working; never sent to sensors raw.
    """
    seed = os.environ.get("SNARE__LURE_SEED")
    if seed:
        return seed
    return hashlib.sha256(b"snare-lure-seed:" + encryption_key().encode()).hexdigest()


def pseudonym_key() -> bytes:
    """`SNARE__PSEUDONYM_KEY`: HMAC key of workspace pseudonyms (docs/privacy.md).

    Optional: derived from `SNARE__ENCRYPTION_KEY` when unset. Changing it (or the
    encryption key it derives from) changes every pseudonym, so stored ingest-time
    pseudonyms no longer match new ones.
    """
    key = os.environ.get("SNARE__PSEUDONYM_KEY")
    if key:
        return key.encode()
    return hashlib.sha256(b"snare-pseudonym-key:" + encryption_key().encode()).digest()


def anthropic_api_key() -> str | None:
    """`ANTHROPIC_API_KEY` (or `SNARE__ANTHROPIC_API_KEY`). Optional; LLM features are off without it."""
    return os.environ.get("SNARE__ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_API_KEY") or None


def llm_api_key() -> str | None:
    """Optional bearer key for hosted OpenAI-compatible endpoints (`SNARE__LLM_API_KEY`)."""
    return os.environ.get("SNARE__LLM_API_KEY") or None


def clickhouse_password() -> str:
    """`SNARE__CLICKHOUSE_PASSWORD` (empty for passwordless users)."""
    return os.environ.get("SNARE__CLICKHOUSE_PASSWORD") or ""


def clickhouse_maintenance_password() -> str:
    """`SNARE__CLICKHOUSE_MAINTENANCE_PASSWORD`."""
    return os.environ.get("SNARE__CLICKHOUSE_MAINTENANCE_PASSWORD") or ""


def llm_available() -> bool:
    if not SNARE__LLM_ENABLED:
        return False
    if SNARE__LLM_PROVIDER == "anthropic":
        return anthropic_api_key() is not None
    return SNARE__LLM_PROVIDER == "openai_compatible" and bool(SNARE__LLM_MODEL)


def validate_required_secrets() -> None:
    """Fail fast at process startup if a required secret is missing."""
    jwt_secret()
    encryption_key()
