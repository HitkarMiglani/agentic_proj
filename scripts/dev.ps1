<#
.SYNOPSIS
  Starts the database, applies Alembic migrations, then runs the API and the web app.
.PARAMETER NoDocker
  Skip starting the Postgres container (use when KNAP_DATABASE_URL points at your own database).
.PARAMETER MigrateOnly
  Apply migrations and exit.
#>
param(
    [switch]$NoDocker,
    [switch]$MigrateOnly,
    [int]$ApiPort = 8000
)

$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Step($text) { Write-Host "==> $text" -ForegroundColor Cyan }
function Check($what) { if ($LASTEXITCODE -ne 0) { throw "$what failed (exit $LASTEXITCODE)" } }

if (-not (Test-Path ".env")) { throw ".env not found. Copy .env.example to .env and set KNAP_JWT_SECRET." }

if (-not $NoDocker) {
    Step "Starting database"
    docker compose -f infra/docker-compose.yml up -d --wait db
    Check "docker compose"
}

Step "Syncing Python dependencies"
uv sync
Check "uv sync"

Step "Applying migrations (alembic upgrade head)"
uv run alembic upgrade head
Check "alembic upgrade"

if ($MigrateOnly) { return }

if (-not (Test-Path "apps/web/node_modules")) {
    Step "Installing web dependencies"
    npm --prefix apps/web ci
    Check "npm ci"
}

$procs = @()
try {
    Step "Starting API on http://localhost:$ApiPort"
    $procs += Start-Process -PassThru -NoNewWindow -FilePath "uv" `
        -ArgumentList "run", "uvicorn", "apps.api.main:create_app", "--factory", "--reload", "--port", $ApiPort
    Step "Starting web on http://localhost:5173"
    $procs += Start-Process -PassThru -NoNewWindow -FilePath "npm.cmd" `
        -ArgumentList "--prefix", "apps/web", "run", "dev"
    Write-Host "Press Ctrl+C to stop both." -ForegroundColor Green
    while (-not ($procs | Where-Object { $_.HasExited })) { Start-Sleep -Seconds 1 }
    Write-Host "A process exited; shutting down." -ForegroundColor Yellow
}
finally {
    foreach ($p in $procs) {
        if (-not $p.HasExited) { & taskkill /PID $p.Id /T /F 2>&1 | Out-Null }
    }
}
