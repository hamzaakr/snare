# Helm (Kubernetes)

The chart lives in `deployments/helm/snare`. It deploys the same components as
Compose: API, worker, MCP server, UI, the trap and SSH sensors, and a migration
Job. Postgres and Redis are expected to be external unless you turn on the
bundled single-replica options for evaluation.

## Install from the published chart

Each release publishes the chart as an OCI artifact next to the images, both signed
with Sigstore (keyless, GitHub Actions identity) and with SLSA provenance:

```bash
VERSION=0.1.0
ID='https://github.com/hamzaakr/snare/.github/workflows/release.yml@refs/tags/v.*'
ISSUER=https://token.actions.githubusercontent.com

# Optional but recommended: verify the chart and an image before installing.
cosign verify ghcr.io/hamzaakr/charts/snare:$VERSION \
  --certificate-identity-regexp "$ID" --certificate-oidc-issuer "$ISSUER"
cosign verify ghcr.io/hamzaakr/snare/api:$VERSION \
  --certificate-identity-regexp "$ID" --certificate-oidc-issuer "$ISSUER"

helm install snare oci://ghcr.io/hamzaakr/charts/snare --version $VERSION -f my-values.yaml
```

The `.tgz` is also attached to the GitHub release. Installing from a checkout of this
repository (`deployments/helm/snare`) works the same way.

## Before you install

1. Images. By default the chart pulls the release images for its `appVersion`:
   - `ghcr.io/hamzaakr/snare/api` (also used for `worker` and `mcp`, which run the same image with a different command)
   - `ghcr.io/hamzaakr/snare/ui`
   - `ghcr.io/hamzaakr/snare/trap`
   - `ghcr.io/hamzaakr/snare/ssh`
   - `ghcr.io/hamzaakr/snare/dns` (only with `dns.enabled`)

   Releases also publish `ghcr.io/hamzaakr/snare/hostfwd` (honeynet host telemetry
   forwarder) and `ghcr.io/hamzaakr/snare/hnprobe` (honeynet preflight probe), used by the
   optional honeynet described in [honeynet.md](../honeynet.md); the cell images
   themselves are built locally from `deployments/honeynet/images`.

   For a fork or an internal mirror set `image.registry` and `image.repository`
   (images are `<registry>/<repository>/<component>:<tag>`). The Dockerfile targets
   are `api`, `ui`, `trap`, `ssh`, `dns`, `hostfwd` and `hnprobe`.
2. Provision Postgres 16 and Redis 7 (or use the bundled options below).
3. Generate platform secrets. `just init` writes them to `.env`, or use:
   ```bash
   openssl rand -hex 32                         # secrets.jwtSecret
   uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"  # encryptionKey
   openssl rand -hex 16                         # lureSeed (32 hex chars)
   ```
   Sensor tokens use the form `ds_<random>`.

## Recommended: existing Secret

Create a Secret yourself with these keys (names match the env vars the code reads):

| Key | Required | Notes |
| --- | --- | --- |
| `SNARE__JWT_SECRET` | yes | HS256 key |
| `SNARE__ENCRYPTION_KEY` | yes | Fernet key; losing it makes stored credentials unreadable |
| `SNARE__LURE_SEED` | yes | 32 hex chars |
| `SNARE_SENSOR_TOKEN_TRAP` | yes | trap enrollment token |
| `SNARE_SENSOR_TOKEN_SSH` | yes | SSH enrollment token |
| `SNARE_SENSOR_TOKEN_DNS` | with `dns.enabled` | DNS sensor enrollment token |
| `SNARE__DB_URI` | yes | `postgresql+asyncpg://user:pw@host:5432/snare` |
| `SNARE__REDIS_URL` | yes | `redis://host:6379/0` |
| `ANTHROPIC_API_KEY` | no | only with `config.llmEnabled=true` |

Then install:

```bash
helm install snare deployments/helm/snare \
  --namespace snare --create-namespace \
  --set secrets.existingSecret=snare-secrets \
  --set config.appUrl=https://snare.example.com \
  --set config.apiUrl=https://snare.example.com/api \
  --set config.publicTrapUrl=https://trap.snare.example.com \
  --set config.publicSshHost=ssh.snare.example.com \
  --set config.corsOrigins=https://snare.example.com \
  --set ingress.enabled=true \
  --set ingress.className=nginx \
  --set ingress.host=snare.example.com \
  --set ingress.tls.enabled=true
```

Use a values file for anything beyond a test. Do not put secrets in it.

## Dev-only: secrets in values

`secrets.*` and `externalDatabase.uri` can be set in values instead. Helm then stores
them in release history. The chart fails to render if a required secret is missing,
so an install never starts with an empty JWT key.

## Bundled Postgres and Redis (evaluation only)

```bash
helm install snare deployments/helm/snare \
  --set postgresql.enabled=true --set secrets.postgresPassword=<generated> \
  --set redis.enabled=true \
  --set secrets.jwtSecret=... --set secrets.encryptionKey=... \
  --set secrets.lureSeed=... --set secrets.sensorTokenTrap=... --set secrets.sensorTokenSsh=...
```

The bundled Postgres uses a single PVC with no backups and no HA. Redis has no
persistence (`emptyDir`). Do not use these for real data.

## Migrations

A Job named `<release>-migrate` runs `alembic upgrade head` as a Helm hook on
`post-install` and `pre-upgrade`. API pods do not run migrations. If the Job fails,
the release is marked failed; check `kubectl logs job/<release>-migrate`.

## Sensors

- `trap` and `ssh` have Services of type `ClusterIP` by default. Set
  `trap.service.type` and `ssh.service.type` to `LoadBalancer` or `NodePort`,
  or front them with your own load balancer, so attackers can reach them.
