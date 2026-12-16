cd /opt/app
git pull
./deploy.sh production
docker compose up -d
kubectl get pods -n sepa-core
aws s3 ls s3://blotx-prod-backups/
psql -h db-primary.blotx.internal -U app_rw sepa_core
ssh deploy@jenkins.blotx.internal
cat ~/.aws/credentials
