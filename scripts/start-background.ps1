param([switch]$SkipPostgres)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
if (-not $SkipPostgres) { & .\scripts\postgres-local.ps1 }
& .\.venv\Scripts\python.exe -m alembic upgrade head
if ($LASTEXITCODE -ne 0) { throw 'Fallaron las migraciones.' }
$projectPath = (Get-Location).Path
if (-not (Get-NetTCPConnection -LocalPort 1025 -State Listen -ErrorAction SilentlyContinue)) {
    if (-not (Test-Path -LiteralPath '.local/mailpit/mailpit.exe')) { throw 'Instala Mailpit en .local/mailpit/ o inicia docker compose up -d mailpit.' }
    $mail = Start-Process -FilePath (Join-Path $projectPath '.local/mailpit/mailpit.exe') -ArgumentList @('--listen','127.0.0.1:8025','--smtp','127.0.0.1:1025','--database','.local/mailpit.db') -WorkingDirectory $projectPath -WindowStyle Hidden -PassThru -RedirectStandardOutput '.local/mailpit.stdout.log' -RedirectStandardError '.local/mailpit.stderr.log'
    $mail.Id | Set-Content -LiteralPath .local/mailpit.pid
}
if (-not (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue)) {
    $server = Start-Process -FilePath (Join-Path $projectPath '.venv/Scripts/python.exe') -ArgumentList @('-m','uvicorn','app.main:app','--app-dir','backend','--host','127.0.0.1','--port','8000') -WorkingDirectory $projectPath -WindowStyle Hidden -PassThru -RedirectStandardOutput '.local/app.stdout.log' -RedirectStandardError '.local/app.stderr.log'
    $server.Id | Set-Content -LiteralPath .local/app.pid
}
Write-Output 'Aplicación: http://localhost:8000 · Buzón: http://localhost:8025 · Credenciales: .local/access.txt'
