#!/usr/bin/env bash
set -euo pipefail

cd /opt/ncvbdc-malaria
if command -v ufw >/dev/null 2>&1 && ufw status | grep -q "Status: active"; then
  ufw allow 8090/tcp >/dev/null 2>&1 || true
fi

docker compose -f deploy/docker-compose.kvm2-coexist.yml up -d --build

mkdir -p /var/backups/malaria_ncvbdc
CRON_CMD="0 2 * * * cd /opt/ncvbdc-malaria && docker compose -f deploy/docker-compose.kvm2-coexist.yml exec -T db pg_dump -U ncvbdc malaria_ncvbdc | gzip > /var/backups/malaria_ncvbdc/backup_\$(date +\%F).sql.gz"
(crontab -l 2>/dev/null | grep -v "malaria_ncvbdc" ; echo "$CRON_CMD") | crontab -

docker compose -f deploy/docker-compose.kvm2-coexist.yml ps
