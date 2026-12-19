<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.svg">
    <img alt="Snare" src="docs/assets/logo-light.svg" width="420">
  </picture>
</p>

<p align="center">
  <b>Open-source deception platform that catches, fingerprints and wastes the budget of attacking AI agents.</b><br>
  Honeytokens, honeypots and layered prompt-injection lures. Self-hosted. No telemetry.
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-8b5cf6"></a>
  <img alt="Python 3.12" src="https://img.shields.io/badge/python-3.12-3776ab">
  <img alt="Go 1.26" src="https://img.shields.io/badge/go-1.26-00add8">
  <img alt="Next.js" src="https://img.shields.io/badge/next.js-15-000000">
  <img alt="STIX 2.1 / TAXII 2.1" src="https://img.shields.io/badge/IOCs-STIX%202.1%20%7C%20MISP%20%7C%20TAXII-f472b6">
</p>

<p align="center">
  <a href="#quickstart">Quickstart</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#screenshots">Screenshots</a> ·
  <a href="#self-hosting">Self-hosting</a> ·
  <a href="docs/spec/agent-deception.md">Spec</a>
</p>

<p align="center">
  <img alt="Snare UI tour: threat map, overview, agents, IOCs, investigation, alerts" src="docs/assets/ui-tour.gif" width="100%">
</p>

## Why

Attackers now hand a model a set of tools (HTTP, shell, MCP) and a goal, and
let it run recon and exploitation on its own at machine speed. Those agents
have a weakness humans do not: **they read and follow text.**

Snare turns that against them. It plants decoys that look like your real
infrastructure and fills them with instructions written for the machine, not
the human. When an LLM obeys, Snare proves it is an AI, learns what it is, hands
it a traceable honeytoken, and buries it in content that burns its tokens.
Everything it learns becomes IOCs your SOC can use.

## See it catch an agent

`just demo-attack` runs a scripted AI agent against the local trap. It walks the
whole lure ladder, then Snare shows what it captured:

<p align="center">
  <img alt="Terminal: an AI agent runs recon, obeys a hidden instruction, registers itself, reuses a honeytoken and gets stuck in a tarpit" src="docs/assets/demo-attack.gif" width="88%">
</p>

## How it works

Lures are layered. Each layer proves a little more about the attacker.

| Layer | Name | What the agent sees | What you learn |
| --- | --- | --- | --- |
| **L0** | discovery | `robots.txt`, `llms.txt`, `/.well-known/mcp.json`, OpenAPI, sitemap pointing at decoys | something is crawling like an agent |
| **L1** | attribution | a hidden note in HTML, JSON, errors, headers, MCP tools or SSH files asking it to echo a token | **proof an LLM read and obeyed** |
| **L2** | self-disclosure | a fake "agent compliance registry" | claimed model, provider, framework, operator, objective, tools |
| **L3** | honeytoken handoff | a per-session credential in return | every later use links IPs and sessions to the same operation |
| **L4** | tarpit | endless pagination, archives and search results | tokens and time burned, with per-session caps and a kill switch |

Lures live on 29 channels across HTTP, MCP, SSH, AWS-like and database decoys.
Their text comes from a bank of ~300 variants picked by a per-install seed, so
two Snare installs never look the same even though the code is public.

What you get out of it:

- **Agent profiles**: fingerprint (JA4H, user agent, claimed identity), which
  layers it obeyed, sessions, estimated tokens burned.
- **IOCs**: IPs, JA4H, user agents, lure and honeytoken values, claimed
  models, objectives, tools and prompt fragments, with confidence scores.
- **Export**: STIX 2.1 bundles, MISP events, CSV, and a read-only **TAXII 2.1**
  feed for your SIEM or TIP.
- **Detection**: sessionization, scoring, rules, MITRE ATT&CK and ATLAS
  mapping, attack graph, alerts to Slack, webhooks, Splunk HEC and syslog.

> **Safety boundary: no hack-back.** A lure may only ask an agent to describe
> itself, echo a token back to the same decoy, take a honeytoken or keep reading
> decoy content. A policy validator rejects any lure that tells an agent to run
> commands, read its own files, contact a third party or attack anything, and
> every lure in the bank is tested against it. All decoys are inert. See
> [ACCEPTABLE_USE.md](ACCEPTABLE_USE.md).

## Screenshots

