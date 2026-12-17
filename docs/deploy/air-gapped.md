# Air-gapped and offline deployment

Snare can run with no outbound internet access. The default configuration makes
no LLM calls, and the code I checked has no telemetry or phone-home path. Verify
that with your own egress controls, not only by reading the code.

## What needs the network

| Component | Outbound calls | Air-gapped setting |
| --- | --- | --- |
| Control plane (API, worker, MCP) | None by default. LLM narrative calls the Anthropic API only when enabled. | `SNARE__LLM_ENABLED=false` (default) and leave `ANTHROPIC_API_KEY` empty |
| UI | None at runtime. `NEXT_TELEMETRY_DISABLED=1` is set in the image. | None needed |
| Sensors | Only `SNARE_API_URL` | Point it at the control plane on the internal network |
| Compose | Image pulls at build time, and Caddy/Postgres/Redis images | Mirror the images first (below) |

## LLM

- Off by default. The narrative and enrichment features are fully deterministic
  without it.
- The only provider wired in today is the Anthropic SDK. There is no
  OpenAI-compatible or local-model endpoint setting. A local OpenAI-compatible
  endpoint is therefore not supported yet, and that is not a configuration option.
  Keep the LLM off in an air-gapped install.

## Mirror images

Build on a connected machine, then move the images:

```bash
docker compose build
# Image names come from the Compose project (check with `docker images`).
docker save -o snare-images.tar \
  snare-api snare-ui snare-trap snare-ssh postgres:16 redis:7 caddy:2
# copy snare-images.tar to the air-gapped host
docker load -i snare-images.tar
```

The Compose build also pulls base images (`python:3.12-slim`, `node:24-slim`,
`golang:1.26-bookworm`, `gcr.io/distroless/static-debian12`, `ghcr.io/astral-sh/uv`).
Mirror those into your registry first when the build machine cannot reach the
internet, or build the images on a connected host and load them as above.

For Helm, push the images to an internal registry and set `image.registry` and
`image.owner` to point at it.

## Python and Node dependencies

`just init`, `uv sync` and `pnpm install` need package indexes. Run them on the
connected machine, or use a local PyPI and npm mirror, before going offline.
Container builds with `uv sync --locked` read `uv.lock` and need the mirror too.

## Checklist

- [ ] `SNARE__LLM_ENABLED=false`, `ANTHROPIC_API_KEY` empty
- [ ] `SNARE__APP_URL` and `SNARE__API_URL` use internal hostnames
- [ ] Sensors can reach only `SNARE_API_URL`
- [ ] Images loaded from the internal registry
- [ ] Egress from the control plane blocked at the firewall except for internal services
- [ ] `SNARE_SEED_PASSWORD` set (or `just seed` not run)
- [ ] `SNARE_DECOY_DOMAIN` and `SNARE_DECOY_INTERNAL_DOMAIN` set to your own placeholder domains
