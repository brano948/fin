# Stop and remove the FinAlly container (Windows PowerShell). Idempotent.
# The finally-data volume is NOT removed, so portfolio data persists.
$ErrorActionPreference = "Stop"

$ContainerName = "finally"

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Error "docker is not installed or not on PATH."
    exit 1
}

# docker rm -f exits non-zero (and writes to stderr) when the container is absent;
# that is fine here, so don't let PS 5.1 treat it as a terminating error.
$prev = $ErrorActionPreference
$ErrorActionPreference = "Continue"
try { docker rm -f $ContainerName *> $null } finally { $ErrorActionPreference = $prev }

Write-Host "FinAlly stopped (data volume 'finally-data' preserved)."
