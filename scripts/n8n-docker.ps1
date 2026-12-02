param([switch]$ImportOnly)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)

# Import offline: a second n8n process must not share the live SQLite database.
docker compose stop n8n
if ($LASTEXITCODE -ne 0) { throw 'No se pudo detener n8n antes de configurar el flujo.' }
$automationSecret = ((Get-Content -LiteralPath '.env' | Where-Object { $_ -like 'AUTOMATION_KEY=*' }) -replace '^AUTOMATION_KEY=', '')
if ([string]::IsNullOrWhiteSpace($automationSecret)) { throw 'Falta AUTOMATION_KEY en .env.' }
$temporaryDirectory = Join-Path (Get-Location) ('.local/docker-init-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $temporaryDirectory -Force | Out-Null
$credentialPath = Join-Path $temporaryDirectory 'credentials.json'
$workflowPath = Join-Path $temporaryDirectory 'workflow.json'
try {
    $credential = @(@{ id='sentinel-automation'; name='Sentinel Automation'; type='httpHeaderAuth'; data=@{name='x-automation-key'; value=$automationSecret} })
    $credentialJson = ConvertTo-Json -InputObject $credential -Depth 8
    [IO.File]::WriteAllText($credentialPath, $credentialJson, [Text.UTF8Encoding]::new($false))
    $workflow = Get-Content -LiteralPath 'workflows/n8n/sentinel-scheduler.json' -Raw | ConvertFrom-Json
    $dispatchNode = $workflow.nodes | Where-Object { $_.id -eq 'dispatch' }
    if (-not $dispatchNode) { throw 'No se encontró el nodo de despacho del flujo.' }
    $dispatchNode.parameters.url = 'http://app:8000/api/automation/tick'
    $workflow.active = $false
    [IO.File]::WriteAllText($workflowPath, ($workflow | ConvertTo-Json -Depth 40), [Text.UTF8Encoding]::new($false))
    $mountSpec = $temporaryDirectory + ':/opt/sentinel-init:ro'
    docker compose run --rm --no-deps -T --volume $mountSpec --entrypoint sh n8n -c 'n8n import:credentials --input=/opt/sentinel-init/credentials.json && n8n import:workflow --input=/opt/sentinel-init/workflow.json && n8n publish:workflow --id=sentinel-scheduler'
    if ($LASTEXITCODE -ne 0) { throw 'Falló la importación o publicación del flujo n8n.' }
} finally {
    Remove-Item -LiteralPath $credentialPath -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $workflowPath -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $temporaryDirectory -Force -ErrorAction SilentlyContinue
    $automationSecret = $null
}
if (-not $ImportOnly) {
    docker compose --profile automation up -d --wait --wait-timeout 180 n8n
    if ($LASTEXITCODE -ne 0) { throw 'n8n no alcanzó un estado saludable; consulta docker compose logs n8n.' }
    Write-Output 'n8n Docker disponible en http://localhost:5678; flujo publicado y credencial configurada.'
}
