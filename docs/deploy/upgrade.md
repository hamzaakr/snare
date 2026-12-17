# Upgrading

Snare has no automatic rollback for database changes. Back up the database
before every upgrade, and treat migrations as one-way.

## Before any upgrade

1. Read the changelog for the new version and any migration notes.
2. Back up Postgres (see below).
3. Note the current image tag or chart version so you can roll back the code.

## Compose

```bash
git pull
docker compose exec -T postgres pg_dump -U snare -d snare -Fc > snare-$(date +%F).dump
just up          # rebuilds images and recreates changed containers
just health
```

`just init` is not needed again. Existing `.env` is kept. If the upgrade adds
new required variables, `just init` lists them as missing. Add them by hand.
The one-shot `migrate` service runs `alembic upgrade head` before the API,
worker and MCP start, so the migration runs once during `just up`.

To roll back code, check out the previous tag and run `just up`. Do not
roll back a migration unless the release notes say it is safe.

## Helm

```bash
pg_dump ...                         # back up the external database first
helm upgrade snare deployments/helm/snare \
  --namespace snare \
  --reuse-values \
  --set image.tag=<new-version>      # or upgrade the chart in place
```

The migration Job runs on `pre-upgrade`, before the new API, worker and MCP
pods start. If it fails, Helm stops the upgrade and the old pods keep running.
Check the Job logs with `kubectl -n snare logs job/snare-migrate`.

Use `--reuse-values` only if you use `secrets.existingSecret`. Values passed
with `--set` on the first install are not persisted otherwise.

To roll back: `helm rollback snare <revision>`. Helm does not reverse
migrations, so roll back only to a release that works with the current schema.

## Sensors

Sensor binaries and sensor images are versioned with the control plane. After a
control-plane upgrade, restart standalone sensors so they pick up the new binary.
Compose and Helm sensors update with the rest of the release.

## Restore

```bash
docker compose exec -T postgres pg_restore -U snare -d snare --clean --if-exists < snare-YYYY-MM-DD.dump
```

Stop `api` and `worker` first so nothing writes during the restore.
