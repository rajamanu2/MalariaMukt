param(
    [int]$VersionCode = 0,
    [string]$VersionName = "",
    [string]$ReleaseNotes = "Latest Malaria Mukt Bharat Android update.",
    [switch]$ForceUpdate,
    [switch]$SkipBuild,
    [string]$ServerIp = "189.31.80.224",
    [string]$User = "root",
    [string]$KeyPath = ""
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$AndroidDir = Join-Path $Root "android"
$GradleFile = Join-Path $AndroidDir "app\build.gradle.kts"

# Resolve SSH key (use scratch deploy key if present, or ~/.ssh/malaria_deploy_ed25519)
if (-not $KeyPath) {
    $candidates = @(
        "C:\Users\LIKKI\.gemini\antigravity\brain\e78eb4e8-dbb5-47ab-b427-a6fe5953c82d\scratch\deploykey\malaria_deploy_ed25519",
        (Join-Path $env:USERPROFILE ".ssh\malaria_deploy_ed25519")
    )
    $KeyPath = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $KeyPath -or -not (Test-Path $KeyPath)) {
    throw "SSH deploy key not found. Pass -KeyPath <path>."
}
$KnownHosts = Join-Path (Split-Path -Parent $KeyPath) "known_hosts"

# Optionally bump versionCode / versionName in build.gradle.kts
$gradleText = Get-Content $GradleFile -Raw
if ($VersionCode -gt 0) {
    $gradleText = [regex]::Replace($gradleText, 'versionCode\s*=\s*\d+', "versionCode = $VersionCode")
}
if ($VersionName) {
    $gradleText = [regex]::Replace($gradleText, 'versionName\s*=\s*"[^"]+"', "versionName = `"$VersionName`"")
}
if ($VersionCode -gt 0 -or $VersionName) {
    Set-Content $GradleFile $gradleText -Encoding UTF8
}

# Read active versionCode & versionName
$gradleText = Get-Content $GradleFile -Raw
$activeCode = [int]([regex]::Match($gradleText, 'versionCode\s*=\s*(\d+)').Groups[1].Value)
$activeName = ([regex]::Match($gradleText, 'versionName\s*=\s*"([^"]+)"').Groups[1].Value)
$apkName = "MalariaMukt-v$activeName.apk"
$aabName = "MalariaMukt-v$activeName-play.aab"
$releaseApk = Join-Path $AndroidDir "release\$apkName"
$releaseAab = Join-Path $AndroidDir "release\$aabName"

if (-not $SkipBuild) {
    Write-Host "[1/4] Building signed direct APK & Play Store AAB v$activeName (code $activeCode)..." -ForegroundColor Cyan
    Push-Location $AndroidDir
    & .\gradlew.bat :app:assembleDirectRelease :app:bundlePlayRelease --console=plain
    $code = $LASTEXITCODE
    Pop-Location
    if ($code -ne 0) { throw "Gradle release build failed" }
}

$builtApk = Join-Path $AndroidDir "app\build\outputs\apk\direct\release\app-direct-release.apk"
$builtAab = Join-Path $AndroidDir "app\build\outputs\bundle\playRelease\app-play-release.aab"
New-Item -ItemType Directory -Force (Join-Path $AndroidDir "release") | Out-Null
if (Test-Path $builtApk) {
    Copy-Item $builtApk $releaseApk -Force
}
if (Test-Path $builtAab) {
    Copy-Item $builtAab $releaseAab -Force
}
if (-not (Test-Path $releaseApk)) {
    throw "Release APK not found at $releaseApk"
}

Write-Host "[2/4] Generating OTA manifest app-version.json..." -ForegroundColor Cyan
$manifestPath = Join-Path $AndroidDir "release\app-version.json"
$manifestObj = @{
    version_code = $activeCode
    version_name = $activeName
    apk_url = "/$apkName"
    play_store_url = "https://play.google.com/store/apps/details?id=com.ncvbdc.malariamukt"
    release_notes = $ReleaseNotes
    force_update = [bool]$ForceUpdate
    published_at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
}
$manifestJson = $manifestObj | ConvertTo-Json -Depth 3
[IO.File]::WriteAllText($manifestPath, $manifestJson, (New-Object Text.UTF8Encoding($false)))

Write-Host "[3/4] Uploading $apkName and app-version.json to ${ServerIp}..." -ForegroundColor Cyan
scp -i $KeyPath -o UserKnownHostsFile=$KnownHosts -o StrictHostKeyChecking=accept-new -o BatchMode=yes `
    $releaseApk $manifestPath "${User}@${ServerIp}:/opt/ncvbdc-malaria/frontend/dist/"
if ($LASTEXITCODE -ne 0) { throw "SCP upload failed" }

ssh -i $KeyPath -o UserKnownHostsFile=$KnownHosts -o StrictHostKeyChecking=accept-new -o BatchMode=yes `
    "${User}@${ServerIp}" "chmod a+r /opt/ncvbdc-malaria/frontend/dist/$apkName /opt/ncvbdc-malaria/frontend/dist/app-version.json"

Write-Host "[4/4] Verifying live OTA endpoint and APK..." -ForegroundColor Cyan
$apiUrl = "http://${ServerIp}:8090/api/app-update"
$apkUrl = "http://${ServerIp}:8090/$apkName"
$resp = Invoke-WebRequest $apiUrl -UseBasicParsing -TimeoutSec 15
$head = Invoke-WebRequest $apkUrl -Method Head -UseBasicParsing -TimeoutSec 15
Write-Host "OTA Manifest ($($resp.StatusCode)): $($resp.Content)" -ForegroundColor Green
Write-Host "APK HEAD ($($head.StatusCode)): Content-Length=$($head.Headers['Content-Length']) -> $apkUrl" -ForegroundColor Green
