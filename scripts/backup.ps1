param([string]$OutputDirectory = '.local/backups', [switch]$Docker, [string]$PostgresBin = 'C:\Program Files\PostgreSQL\18\bin')
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$destination = Join-Path (Resolve-Path -LiteralPath $OutputDirectory) "sentinel-$stamp.dump"
if ($Docker) {
    docker compose exec -T postgres pg_dump -U sentinel -d sentinel -Fc -f /tmp/sentinel.dump
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo generar el respaldo' }
    docker compose cp postgres:/tmp/sentinel.dump $destination
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo copiar el respaldo' }
} else {
    $databaseUrl = ((Get-Content -LiteralPath .env | Where-Object { $_ -like 'DATABASE_URL=*' }) -replace '^DATABASE_URL=', '')
    $connectionUri = [Uri]($databaseUrl.Replace('postgresql+psycopg:', 'postgresql:'))
    $env:PGPASSWORD = [Uri]::UnescapeDataString($connectionUri.UserInfo.Split(':',2)[1])
    try {
        & (Join-Path $PostgresBin 'pg_dump.exe') -h $connectionUri.Host -p $connectionUri.Port -U $connectionUri.UserInfo.Split(':',2)[0] -d $connectionUri.AbsolutePath.TrimStart('/') -Fc -f $destination
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo generar el respaldo' }
    } finally { Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue }
}
Write-Output "Respaldo creado: $destination"