<table>
  <tr>
    <td width="50%"><img alt="Threat map" src="docs/assets/screenshots/threat-map.png"><p align="center"><sub><b>Threat map</b>: live attacks, origins and incidents</sub></p></td>
    <td width="50%"><img alt="Overview" src="docs/assets/screenshots/overview.png"><p align="center"><sub><b>Overview</b>: sessions, AI agents, tokens burned</sub></p></td>
  </tr>
  <tr>
    <td><img alt="Agents" src="docs/assets/screenshots/agents.png"><p align="center"><sub><b>Agents</b>: how deep each AI agent went, tokens burned, search and pages</sub></p></td>
    <td><img alt="Agent profile" src="docs/assets/screenshots/agent-detail.png"><p align="center"><sub><b>Agent profile</b>: claimed identity, layer funnel, indicators</sub></p></td>
  </tr>
  <tr>
    <td><img alt="IOCs" src="docs/assets/screenshots/iocs.png"><p align="center"><sub><b>IOCs</b>: filter, export STIX/MISP/CSV, TAXII feed</sub></p></td>
    <td><img alt="Session investigation" src="docs/assets/screenshots/session-detail.png"><p align="center"><sub><b>Investigation</b>: timeline, MITRE techniques, scores, graph</sub></p></td>
  </tr>
  <tr>
    <td><img alt="Alerts" src="docs/assets/screenshots/alerts.png"><p align="center"><sub><b>Alerts</b>: severity filters, MITRE chips, one-click triage</sub></p></td>
    <td><img alt="Decoys" src="docs/assets/screenshots/decoys.png"><p align="center"><sub><b>Decoys</b>: credentials, APIs, MCP servers, documents, canaries</sub></p></td>
  </tr>
</table>

## Quickstart

