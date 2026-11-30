<#
.SYNOPSIS
    Nagarik Sahayak - one-command demo stack for Windows (PowerShell).

.DESCRIPTION
    Builds and runs the whole app with Docker Compose. No secret keys required.
    Open http://localhost:3000, sign in with any 10-digit number and OTP 123456.

.PARAMETER Action
    up      (default) build the images and start the stack, then wait until it is reachable
    down    stop and remove the containers (keeps the database volume)
    reset   stop and remove the containers AND the database volume (fresh start)
    logs    follow the logs of all services
    status  show container status and the demo URLs
    rebuild rebuild images from scratch (no cache) and start

.EXAMPLE
    .\run.ps1
    .\run.ps1 up
    .\run.ps1 logs
    .\run.ps1 down
#>
[CmdletBinding()]
param(
    [ValidateSet('up', 'down', 'reset', 'logs', 'status', 'rebuild')]
    [string]$Action = 'up'
)

$ErrorActionPreference = 'Stop'
# Run from the repo root (the folder this script lives in), whatever the caller's cwd.
Set-Location -Path $PSScriptRoot

$FrontendUrl = 'http://localhost:3000'
$BackendUrl  = 'http://localhost:8001'

function Write-Head($msg) { Write-Host ''; Write-Host "==> $msg" -ForegroundColor Cyan }
function Write-Ok($msg)   { Write-Host "    $msg" -ForegroundColor Green }
function Write-Warn($msg) { Write-Host "    $msg" -ForegroundColor Yellow }

function Assert-Docker {
    try { docker version --format '{{.Server.Version}}' | Out-Null }
    catch {
        Write-Host 'Docker is not available. Start Docker Desktop and try again.' -ForegroundColor Red
        exit 1
    }
    # Prefer the v2 plugin syntax; fall back to the legacy binary if needed.
    try { docker compose version | Out-Null; $script:Compose = 'docker compose' }
    catch {
        try { docker-compose version | Out-Null; $script:Compose = 'docker-compose' }
        catch {
            Write-Host 'Docker Compose was not found.' -ForegroundColor Red
            exit 1
        }
    }
}

function Invoke-Compose {
    param([string[]]$ComposeArgs)
    if ($script:Compose -eq 'docker compose') {
        & docker compose @ComposeArgs
    } else {
        & docker-compose @ComposeArgs
    }
}

function Test-Url($url) {
    try {
        $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 3
        return $true
    } catch {
        # A reachable server that returns 4xx/5xx still means "it is up".
        if ($_.Exception.Response -ne $null) { return $true }
        return $false
    }
}

function Wait-ForStack {
    Write-Head 'Waiting for the stack to come up (first build can take a few minutes)...'
    $deadline = (Get-Date).AddMinutes(15)
    $beOk = $false; $feOk = $false
    while ((Get-Date) -lt $deadline) {
        if (-not $beOk) { $beOk = Test-Url "$BackendUrl/api/" }
        if (-not $feOk) { $feOk = Test-Url "$FrontendUrl/" }
        if ($beOk -and $feOk) { break }
        Start-Sleep -Seconds 5
    }
    Write-Host ''
    if ($beOk -and $feOk) {
        Write-Head 'Nagarik Sahayak is running.'
        Write-Ok  "App:      $FrontendUrl"
        Write-Ok  "API:      $BackendUrl"
        Write-Ok  'Sign in:  any 10-digit number, OTP 123456 (DEMO_MODE)'
        Write-Host ''
        Write-Warn 'Logs:  .\run.ps1 logs      Stop:  .\run.ps1 down'
    } else {
        Write-Warn 'The stack did not become reachable in time.'
        Write-Warn "Backend reachable: $beOk   Frontend reachable: $feOk"
        Write-Warn 'Check the logs with:  .\run.ps1 logs'
        exit 1
    }
}

Assert-Docker

switch ($Action) {
    'up' {
        Write-Head 'Building and starting the stack (no secret keys needed)...'
        Invoke-Compose @('up', '--build', '-d')
        if ($LASTEXITCODE -ne 0) { Write-Host 'Build/start failed.' -ForegroundColor Red; exit 1 }
        Wait-ForStack
    }
    'rebuild' {
        Write-Head 'Rebuilding images from scratch (no cache)...'
        Invoke-Compose @('build', '--no-cache')
        if ($LASTEXITCODE -ne 0) { Write-Host 'Rebuild failed.' -ForegroundColor Red; exit 1 }
        Invoke-Compose @('up', '-d')
        Wait-ForStack
    }
    'down' {
        Write-Head 'Stopping the stack (database volume kept)...'
        Invoke-Compose @('down')
        Write-Ok 'Stopped.'
    }
    'reset' {
        Write-Head 'Stopping the stack and deleting the database volume...'
        Invoke-Compose @('down', '-v')
        Write-Ok 'Stopped and data removed. Next "up" starts fresh.'
    }
    'logs' {
        Write-Head 'Following logs (Ctrl+C to stop)...'
        Invoke-Compose @('logs', '-f', '--tail', '80')
    }
    'status' {
        Write-Head 'Container status'
        Invoke-Compose @('ps')
        Write-Host ''
        Write-Ok "App: $FrontendUrl   API: $BackendUrl   OTP: 123456"
    }
}
