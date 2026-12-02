param([string]$PostgresBin = 'C:\Program Files\PostgreSQL\18\bin')
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$testDatabaseName = 'sentinel_test_' + [Guid]::NewGuid().ToString('N').Substring(0,12)
$databaseUrl = ((Get-Content -LiteralPath .env | Where-Object { $_ -like 'DATABASE_URL=*' }) -replace '^DATABASE_URL=', '')
$connectionUri = [Uri]($databaseUrl.Replace('postgresql+psycopg:', 'postgresql:'))
$env:PGPASSWORD = [Uri]::UnescapeDataString($connectionUri.UserInfo.Split(':',2)[1])
$databaseUser = $connectionUri.UserInfo.Split(':',2)[0]
try {
    & (Join-Path $PostgresBin 'createdb.exe') -h $connectionUri.Host -p $connectionUri.Port -U $databaseUser $testDatabaseName
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear la base temporal de pruebas.' }
    $env:TEST_DATABASE_URL = $databaseUrl -replace '/[^/]+$', "/$testDatabaseName"
    & .\.venv\Scripts\python.exe -m pytest backend/tests -q --tb=short
    $testExit = $LASTEXITCODE
} finally {
    if ($testDatabaseName -match '^sentinel_test_[a-f0-9]{12}$') {
        & (Join-Path $PostgresBin 'dropdb.exe') -h $connectionUri.Host -p $connectionUri.Port -U $databaseUser --if-exists $testDatabaseName
    }
    Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
    Remove-Item Env:TEST_DATABASE_URL -ErrorAction SilentlyContinue
}
exit $testExit
