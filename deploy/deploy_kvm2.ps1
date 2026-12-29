param(
    [string]$ServerIp = "189.31.80.224",
    [string]$User = "root"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

Write-Host "[1/4] Building React GIGW frontend..." -ForegroundColor Cyan
Set-Location (Join-Path $Root "frontend")
& npm.cmd run build
if ($LASTEXITCODE -ne 0) { throw "Frontend build failed" }

$Archive = Join-Path $env:TEMP "ncvbdc_malaria_deploy.tar.gz"
if (Test-Path $Archive) { Remove-Item $Archive -Force }

Write-Host "[2/4] Packaging backend, frontend/dist, docker-compose & deploy scripts..." -ForegroundColor Cyan
Set-Location $Root
tar -czf $Archive --exclude="backend/.venv" --exclude="backend/__pycache__" --exclude="backend/.pytest_cache" --exclude="backend/*.db" --exclude="frontend/node_modules" backend frontend/dist docker-compose.yml deploy README.md

Write-Host "[3/4] Uploading bundle to ${User}@${ServerIp}:/opt/ncvbdc-malaria ..." -ForegroundColor Cyan
ssh "${User}@${ServerIp}" "mkdir -p /opt/ncvbdc-malaria"
scp $Archive "${User}@${ServerIp}:/tmp/ncvbdc_malaria_deploy.tar.gz"

Write-Host "[4/4] Extracting & starting PostGIS + FastAPI + Caddy on KVM2..." -ForegroundColor Cyan
ssh "${User}@${ServerIp}" "tar -xzf /tmp/ncvbdc_malaria_deploy.tar.gz -C /opt/ncvbdc-malaria && sed -i 's/\r$//' /opt/ncvbdc-malaria/deploy/setup_server.sh && bash /opt/ncvbdc-malaria/deploy/setup_server.sh"

Remove-Item $Archive -Force -ErrorAction SilentlyContinue
Write-Host "Done! Open http://${ServerIp}" -ForegroundColor Green
