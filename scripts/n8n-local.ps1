param([switch]$ImportOnly, [switch]$Publish, [switch]$Execute)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$projectPath = (Get-Location).Path
$env:N8N_USER_FOLDER = Join-Path $projectPath '.local/n8n-data'
$env:N8N_LISTEN_ADDRESS = '127.0.0.1'
$env:N8N_PORT = '5678'
$env:N8N_SECURE_COOKIE = 'false'
$env:GENERIC_TIMEZONE = 'America/Lima'
$env:TZ = 'America/Lima'
$env:N8N_DIAGNOSTICS_ENABLED = 'false'
$env:N8N_VERSION_NOTIFICATIONS_ENABLED = 'false'
$env:N8N_PERSONALIZATION_ENABLED = 'false'
$env:N8N_RUNNERS_ENABLED = 'false'
$env:N8N_PYTHON_ENABLED = 'false'
$env:N8N_BLOCK_ENV_ACCESS_IN_NODE = 'true'
$env:N8N_ENCRYPTION_KEY = ((Get-Content -LiteralPath .env | Where-Object { $_ -like 'AUTOMATION_KEY=*' }) -replace '^AUTOMATION_KEY=', '')
$n8nScript = Join-Path $projectPath '.local/n8n/node_modules/n8n/bin/n8n'
if (-not (Test-Path -LiteralPath $n8nScript)) { throw 'Instala n8n con npm install n8n@2.46.6 --prefix .local/n8n' }
$importMarker = Join-Path $projectPath '.local/n8n-imported'
if ($ImportOnly -or -not (Test-Path -LiteralPath $importMarker)) {
    $credentialPath = Join-Path $projectPath '.local/n8n-credentials.json'
    @(@{id='sentinel-automation';name='Sentinel Automation';type='httpHeaderAuth';data=@{name='x-automation-key';value=$env:N8N_ENCRYPTION_KEY}}) | ConvertTo-Json -Depth 5 -AsArray | Set-Content -LiteralPath $credentialPath -Encoding utf8
    try {
        & node $n8nScript import:credentials --input=$credentialPath
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo importar la credencial de automatización.' }
        & node $n8nScript import:workflow --input=workflows/n8n/sentinel-scheduler.json
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo importar el flujo.' }
        'imported' | Set-Content -LiteralPath $importMarker
    } finally { Remove-Item -LiteralPath $credentialPath -ErrorAction SilentlyContinue }
}
if ($Publish) {
    & node $n8nScript publish:workflow --id=sentinel-scheduler
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo publicar el flujo.' }
}
if ($Execute) {
    & node $n8nScript execute --id=sentinel-scheduler *> .local/n8n-execution.log
    if ($LASTEXITCODE -ne 0) { throw 'Falló la ejecución del flujo. Revisa .local/n8n-execution.log' }
    Write-Output 'Ejecución n8n completada. Evidencia en .local/n8n-execution.log'
}
if (-not $ImportOnly) {
    if (Get-NetTCPConnection -LocalPort 5678 -State Listen -ErrorAction SilentlyContinue) { Write-Output 'n8n ya está escuchando en el puerto 5678.'; exit 0 }
    $server = Start-Process -FilePath (Get-Command node).Source -ArgumentList @('"'+$n8nScript+'"','start') -WorkingDirectory $projectPath -WindowStyle Hidden -PassThru -RedirectStandardOutput '.local/n8n.stdout.log' -RedirectStandardError '.local/n8n.stderr.log'
    $server.Id | Set-Content -LiteralPath .local/n8n.pid
    Write-Output 'n8n disponible en http://localhost:5678. Revisa el estado del flujo en el editor.'
}
