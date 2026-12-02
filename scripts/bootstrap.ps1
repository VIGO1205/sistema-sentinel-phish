param([switch]$SQLite)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
New-Item -ItemType Directory -Force -Path '.local' | Out-Null
if (-not (Test-Path -LiteralPath '.env')) {
    $password = 'S!' + [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(16))
    $automationSecret = [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
    $databaseSecret = [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(16))
    $databaseUrl = if ($SQLite) { 'sqlite:///./.local/sentinel.db' } else { "postgresql+psycopg://sentinel:$databaseSecret@localhost:55432/sentinel" }
    $envText = Get-Content -LiteralPath '.env.example' -Raw
    $envText = $envText.Replace('postgresql+psycopg://sentinel:CHANGE_ME@localhost:55432/sentinel', $databaseUrl).Replace('POSTGRES_PASSWORD=CHANGE_ME', "POSTGRES_PASSWORD=$databaseSecret").Replace('ADMIN_PASSWORD=GENERATE_AT_LEAST_12_CHARACTERS', "ADMIN_PASSWORD=$password").Replace('AUTOMATION_KEY=GENERATE_RANDOM_SECRET', "AUTOMATION_KEY=$automationSecret")
    [IO.File]::WriteAllText((Join-Path (Get-Location) '.env'), $envText, [Text.UTF8Encoding]::new($false))
    [IO.File]::WriteAllText((Join-Path (Get-Location) '.local/access.txt'), "URL: http://localhost:8000`nUsuario: admin@sentinel.test`nContraseña: $password`nBuzón local: http://localhost:8025`n", [Text.UTF8Encoding]::new($false))
    Write-Output 'Configuración creada. Credenciales en .local/access.txt (excluidas de Git).'
} else { Write-Output 'Se conserva la configuración .env existente.' }
