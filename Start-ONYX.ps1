<#
.SYNOPSIS
    Start, stop or reset the whole ONYX CTI platform on this computer with Docker.

.DESCRIPTION
    One command for Windows (PowerShell 5.1 or 7), also usable with PowerShell 7 on
    Linux and macOS. It checks Docker, creates .env with random secrets on the first
    run (including an administrator account), builds and starts PostgreSQL, the API and
    the web client, waits until each answers, and prints the addresses.

    Nothing is installed or changed outside this folder. Data stays in the Docker
    volume "db-data" until you run -Reset.

.EXAMPLE
    .\Start-ONYX.ps1             # build if needed, start, check, open the browser
    .\Start-ONYX.ps1 -Stop       # stop the containers, keep the data
    .\Start-ONYX.ps1 -Restart    # stop, then start again
    .\Start-ONYX.ps1 -Status     # show containers and health
    .\Start-ONYX.ps1 -Reset      # delete the database volume and .env, after confirmation
#>
[CmdletBinding(DefaultParameterSetName = "Start")]
param(
    [Parameter(ParameterSetName = "Stop")][switch]$Stop,
    [Parameter(ParameterSetName = "Restart")][switch]$Restart,
    [Parameter(ParameterSetName = "Status")][switch]$Status,
    [Parameter(ParameterSetName = "Reset")][switch]$Reset,
    [Parameter(ParameterSetName = "Start")][Parameter(ParameterSetName = "Restart")][switch]$NoBrowser,
    [int]$TimeoutSeconds = 300
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Continue"   # native commands are checked through $LASTEXITCODE

$Root = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Path }
Set-Location -LiteralPath $Root
$EnvFile = Join-Path $Root ".env"
$LogDir = Join-Path $Root "logs"
$null = New-Item -ItemType Directory -Force -Path $LogDir
$LogFile = Join-Path $LogDir ("start-onyx-{0}.log" -f (Get-Date -Format "yyyyMMdd-HHmmss"))
$OnWindows = [Environment]::OSVersion.Platform -eq [PlatformID]::Win32NT
# Checks go to 127.0.0.1 (Compose publishes there). People and the browser use localhost:
# the web client calls http://localhost:8000 and the API only accepts that origin (CORS).
$WebUrl = "http://127.0.0.1:8080"
$ApiUrl = "http://127.0.0.1:8000"
$WebPublic = "http://localhost:8080"
$ApiPublic = "http://localhost:8000"

function Write-Log {
    param([string]$Message, [string]$Level = "INFO")
    $line = "{0} [{1}] {2}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Level, $Message
    Add-Content -LiteralPath $LogFile -Value $line -Encoding UTF8
    $color = switch ($Level) { "ERROR" { "Red" } "WARN" { "Yellow" } "OK" { "Green" } default { "Gray" } }
    Write-Host $Message -ForegroundColor $color
}

function Stop-WithError {
    param([string]$Message)
    Write-Log $Message "ERROR"
    Write-Host "Log: $LogFile"
    exit 1
}

trap {
    Write-Log ("Unexpected error: {0}" -f $_.Exception.Message) "ERROR"
    Write-Host "Log: $LogFile"
    exit 1
}

function Invoke-Docker {
    # Runs docker with the given arguments, logs its output, returns the exit code.
    param([string[]]$Arguments, [switch]$Quiet)
    Add-Content -LiteralPath $LogFile -Value ("> docker " + ($Arguments -join " ")) -Encoding UTF8
    $output = & docker @Arguments 2>&1
    $code = $LASTEXITCODE
    foreach ($o in @($output)) {
        # A native command's stderr line arrives as an ErrorRecord: keep only its text.
        if ($o -is [System.Management.Automation.ErrorRecord]) { $text = $o.Exception.Message } else { $text = "$o" }
        Add-Content -LiteralPath $LogFile -Value $text -Encoding UTF8
        if (-not $Quiet) { Write-Host $text }
    }
    return $code
}

function New-Secret {
    # 48 random bytes, URL-safe base64 without padding (same strength as scripts/gen_env.py).
    $bytes = New-Object byte[] 48
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    return ([Convert]::ToBase64String($bytes)).TrimEnd("=").Replace("+", "-").Replace("/", "_")
}

function Read-EnvFile {
    $values = @{}
    if (Test-Path -LiteralPath $EnvFile) {
        foreach ($line in [IO.File]::ReadAllLines($EnvFile)) {
            if ($line -match '^\s*([A-Z_][A-Z0-9_]*)\s*=(.*)$') { $values[$Matches[1]] = $Matches[2].Trim() }
        }
    }
    return $values
}

