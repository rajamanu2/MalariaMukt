<#
.SYNOPSIS
    One-click sync from local workspace to Hostinger KVM2 (https://malaria.mapasoftec.com).
.EXAMPLE
    .\deploy\sync-live.ps1
    .\deploy\sync-live.ps1 -FrontendOnly
    .\deploy\sync-live.ps1 -SkipTests
#>
param(
    [switch]$SkipTests,
    [switch]$FrontendOnly,
    [string]$SshKey = "C:\Users\LIKKI\.ssh\mapa_sftp_deploy_20261107",
    [string]$Server = "root@189.31.80.224",
    [string]$RemoteDir = "/opt/ncvbdc-malaria",
    [string]$LiveUrl = "https://malaria.mapasoftec.com",
    [string]$LocalUrl = "http://127.0.0.1:8000"
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot

function Step([string]$Msg) {
    Write-Host "`n==> $Msg" -ForegroundColor Cyan
}

if (-not (Test-Path $SshKey)) {
    throw "SSH key not found at $SshKey"
}

try {
    # 1. Backend tests (unless skipped or FrontendOnly)
    if (-not $SkipTests -and -not $FrontendOnly) {
        Step "Running backend pytest suite..."
        Push-Location (Join-Path $RepoRoot "backend")
        try {
            uv run python -m pytest -q
            if ($LASTEXITCODE -ne 0) { throw "Backend pytest failed ($LASTEXITCODE)" }
        } finally {
            Pop-Location
        }
    }

    # 2. Build frontend production bundle
    Step "Building frontend production bundle (npm.cmd run build)..."
    Push-Location (Join-Path $RepoRoot "frontend")
    try {
        npm.cmd run build
        if ($LASTEXITCODE -ne 0) { throw "Frontend build failed ($LASTEXITCODE)" }
    } finally {
        Pop-Location
    }

    # Extract built JS bundle filename for verification
    $indexHtml = Get-Content -Raw (Join-Path $RepoRoot "frontend\dist\index.html")
    $jsMatch = [regex]::Match($indexHtml, 'assets/(index-[A-Za-z0-9_-]+\.js)')
    $builtJs = if ($jsMatch.Success) { $jsMatch.Groups[1].Value } else { "" }
    Write-Host "Built JS bundle: $builtJs" -ForegroundColor Green

    # 3. Package & upload to KVM2
    $tarName = "ncvbdc_sync_$(Get-Date -Format 'yyyyMMdd_HHmmss').tar.gz"
    $tarPath = Join-Path $env:TEMP $tarName

    Step "Packaging and uploading to $Server..."
    Push-Location $RepoRoot
    try {
        if ($FrontendOnly) {
            tar -czf $tarPath frontend/dist
        } else {
            tar -czf $tarPath `
                --exclude="backend/.venv" `
                --exclude="backend/__pycache__" `
                --exclude="backend/app/__pycache__" `
                --exclude="backend/app/routers/__pycache__" `
                --exclude="backend/*.db" `
                backend frontend/dist context knowledge_base deploy docker-compose.yml
        }
        if ($LASTEXITCODE -ne 0) { throw "tar packaging failed ($LASTEXITCODE)" }
    } finally {
        Pop-Location
    }

    scp -i $SshKey $tarPath "${Server}:${RemoteDir}/${tarName}"
    if ($LASTEXITCODE -ne 0) { throw "scp upload failed ($LASTEXITCODE)" }
    Remove-Item $tarPath -Force -ErrorAction SilentlyContinue

    # 4. Extract & restart/rebuild on KVM2
    if ($FrontendOnly) {
        Step "Updating frontend/dist and restarting KVM2 backend container..."
        $remoteCmd = "cd $RemoteDir && rm -rf frontend/dist && tar -xzf $tarName && rm -f $tarName && docker compose -f deploy/docker-compose.kvm2-coexist.yml --env-file .env restart backend && sleep 3"
    } else {
        Step "Extracting sync archive and rebuilding KVM2 backend container..."
        $remoteCmd = "cd $RemoteDir && rm -rf frontend/dist && tar -xzf $tarName && rm -f $tarName && docker compose -f deploy/docker-compose.kvm2-coexist.yml --env-file .env up -d --build backend && sleep 4"
    }

    ssh -i $SshKey $Server $remoteCmd
    if ($LASTEXITCODE -ne 0) { throw "Remote deploy command failed ($LASTEXITCODE)" }

    # 5. Verify live & local parity
    Step "Verifying live ($LiveUrl) and local ($LocalUrl)..."
    $health = curl.exe -sS --fail "$LiveUrl/api/health" | ConvertFrom-Json
    $sources = curl.exe -sS --fail "$LiveUrl/api/chat/sources" | ConvertFrom-Json
    $liveHtml = curl.exe -sS --fail "$LiveUrl/"

    if ($builtJs -and -not ($liveHtml -match [regex]::Escape($builtJs))) {
        throw "Live site $LiveUrl does not serve $builtJs"
    }

    $localStatus = "not running"
    try {
        $localHtml = curl.exe -sS --fail "$LocalUrl/" 2>$null
        if ($builtJs -and ($localHtml -match [regex]::Escape($builtJs))) {
            $localStatus = "synced ($builtJs)"
        } elseif ($localHtml) {
            $localStatus = "running"
        }
    } catch {
        $localStatus = "not running"
    }

    Write-Host "`nSYNC COMPLETE!" -ForegroundColor Green
    Write-Host "  Live Health : $($health.status)"
    Write-Host "  Live Bundle : $builtJs"
    Write-Host "  RAG Sources : $($sources.total_files) files ($($sources.total_chunks) chunks)"
    Write-Host "  Local URL   : $LocalUrl -> $localStatus"
    Write-Host "  Live URL    : $LiveUrl -> synced"
} catch {
    Write-Error $_
    exit 1
}