- A NetworkPolicy (`sensorNetworkPolicy.enabled`) lets sensors accept traffic
  from anywhere on their ports and send traffic only to the API pods (port 8000)
  and DNS. It needs a CNI that enforces NetworkPolicy. Set
  `sensorNetworkPolicy.dnsNamespace` if DNS runs somewhere other than `kube-system`.
- Sensors do not receive the platform Secret. They get only their own token.
- The DNS sensor is off by default. With `dns.enabled=true` and
  `secrets.sensorTokenDns`, it runs as a Deployment that listens on port 5353. A
  Service publishes it on UDP and TCP 53 (`dns.service.port`). Set
  `dns.service.type=LoadBalancer` and delegate the decoy zone to that address.
  See [DNS canaries](../dns.md). `dns.answerA` / `dns.answerAAAA` stay empty by
  default, so answers are inert. `dns.rateLimit` caps queries per source prefix.

## Analytics plane (optional)

`analytics.enabled` points the API and worker at an existing ClickHouse
(`analytics.clickhouse.url`, password from `analytics.clickhouse.existingSecret`). The
chart installs no ClickHouse and no collector: see `docs/analytics.md` and
`values-analytics-vector.yaml` for the upstream Vector chart.

## Security defaults

Every pod runs as a non-root UID (10001 for the control plane and UI, 65532 for
the sensors, the distroless default), with `runAsNonRoot`, `RuntimeDefault` seccomp,
`allowPrivilegeEscalation: false`, all capabilities dropped and
`readOnlyRootFilesystem: true`. Writable paths are `emptyDir` mounts (`/tmp`, and
`/app/.next/cache` for the UI). Every container has resource requests and limits.

## Verify

```bash
helm lint deployments/helm/snare --set secrets.jwtSecret=... --set secrets.encryptionKey=... --set secrets.lureSeed=... --set secrets.sensorTokenTrap=... --set secrets.sensorTokenSsh=... --set externalDatabase.uri=... --set externalRedis.url=...
helm template snare deployments/helm/snare --set ... | kubectl apply --dry-run=server -f -
kubectl -n snare get pods
```

`helm lint` does not fail on missing required secrets; `helm template` and
`helm install` do. Render with real values to catch those.

Optional end-to-end check on a throwaway [kind](https://kind.sigs.k8s.io) cluster:
`just e2e-kind` (or `scripts/e2e/kind.sh`; `KEEP=1` keeps the cluster). It builds the
images, installs the chart with the bundled Postgres and Redis, two API replicas, a
worker HPA and backups, waits for every rollout, signs a user in through the API and
runs one backup. The same check runs on demand in GitHub Actions ("E2E (manual)").

## TLS

With `ingress.tls.enabled=true` the ingress serves the certificate in
`ingress.tls.secretName`. To have it issued and renewed automatically, install
[cert-manager](https://cert-manager.io) and set
`ingress.tls.certManagerClusterIssuer=<your ClusterIssuer>` (for example
`letsencrypt-prod`). Also set `config.cookieSecure=true` (the default).

## High availability

The API, worker, MCP server and UI are stateless and scale horizontally; workers
share the event stream with unique consumer names and keep each source IP's events
in order (`SNARE__ENGINE_CONCURRENCY` sets in-process parallelism).

```yaml
api: {replicas: 2}
mcp: {replicas: 2}
autoscaling:
  worker: {enabled: true, minReplicas: 2, maxReplicas: 8}
  ui: {enabled: true, minReplicas: 2, maxReplicas: 4}
```

- `highAvailability.spreadAcrossNodes` (default on) spreads replicas of each component
  across nodes and zones.
- `highAvailability.podDisruptionBudget` (default on) adds a PodDisruptionBudget
  (`minAvailable: 1`) to every component that runs 2+ replicas, so node drains keep
  it up. Single-replica components get none, so they never block a drain.
- With `autoscaling.<component>.enabled`, the HorizontalPodAutoscaler owns the
  replica count (needs metrics-server).
- Use a managed or replicated Postgres 16 and Redis 7 (`externalDatabase.uri`,
  `externalRedis.url`). The bundled ones are single-instance.
- Sensors: several trap or SSH replicas behind one load balancer should share tarpit
  state through a dedicated Redis (`SNARE_TARPIT_REDIS_URL`, see
  `docs/deploy/sensor-binary.md`).

Sizing values (`config.dbPoolSize`, `config.dbMaxOverflow`, `config.webConcurrency`,
`config.engineConcurrency`, `config.eventRetentionDays`, `config.retentionSweepEnabled`)
and ready-made Starter, Medium and Large values files are described in
[deployment profiles](profiles.md). `config.extraEnv` renders any other non-secret
`SNARE__*` setting into the ConfigMap.

## Backups

`backup.enabled=true` adds a CronJob that runs `pg_dump --format=custom` on
`backup.schedule` (default 03:00 UTC daily) into a volume and deletes dumps older than
`backup.retentionDays`. It reads the database URI from the platform Secret. The volume
is a chart-managed PVC kept on uninstall, or `backup.existingClaim` (point it at
storage that lives outside the cluster, such as NFS or an object-storage CSI driver).

Back up `SNARE__ENCRYPTION_KEY` separately and securely: integration credentials in a
restored database are encrypted with it.

Restore into an empty database, then start the release (the migration Job brings the
schema to the current version):

```bash
kubectl -n snare scale deploy -l app.kubernetes.io/instance=snare --replicas=0
pg_restore --clean --if-exists --no-owner --dbname "postgresql://user:pw@host:5432/snare" snare-<timestamp>.dump
helm upgrade snare deployments/helm/snare --reuse-values
```

Managed databases with point-in-time recovery are still the better primary backup; the
CronJob gives a portable, provider-independent copy.