function Initialize-EnvFile {
    # Creates .env once. Keeps an existing file: its database password matches the volume.
    $existing = Read-EnvFile
    if ($existing.ContainsKey("POSTGRES_PASSWORD") -and $existing["POSTGRES_PASSWORD"] -and
        $existing.ContainsKey("ONYX_JWT_SECRET") -and $existing["ONYX_JWT_SECRET"]) {
        Write-Log ".env found: keeping its secrets."
        return $null
    }
    $adminPassword = New-Secret
    $lines = @(
        "# Created by Start-ONYX.ps1 on $(Get-Date -Format 'yyyy-MM-dd HH:mm'). Never commit this file.",
        "POSTGRES_PASSWORD=$(New-Secret)",
        "ONYX_JWT_SECRET=$(New-Secret)",
        "# Local administrator. The account is created on the first start of an empty database.",
        "ONYX_ADMIN_USERNAME=onyx-admin",
        "ONYX_ADMIN_PASSWORD=$adminPassword"
    )
    # UTF-8 without a byte order mark: Docker Compose would read a BOM as part of the first key.
    [IO.File]::WriteAllText($EnvFile, (($lines -join "`n") + "`n"), (New-Object System.Text.UTF8Encoding($false)))
    if (-not $OnWindows) { & chmod 600 $EnvFile }
    Write-Log "Created .env with random secrets and a local administrator (onyx-admin)." "OK"
    return $adminPassword
}

function Test-DockerReady {
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        Stop-WithError ("Docker is not installed. Install Docker Desktop (https://www.docker.com/products/docker-desktop/), " +
            "start it once, then run this script again.")
    }
    $code = Invoke-Docker -Arguments @("info", "--format", "{{.ServerVersion}}") -Quiet
    if ($code -ne 0) {
        $desktop = Join-Path $env:ProgramFiles "Docker\Docker\Docker Desktop.exe"
        if ($env:ProgramFiles -and (Test-Path -LiteralPath $desktop)) {
            Write-Log "Docker is not running: starting Docker Desktop and waiting up to two minutes..." "WARN"
            Start-Process -FilePath $desktop | Out-Null
            $deadline = (Get-Date).AddSeconds(120)
            do {
                Start-Sleep -Seconds 5
                $code = Invoke-Docker -Arguments @("info", "--format", "{{.ServerVersion}}") -Quiet
            } while ($code -ne 0 -and (Get-Date) -lt $deadline)
        }
        if ($code -ne 0) { Stop-WithError "Docker is installed but not running. Start Docker Desktop, wait until it says it is running, then try again." }
    }
    if ((Invoke-Docker -Arguments @("compose", "version") -Quiet) -ne 0) {
        Stop-WithError "Docker Compose v2 is missing. Update Docker Desktop."
    }
    Write-Log "Docker is ready." "OK"
}

function Test-PortsFree {
    # Ports 8000 and 8080 must be free, unless our own containers already hold them.
    $ours = @(& docker compose ps --status running --services 2>$null)
    foreach ($port in 8000, 8080) {
        $listener = $null
        try {
            $listener = New-Object System.Net.Sockets.TcpListener([System.Net.IPAddress]::Loopback, $port)
            $listener.Start()
        } catch {
            if ($ours.Count -eq 0) { Stop-WithError "Port $port is used by another program. Close it, then try again." }
        } finally {
            if ($listener) { $listener.Stop() }
        }
    }
}

function Wait-Http {
    param([string]$Url, [string]$Name, [int]$Seconds)
    $deadline = (Get-Date).AddSeconds($Seconds)
    do {
        try {
            $r = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 10
            if ($r.StatusCode -eq 200) { Write-Log "$Name answers ($Url)." "OK"; return $r }
        } catch { Start-Sleep -Seconds 3 }
    } while ((Get-Date) -lt $deadline)
    Stop-WithError "$Name did not answer at $Url within $Seconds seconds. See the log and 'docker compose logs'."
}

function Show-Status {
    $null = Invoke-Docker -Arguments @("compose", "ps")
    try {
        $h = Invoke-RestMethod -Uri "$ApiUrl/api/health" -TimeoutSec 10
        Write-Log ("API {0}: status {1}, database {2}, algorithm {3}" -f $h.version, $h.status, $h.database, $h.algorithm_version) "OK"
    } catch {
        Write-Log "The API is not answering." "WARN"
    }
}

