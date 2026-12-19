# Standalone sensor binaries

The `trap` (HTTP, API, AWS-like, MCP and Postgres-wire decoys) and `ssh` sensors
are static Go binaries. Run them on a separate host or network segment and point
them at a control plane you already run, instead of using the Compose or Helm
sensor services.

## Build

```bash
cd sensors
CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /opt/snare/trap ./cmd/trap
CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /opt/snare/ssh  ./cmd/ssh
```

Go 1.26 or newer is required (see `sensors/go.mod`). The Dockerfile builds the
same binaries.

## Enroll the sensor

1. In the UI, open Sensors and use the enroll dialog for the workspace, or run
   `just seed` against a local stack. Copy the `ds_...` token.
2. Keep the token out of shell history and process listings. Use a root-owned
   env file, for example `/etc/snare/trap.env` with mode 600, and load it with
   systemd `EnvironmentFile=`.

## Environment variables

All sensor settings are environment variables (read in
`sensors/cmd/*/main.go` and `sensors/internal/contract/deception.go`):

| Variable | Trap | SSH | Default | Purpose |
| --- | --- | --- | --- | --- |
| `SNARE_API_URL` | yes | yes | `http://api:8000` (trap) / `http://localhost:8000` (ssh) | Control plane base URL. Set it explicitly. |
| `SNARE_SENSOR_TOKEN` | yes | yes | empty | Enrollment token (`ds_...`). Empty logs an error and the process keeps running. |
| `SNARE_LISTEN` | yes | yes | `0.0.0.0:8081` (trap) / `0.0.0.0:2222` (ssh) | HTTP listener (trap) or SSH listener |
| `SNARE_DB_LISTEN` | yes | no | `0.0.0.0:5433` | Postgres-wire decoy listener |
| `SNARE_SSH_HOST_KEY` | no | yes | unset | PEM host key path. Unset means a new key on each start. Set it so the fingerprint stays stable. |
| `SNARE_DECOY_DOMAIN` | yes | yes | a non-example default in code (see TODO) | Public domain used in generated bait. Set it to an `example.com`-style name. |
| `SNARE_DECOY_INTERNAL_DOMAIN` | yes | yes | a non-example default in code (see TODO) | Internal domain used in bait URLs. Set it explicitly. |
| `SNARE_TARPIT_ENABLED` | yes | yes | `true` | Global kill switch for tarpits |
| `SNARE_TARPIT_MAX_BYTES`, `SNARE_TARPIT_MAX_SECONDS`, `SNARE_TARPIT_MAX_CONCURRENT` | yes | yes | see code | Per-session tarpit caps (`deception.go`) |
| `SNARE_TRUSTED_PROXY_CIDRS` | yes | no | empty | Comma-separated CIDRs of reverse proxies whose `X-Forwarded-For` is honored. Empty means the TCP peer is the source and the header is ignored, so clients cannot forge their address |
| `SNARE_EMIT_UNMATCHED` | yes | no | `true` | Record HTTP requests that match no decoy (scanners, recon) as events without a canary id. `false` silences them on very noisy sensors |

The domain defaults in code are placeholders from the original build. Always
set `SNARE_DECOY_DOMAIN` and `SNARE_DECOY_INTERNAL_DOMAIN` yourself. Log entry:
`docs/TODO-HARDENING.md`.

## Run

```bash
/opt/snare/trap  # with SNARE_API_URL, SNARE_SENSOR_TOKEN, SNARE_LISTEN etc. in the environment
/opt/snare/ssh
```

A systemd unit should use `DynamicUser=yes`, `NoNewPrivileges=yes`,
`ProtectSystem=strict`, `CapabilityBoundingSet=` (empty), and
`AmbientCapabilities=` (empty). Ports below 1024 need a separate reverse
proxy or a bind capability; prefer mapping 80 to 8081 with a firewall rule.

Health check (exits 0 when the listener answers on loopback):

```bash
/opt/snare/trap healthcheck
/opt/snare/ssh healthcheck
```

## Connectivity

- The sensor makes outbound calls only to `SNARE_API_URL`. Allow that one
  destination and nothing else.
- Attackers reach the sensor on its listen ports. Put it in a segment with no
  route to internal systems.
- The sensor queues events in memory only. A restart loses unsent events
  (see `docs/TODO-HARDENING.md`).
