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
    # Launch the real executables (not uv/npm.cmd wrappers) so Ctrl+C never hits cmd's "Terminate batch job?" prompt.
    # Reload only watches source dirs, so writing scripts/ or PDFs does not restart the API mid-request.
    $reloadArgs = foreach ($d in "apps/api", "engine", "config", "taxonomy", "templates") { "--reload-dir"; $d }
    $procs += Start-Process -PassThru -NoNewWindow -FilePath ".venv\Scripts\python.exe" `
        -ArgumentList (@("-m", "uvicorn", "apps.api.main:create_app", "--factory", "--reload") + $reloadArgs + @("--port", $ApiPort))
    Step "Starting web on http://localhost:5173"
    $procs += Start-Process -PassThru -NoNewWindow -FilePath "node" -WorkingDirectory "apps/web" `
        -ArgumentList "node_modules/vite/bin/vite.js"
    Write-Host "Press Ctrl+C to stop both." -ForegroundColor Green
    # Wait on handles so a Ctrl+C is handled by the finally block below.
    $procs | ForEach-Object { $null = $_.Handle }
    while (-not ($procs | Where-Object { $_.HasExited })) { Start-Sleep -Milliseconds 500 }
    Write-Host "A process exited; shutting down." -ForegroundColor Yellow
}
finally {
    foreach ($p in $procs) {
        if (-not $p.HasExited) { & taskkill /PID $p.Id /T /F 2>&1 | Out-Null }
    }
}