function Start-Platform {
    Test-DockerReady
    $newAdminPassword = Initialize-EnvFile
    Test-PortsFree
    Write-Log "Building and starting PostgreSQL, the API and the web client (the first build takes a few minutes)..."
    $code = Invoke-Docker -Arguments @("compose", "up", "--build", "--detach", "--wait", "--wait-timeout", "$TimeoutSeconds")
    if ($code -ne 0) { Stop-WithError "docker compose up failed (exit $code). The last lines above and the log say why." }

    $health = Wait-Http -Url "$ApiUrl/api/health" -Name "API" -Seconds 120
    $h = $health.Content | ConvertFrom-Json
    if ($h.database -ne "ok") { Stop-WithError "The API answers but its database is '$($h.database)'." }
    $null = Wait-Http -Url "$WebUrl/" -Name "Web client" -Seconds 60
    $null = Wait-Http -Url "$WebUrl/workspace/" -Name "Analyst workspace" -Seconds 30
    $inds = Invoke-RestMethod -Uri "$ApiUrl/api/indicators?limit=1" -TimeoutSec 20
    if ($inds.total -lt 1) { Stop-WithError "The API has no indicators: the demo data was not loaded." }
    Write-Log ("Demo data loaded: {0} indicators." -f $inds.total) "OK"
    $cors = Invoke-WebRequest -Uri "$ApiUrl/api/health" -Headers @{ Origin = $WebPublic } -UseBasicParsing -TimeoutSec 10
    if ("$($cors.Headers['Access-Control-Allow-Origin'])" -ne $WebPublic) {
        Stop-WithError "The API does not accept calls from $WebPublic (CORS). Check ONYX_CORS_ORIGINS in docker-compose.yml."
    }
    Write-Log "The API accepts calls from the web client ($WebPublic)." "OK"

    Write-Host ""
    Write-Host "ONYX CTI is running." -ForegroundColor Green
    Write-Host "  Web client        $WebPublic"
    Write-Host "  Analyst workspace $WebPublic/workspace/"
    Write-Host "  API documentation $ApiPublic/api/docs"
    Write-Host "  TAXII 2.1         $ApiPublic/taxii2/"
    $envValues = Read-EnvFile
    if ($envValues.ContainsKey("ONYX_ADMIN_USERNAME") -and $envValues["ONYX_ADMIN_USERNAME"]) {
        Write-Host ("  Administrator     {0} (password in .env, line ONYX_ADMIN_PASSWORD)" -f $envValues["ONYX_ADMIN_USERNAME"])
    }
    if ($newAdminPassword) {
        # Shown once on the console; never written to the log.
        Write-Host ("  Password          {0}" -f $newAdminPassword) -ForegroundColor Yellow
    }
    Write-Host "  Stop with         .\Start-ONYX.ps1 -Stop"
    Write-Host "  Log               $LogFile"
    if (-not $NoBrowser -and -not $env:CI -and $OnWindows) { Start-Process "$WebPublic/" | Out-Null }
}

function Stop-Platform {
    Test-DockerReady
    Write-Log "Stopping the containers (data is kept)..."
    if ((Invoke-Docker -Arguments @("compose", "stop")) -ne 0) { Stop-WithError "docker compose stop failed." }
    Write-Log "Stopped." "OK"
}

function Reset-Platform {
    Test-DockerReady
    Write-Host "This deletes the local database (Docker volume db-data) and .env. Analyst accounts, decisions and the audit log are lost." -ForegroundColor Yellow
    $answer = Read-Host "Type RESET to confirm"
    if ($answer -cne "RESET") { Write-Log "Reset cancelled."; return }
    if ((Invoke-Docker -Arguments @("compose", "down", "--volumes", "--remove-orphans")) -ne 0) { Stop-WithError "docker compose down failed." }
    if (Test-Path -LiteralPath $EnvFile) { Remove-Item -LiteralPath $EnvFile -Force }
    Write-Log "Reset done. Run .\Start-ONYX.ps1 to start from scratch." "OK"
}

Write-Log ("Start-ONYX.ps1 in {0} (PowerShell {1})" -f $Root, $PSVersionTable.PSVersion)
switch ($PSCmdlet.ParameterSetName) {
    "Stop" { Stop-Platform }
    "Restart" { Stop-Platform; Start-Platform }
    "Status" { Test-DockerReady; Show-Status }
    "Reset" { Reset-Platform }
    default { Start-Platform }
}
exit 0
