# Demo world: Blotx

Single source of truth for realistic demo data (seed, fixtures, sensor decoy
content, frontend mocks). The public domain `blotx.io` was unregistered when this demo was built
(December 2026); `blotx.internal` is internal-only. Everything (people, hosts,
credentials, incidents) is fictional and inert.

## Company

- **Blotx** (demo profile): Tunisian fintech (instant payments, cards, credit), HQ Tunis,
  ~1,800 employees, AWS `eu-west-3` + `us-east-1`, Kubernetes (EKS), GitHub, Okta,
  Datadog, Splunk.
- Public domain: `blotx.io`. Internal DNS: `blotx.internal`.
- Org name in app: `Blotx`.

## Workspaces

| Name | Purpose |
| --- | --- |
| `Production` | main: prod cloud, SEPA core, customer APIs (most data lives here) |
| `Corporate IT` | AD, VPN, endpoints, M365, internal wiki |
| `Staging` | pre-prod, CI/CD, developer tooling |

## People (members)

Login stays `snare-demo-123` for all.

| Name | Email | Role |
| --- | --- | --- |
| Hamza A. | hakrouti@blotx.io | owner (SOC lead) — primary demo login |
| Youssef Ben Salah | youssef.bensalah@blotx.io | admin (detection engineer) |
| Amira Trabelsi | amira.trabelsi@blotx.io | member (SOC analyst L2) |
| Mehdi Jaziri | mehdi.jaziri@blotx.io | member (SOC analyst L1) |
| Claire Dubois | claire.dubois@blotx.io | member (cloud security) |
| Karim Gharbi | karim.gharbi@blotx.io | viewer (CISO) |

## Hostnames (use these, never example.com)

Public: `api.blotx.io`, `admin.blotx.io`,
`portail-partenaires.blotx.io`, `docs.blotx.io`,
`status.blotx.io`, `mcp-tools.blotx.io`.

Internal: `db-primary.blotx.internal`, `sepa-core-db.blotx.internal`,
`vault.blotx.internal`, `bastion-02.blotx.internal`,
`jenkins.blotx.internal`, `backup-store.blotx.internal`,
`splunk-hec.blotx.internal`, `syslog-01.blotx.internal`,
`billing.blotx.internal`, `auth-gateway.blotx.internal`,
`wiki.blotx.internal`, `dc01.corp.blotx.internal`.

Edge sensors: `edge-tun-01`, `edge-tun-02`, `edge-iad-01`, `edge-fra-01`,
`edge-sin-01`, `edge-syd-01`, `edge-jnb-01` (suffix `.blotx.internal`).

AWS accounts (fake 12-digit): prod `482913057716`, staging `733105298440`.
S3 buckets: `blotx-prod-backups`, `blotx-sepa-ledger-archive`, `blotx-ci-artifacts`.

These names are for seeded data, docs and mocks. The running SSH, AWS and MCP
decoys render their own hosts, network, account, buckets and users for each
install from the configured Blotx domains. They look like the same bank but
are not these exact values (see [bait.md](bait.md)). A decoy setting such as
`account_id` pins a value.

## IP policy (kept on purpose)

- Attacker / external IPs: **only** RFC 5737 (`192.0.2.0/24`, `198.51.100.0/24`,
  `203.0.113.0/24`). They look real in the UI, and they never point at a real
  person or company.
- Internal: RFC 1918 (`10.20.0.0/16` prod, `10.40.0.0/16` corp, `10.60.0.0/16` staging).
- Integration endpoints use `*.blotx.internal` so nothing ever leaves the box.

## Threat actors (for sessions, incidents, narratives)

Map each to RFC 5737 IPs, plausible ASNs/countries, and user agents:

- **AI agent ops** (autonomous LLM agent, MCP + API, fast tool-use cadence).
- **Credential stuffers** (scripted, residential-proxy rotation, `python-requests`, `Go-http-client`).
- **Human operator** (hands-on-keyboard via SSH honeypot, typos, pauses, `wget` staging).
- **Mass scanners** (masscan/zgrab/nuclei sweeps, `.env` and `/.git/config` probes).
- **Insider-ish** (corp VPN IP touching the decoy wiki runbook and kube secret).
- **Supply-chain probe** (leaked GitHub token canary used from a CI runner).

Time spread: last 30 days, denser in the last 72 hours, a few sessions active now.

## Inert material

Fake credentials must look real (AKIA-format keys, realistic passwords, PATs) but
grant nothing. Do not use the literal string `decoy`, `fake`, `canary`, or
`not-real` inside material an attacker sees: those are tells. Inertness is
guaranteed by the platform, not by the string.
