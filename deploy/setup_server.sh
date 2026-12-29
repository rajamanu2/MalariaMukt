#!/usr/bin/env bash
set -euo pipefail

APP_DIR="/opt/ncvbdc-malaria"
cd "$APP_DIR"

echo "[1/5] Installing Docker & Docker Compose if missing..."
if ! command -v docker >/dev/null 2>&1; then
  apt-get update -y
  apt-get install -y ca-certificates curl gnupg ufw
  curl -fsSL https://get.docker.com | sh || apt-get install -y docker.io docker-compose-v2
fi

echo "[2/5] Configuring UFW firewall (22, 80, 443)..."
if command -v ufw >/dev/null 2>&1; then
  ufw allow 22/tcp >/dev/null 2>&1 || true
  ufw allow 80/tcp >/dev/null 2>&1 || true
  ufw allow 443/tcp >/dev/null 2>&1 || true
  ufw --force enable >/dev/null 2>&1 || true
fi

echo "[3/5] Ensuring production .env exists..."
if [ ! -f "$APP_DIR/.env" ]; then
  cp "$APP_DIR/deploy/.env.kvm2.example" "$APP_DIR/.env"
fi

echo "[4/5] Starting PostGIS, FastAPI backend, and Caddy reverse proxy..."
docker compose up -d --build

echo "[5/5] Installing daily PostgreSQL backup cron..."
mkdir -p /var/backups/malaria_ncvbdc
CRON_CMD="0 2 * * * cd /opt/ncvbdc-malaria && docker compose exec -T db pg_dump -U ncvbdc malaria_ncvbdc | gzip > /var/backups/malaria_ncvbdc/backup_\$(date +\%F).sql.gz"
(crontab -l 2>/dev/null | grep -v "malaria_ncvbdc" ; echo "$CRON_CMD") | crontab -

echo "Waiting for backend health check..."
sleep 6
curl -fsS http://127.0.0.1/api/health && echo ""
echo "Deployment complete! Live at http://189.31.80.224"
