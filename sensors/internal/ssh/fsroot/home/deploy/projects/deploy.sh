#!/bin/bash
# roll out sepa-core to production
set -e
ENV=${1:-staging}
ssh deploy@jenkins.blotx.internal "trigger-build sepa-core $ENV"
aws s3 cp s3://blotx-ci-artifacts/sepa-core/latest.tgz /tmp/sepa-core.tgz
scp /tmp/sepa-core.tgz deploy@10.20.4.20:/opt/app/releases/
ssh deploy@10.20.4.20 "systemctl restart sepa-core"
