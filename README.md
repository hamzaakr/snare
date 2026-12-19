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
  <img alt="Next.js" src="https://img.shields.io/badge/next.js-16-000000">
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
  <img alt="Snare UI tour: threat map, overview, agents, IOCs, investigation, incidents, operations, alerts" src="docs/assets/ui-tour.gif" width="100%">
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
- **Investigation**: incidents and operations that group sessions by operator
  across addresses and days, known actors, threat hunts, and a live threat map.

Beyond the lure ladder:

- **DNS canaries**: an authoritative DNS sensor for a zone you delegate. Every
  decoy embeds a `<canary_id>.<zone>` name, so a lookup alone raises an alert.
- **Honeynet**: optional high-interaction cells (web, database, domain
  controller) behind a mandatory `snare doctor --high-interaction` preflight.
- **Internal AI agents**: plant lures where your own agents read, and get an AI
  finding when one of them obeys an injected instruction.
- **Enrichment and response**: AbuseIPDB, GreyNoise, CrowdSec, MISP and GeoIP
  connectors with your own keys, plus block feeds for firewalls.
- **Precision**: workspace policies, known-actor rules and suppression keep
  internet noise out of the alert queue.
- **Analytics plane** (optional): searches your DNS, proxy and Zeek logs for
  decoy material seen elsewhere in the network.
- **Enterprise**: OIDC and SAML sign-in, GDPR privacy settings with retention,
  pseudonymization and erasure, monthly event partitions, Helm profiles.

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
  <tr>
    <td><img alt="Incidents" src="docs/assets/screenshots/incidents.png"><p align="center"><sub><b>Incidents</b>: related sessions and alerts grouped into one case</sub></p></td>
    <td><img alt="Operations" src="docs/assets/screenshots/operations.png"><p align="center"><sub><b>Operations</b>: one operator across addresses and days</sub></p></td>
  </tr>
  <tr>
    <td><img alt="Connectors" src="docs/assets/screenshots/connectors.png"><p align="center"><sub><b>Connectors</b>: AbuseIPDB, GreyNoise, CrowdSec, MISP, GeoIP</sub></p></td>
    <td><img alt="Honeynet" src="docs/assets/screenshots/honeynet.png"><p align="center"><sub><b>Honeynet</b>: high-interaction cells behind a preflight</sub></p></td>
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

Open http://localhost:8080 and sign in with `hakrouti@blotx.io`
/ `snare-demo-123` (demo data only). The trap listens on `:8081` (HTTP, MCP,
AWS-like) and `:2222` (SSH).

Useful targets: `just health`, `just gate` (lint, tests, builds),
`just gen-client` (regenerate the frontend API client), `just demo-reset`,
`just sso-dev` (local Keycloak for OIDC and SAML),
`just lab-run layered-lures <model>` (run a real model against the isolated lab range).

## Architecture

```
 attackers / AI agents
        |
   +----+-----+   events    +--------------------+     +----------+
   | Go       | ----------> | Control plane      | --> | Postgres |
   | sensors  |  signed     | FastAPI + engine   |     | Redis    |
   | trap/ssh |  ingest     | scoring, rules,    |     +----------+
   | dns      | <---------- | graph, IOC export, |
   | honeynet |   config    | connectors         |
   +----------+             +---------+----------+
                                      |
              Next.js UI, MCP server, TAXII 2.1, block feeds
              optional analytics plane (ClickHouse + Vector)
```

| Path | What |
| --- | --- |
| `snare/` | Python control plane (FastAPI, SQLAlchemy) |
| `snare/engine/` | behavioral engine: sessions, scoring, rules, fingerprints, IOC extraction |
| `snare/lures/` | lure bank and the safety policy validator |
| `snare/honeynet/` | high-interaction cells and their preflight |
| `snare/connectors/` | enrichment and response connectors |
| `snare/analytics/` | analytics plane: hunts over your own telemetry |
| `sensors/` | Go sensors and trap services, a single static binary |
| `frontend/` | Next.js app (App Router, shadcn/ui) |
| `lab/` | AI Threat Research Lab: an isolated range that runs real models against decoys |
| `deployments/helm/` | Helm chart and sizing profiles |
| `deployments/single-vm/` | production Compose for one VM |

## Self-hosting

- **No telemetry, no phone-home.** Nothing leaves your network unless you
  configure an integration or an LLM yourself. Air-gapped installs work.
- **Make it look like you.** Set `SNARE_DECOY_DOMAIN` and
  `SNARE_DECOY_INTERNAL_DOMAIN` so the bait imitates your organization.
- **Deploy** with Docker Compose, a single VM or the Helm chart; guides in
  [docs/deploy](docs/deploy). Sensors can run standalone next to your real assets.
- **Sign in with your IdP** over OIDC or SAML ([docs/deploy/sso.md](docs/deploy/sso.md)).
- **Exempt your own traffic** with `SNARE__LURE_EXEMPT_CIDRS` and
  `SNARE__LURE_EXEMPT_USER_AGENTS`; the tarpit has hard caps and the kill switch
  `SNARE_TARPIT_ENABLED`.
- The LLM narrative is optional and off by default (`SNARE__LLM_ENABLED=false`).
- All configuration lives in `.env`; see [.env.example](.env.example).

## Documentation

- [docs/spec/agent-deception.md](docs/spec/agent-deception.md): lure ladder, fingerprinting, IOC export, safety boundary.
- [docs/spec/mvp.md](docs/spec/mvp.md): product scope and API surface.
- [docs/spec/roadmap.md](docs/spec/roadmap.md): what comes next, project rules and dependency license policy.
- [docs/README.md](docs/README.md): index of every guide.
- [docs/deploy](docs/deploy): Compose, single VM, Helm and profiles, standalone sensor, SSO, air-gapped, upgrades.
- [docs/integrations.md](docs/integrations.md), [docs/connectors.md](docs/connectors.md), [docs/iocs.md](docs/iocs.md): alerts, enrichment, IOC export and block feeds.
- [docs/dns.md](docs/dns.md), [docs/honeynet.md](docs/honeynet.md), [docs/internal-agents.md](docs/internal-agents.md), [docs/analytics.md](docs/analytics.md): the optional sensors and planes.
- [docs/incidents.md](docs/incidents.md), [docs/operations.md](docs/operations.md), [docs/precision.md](docs/precision.md): investigation and noise control.
- [docs/privacy.md](docs/privacy.md), [docs/pilot-guide.md](docs/pilot-guide.md): GDPR settings and running a pilot.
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

Snare is under active development. Known gaps and shortcuts are tracked
in [docs/TODO-HARDENING.md](docs/TODO-HARDENING.md). Per-workspace block feeds
exist today; a community IOC feed is planned, and when built it will be opt-in
and off by default.

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
