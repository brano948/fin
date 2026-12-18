# Start FinAlly in Podman (Windows PowerShell). Idempotent: safe to run repeatedly.
#
# Usage: .\scripts\start_windows.ps1 [-Build | --build] [-NoOpen | --no-open]
#   -Build    force a rebuild of the image
#   -NoOpen   do not open the browser
param(
    [switch]$Build,
    [switch]$NoOpen,
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Rest
)

$ErrorActionPreference = "Stop"

$ContainerName = "finally"
$ImageName = "finally"
$VolumeName = "finally-data"
$Port = 8000
$Url = "http://localhost:$Port"

# Accept the same long flags as the bash script.
foreach ($arg in $Rest) {
    switch ($arg) {
        "--build"   { $Build = $true }
        "--no-open" { $NoOpen = $true }
        default     { Write-Error "Unknown option: $arg"; exit 2 }
    }
}

Set-Location (Join-Path $PSScriptRoot "..")

# Run a native command, tolerating non-zero exit codes and stderr output
# (with ErrorActionPreference=Stop, PS 5.1 turns native stderr into an exception).
function Invoke-Quiet {
    param([scriptblock]$Command)
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try { & $Command *> $null } finally { $ErrorActionPreference = $prev }
    return $LASTEXITCODE
}

if (-not (Get-Command podman -ErrorAction SilentlyContinue)) {
    Write-Error "podman is not installed or not on PATH."
    exit 1
}

# Claude credentials are read from ~/.claude/settings.json (mounted read-only below).
$SettingsPath = Join-Path $HOME ".claude\settings.json"
if (-not (Test-Path $SettingsPath)) {
    Write-Warning "$SettingsPath not found; LLM chat will not work (set LLM_MOCK=true to use mock replies)."
}

# --env-file requires the file to exist; seed it from the template on first run.
if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example."
}

# Build if the image doesn't exist or -Build was passed
$needsBuild = $Build.IsPresent
if (-not $needsBuild) {
    $code = Invoke-Quiet { podman image inspect $ImageName }
    if ($code -ne 0) { $needsBuild = $true }
}

if ($needsBuild) {
    Write-Host "Building image..."
    podman build -t $ImageName .
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

# Remove any existing container (idempotent); the data volume is untouched.
Invoke-Quiet { podman rm -f $ContainerName } | Out-Null

podman run -d `
    --name $ContainerName `
    -p "${Port}:8000" `
    -v "${VolumeName}:/app/db" `
    --env-file .env `
    -v "${SettingsPath}:/root/.claude/settings.json:ro" `
    $ImageName | Out-Null
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "FinAlly running at $Url"

if (-not $NoOpen) {
    Start-Process $Url
}