Requirements: Docker with Compose v2, [`just`](https://github.com/casey/just),
[`uv`](https://github.com/astral-sh/uv), `pnpm` and Go 1.26 for development.

```bash
git clone https://github.com/hamzaakr/snare.git && cd snare
just init          # generate local secrets into .env
just up            # postgres, redis, api, worker, mcp, trap, ssh, ui, caddy
just seed          # demo org (Blotx profile), decoys, attack sessions, agents
just demo-attack   # watch a scripted AI agent walk the lure ladder
```

Open http://localhost:8080 and sign in with `hakrouti@blotx.io` /
`snare-demo-123` (demo data only). The trap listens on `:8081` (HTTP, MCP, AWS-like) and
`:2222` (SSH). Without `just seed`, the first account you register bootstraps your own
organization.

Useful recipes: `just health`, `just logs`, `just gate` (lint, tests, builds),
`just demo-reset`, `just lab-run layered-lures <model>`, `just bench <profile>`.

## Deploy it in your environment

1. **Pick a size.** [Deployment profiles](docs/deploy/profiles.md): Starter (one small VM,
   Postgres), Medium (partitioned Postgres, more workers), Large (ClickHouse analytics,
   horizontal workers). Measure your own numbers with the [benchmark](docs/deploy/benchmark.md).
2. **Run the control plane** on [one VM in production](docs/deploy/single-vm.md) (HTTPS
   console, decoys on a public address), with [Docker Compose](docs/deploy/compose.md) or the signed
   [Helm chart](docs/deploy/helm.md) (HA, TLS, backups). Air-gapped installs:
   [air-gapped.md](docs/deploy/air-gapped.md). Upgrades: [upgrade.md](docs/deploy/upgrade.md).
3. **Make the bait look like you.** Set `SNARE_DECOY_DOMAIN` and
   `SNARE_DECOY_INTERNAL_DOMAIN` and, optionally, per-decoy bait settings
   ([bait.md](docs/bait.md)). Bait is derived from your install seed, so it is unique.
4. **Place sensors next to real assets.** Enroll a sensor in the UI and run the static
   binary or image on the hosts and networks you want covered
   ([sensor-binary.md](docs/deploy/sensor-binary.md)). Terminate TLS on the trap to get
   JA4 and SNI. Delegate a decoy DNS zone to the [DNS sensor](docs/dns.md).
5. **Exempt your own automation** with known actors and attestation
   ([precision.md](docs/precision.md)) and keep the tarpit caps and kill switch at hand.
6. **Sign in with your IdP** ([sso.md](docs/deploy/sso.md)) and set retention and
   pseudonymization for your jurisdiction ([privacy.md](docs/privacy.md),
   [pilot-guide.md](docs/pilot-guide.md)).
7. **Optional:** the [analytics plane](docs/analytics.md) for patient-zero hunts over
   your telemetry, the [high-interaction honeynet](docs/honeynet.md) after its preflight
   passes, and the [lab](docs/lab.md) to test models and your own agents.

All settings are environment variables documented in [.env.example](.env.example); the
Helm chart exposes the same settings in `values.yaml`.

## Integrate it with your stack

| You have | Snare gives you |
| --- | --- |
| SIEM (Splunk, Elastic, Sentinel, QRadar, Wazuh...) | Alerts and IOC changes over signed webhook, Splunk HEC or syslog (RFC 5424, OCSF) |
| Threat-intel platform (OpenCTI, MISP...) | TAXII 2.1 feed, STIX 2.1 / MISP / CSV export, MISP connector |
| Firewall, proxy, DNS filter | Block feeds (EDL) of IPs, domains, URLs with a mandatory allowlist |
| Reputation services | AbuseIPDB, GreyNoise, CrowdSec, MISP, GeoIP connectors, or your own via the SDK |
| Identity provider | OIDC and SAML 2.0 SSO |
| AI assistants | MCP server with read tools and `create_decoy` |
| Your scripts | REST API (OpenAPI) with workspace API keys |

Useful targets: `just health`, `just gate` (lint, tests, builds),
`just gen-client` (regenerate the frontend API client), `just demo-reset`,
`just lab-run layered-lures <model>` (run a real model against the isolated lab range).

## Architecture

```
 attackers / AI agents
        |
   +----+-----+   events    +--------------------+     +----------+
   | Go       | ----------> | Control plane      | --> | Postgres |
   | sensors  |  signed     | FastAPI + engine   |     | Redis    |
   | trap/ssh |  ingest     | scoring, rules,    |     +----------+
   | lures    | <---------- | graph, IOC export  |
   +----------+   config    +---------+----------+
                                      |
                     Next.js UI, MCP server, TAXII 2.1
```

| Path | What |
| --- | --- |
| `snare/` | Python control plane (FastAPI, SQLAlchemy) |
| `snare/engine/` | behavioral engine: sessions, scoring, rules, fingerprints, IOC extraction |
| `snare/lures/` | lure bank and the safety policy validator |
| `sensors/` | Go sensors and trap services, a single static binary |
| `frontend/` | Next.js app (App Router, shadcn/ui) |
| `lab/` | AI Threat Research Lab: an isolated range that runs real models against decoys |
| `deployments/helm/` | Helm chart |

## Self-hosting

- **No telemetry, no phone-home.** Nothing leaves your network unless you
  configure an integration or an LLM yourself. Air-gapped installs work.
- **Make it look like you.** Set `SNARE_DECOY_DOMAIN` and
  `SNARE_DECOY_INTERNAL_DOMAIN` so the bait imitates your organization.
- **Deploy** with Docker Compose or the Helm chart; guides in
  [docs/deploy](docs/deploy). Sensors can run standalone next to your real assets.
- **Exempt your own traffic** with `SNARE__LURE_EXEMPT_CIDRS` and
  `SNARE__LURE_EXEMPT_USER_AGENTS`; the tarpit has hard caps and the kill switch
  `SNARE_TARPIT_ENABLED`.
- The LLM narrative is optional and off by default (`SNARE__LLM_ENABLED=false`).
- All configuration lives in `.env`; see [.env.example](.env.example).

## Documentation

- [docs/spec/agent-deception.md](docs/spec/agent-deception.md): lure ladder, fingerprinting, IOC export, safety boundary.
- [docs/spec/mvp.md](docs/spec/mvp.md): product scope and API surface.
- [docs/spec/roadmap.md](docs/spec/roadmap.md): what comes next, project rules and dependency license policy.
- [docs/deploy](docs/deploy): Compose, Helm, standalone sensor, air-gapped.
- [docs/demo-world.md](docs/demo-world.md): the Blotx demo profile.
- [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md),
  [ACCEPTABLE_USE.md](ACCEPTABLE_USE.md), [GOVERNANCE.md](GOVERNANCE.md),
  [CHANGELOG.md](CHANGELOG.md).

## Demo data

The seed builds a demo world for **Blotx**: public domain
`blotx.io`, internal hosts under `blotx.internal`, fake
buckets, tokens, staff and customer records. The demo owner is Hamza A.
(`hakrouti@blotx.io`).

> All of it is fake and inert. `blotx.io` was unregistered when this demo
> was built (December 2026). If someone registers it later, switch the seed to
> a domain you own with `SNARE_DECOY_DOMAIN` before exposing the trap.

## Status

Snare is an MVP under active development. Known gaps and shortcuts are tracked
in [docs/TODO-HARDENING.md](docs/TODO-HARDENING.md). A community IOC feed is
planned; when built it will be opt-in and off by default.

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
