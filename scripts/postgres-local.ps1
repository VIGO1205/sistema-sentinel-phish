param([string]$PostgresBin = 'C:\Program Files\PostgreSQL\18\bin', [int]$Port = 55432)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
if (-not (Test-Path -LiteralPath (Join-Path $PostgresBin 'initdb.exe'))) { throw 'Indica -PostgresBin con la ruta de los binarios PostgreSQL 17 o 18.' }
$configLines = Get-Content -LiteralPath '.env'
$databaseSecret = (($configLines | Where-Object { $_ -like 'POSTGRES_PASSWORD=*' }) -replace '^POSTGRES_PASSWORD=', '')
if (-not $databaseSecret) { throw 'Ejecuta bootstrap.ps1 antes de iniciar PostgreSQL.' }
$dataPath = Join-Path (Get-Location) '.local/pgdata'
$logPath = Join-Path (Get-Location) '.local/postgres.log'
if (-not (Test-Path -LiteralPath (Join-Path $dataPath 'PG_VERSION'))) {
    $passwordPath = Join-Path (Get-Location) '.local/pg-init-password'
    [IO.File]::WriteAllText($passwordPath, $databaseSecret, [Text.UTF8Encoding]::new($false))
    try { & (Join-Path $PostgresBin 'initdb.exe') -D $dataPath -U sentinel --auth=scram-sha-256 --encoding=UTF8 --locale=C --pwfile=$passwordPath; if ($LASTEXITCODE -ne 0) { throw 'Falló initdb' } }
    finally { Remove-Item -LiteralPath $passwordPath -ErrorAction SilentlyContinue }
}
& (Join-Path $PostgresBin 'pg_ctl.exe') -D $dataPath status
if ($LASTEXITCODE -ne 0) {
    & (Join-Path $PostgresBin 'pg_ctl.exe') -D $dataPath -l $logPath -o "-p $Port -h 127.0.0.1" -w start
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo iniciar PostgreSQL. Revisa .local/postgres.log' }
}
$env:PGPASSWORD = $databaseSecret
try {
    $exists = & (Join-Path $PostgresBin 'psql.exe') -h 127.0.0.1 -p $Port -U sentinel -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='sentinel'"
    if ($exists -ne '1') { & (Join-Path $PostgresBin 'createdb.exe') -h 127.0.0.1 -p $Port -U sentinel sentinel; if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear la base sentinel' } }
} finally { Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue }
$updatedConfig = ($configLines | ForEach-Object { if ($_ -like 'DATABASE_URL=*') { "DATABASE_URL=postgresql+psycopg://sentinel:$databaseSecret@127.0.0.1:$Port/sentinel" } else { $_ } }) -join "`n"
[IO.File]::WriteAllText((Join-Path (Get-Location) '.env'), $updatedConfig, [Text.UTF8Encoding]::new($false))
Write-Output "PostgreSQL del proyecto disponible en 127.0.0.1:$Port."
