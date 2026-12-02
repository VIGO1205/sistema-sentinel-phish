param([string]$PostgresBin = 'C:\Program Files\PostgreSQL\18\bin')
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$projectPath = (Get-Location).Path
foreach ($serviceName in @('app','n8n','mailpit')) {
    $pidFile = Join-Path $projectPath ".local/$serviceName.pid"
    if (-not (Test-Path -LiteralPath $pidFile)) { continue }
    $servicePid = [int](Get-Content -LiteralPath $pidFile)
    $processInfo = Get-CimInstance Win32_Process -Filter "ProcessId=$servicePid" -ErrorAction SilentlyContinue
    if (-not $processInfo) { continue }
    if ($processInfo.CommandLine -and $processInfo.CommandLine.Contains($projectPath)) {
        Stop-Process -Id $servicePid
        Write-Output "Servicio detenido: $serviceName"
    } else { Write-Warning "El PID registrado de $serviceName cambió; se conserva el proceso." }
}
$dataPath = Join-Path $projectPath '.local/pgdata'
if (Test-Path -LiteralPath (Join-Path $dataPath 'PG_VERSION')) {
    & (Join-Path $PostgresBin 'pg_ctl.exe') -D $dataPath status
    if ($LASTEXITCODE -eq 0) { & (Join-Path $PostgresBin 'pg_ctl.exe') -D $dataPath -m fast -w stop }
}
