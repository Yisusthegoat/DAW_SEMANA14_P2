$ErrorActionPreference = 'Stop'
$mount = "${PWD}/tests:/tests:ro"
docker compose run --rm --no-deps --env-from-file .env -v $mount catalog-service python /tests/client.py | Tee-Object -FilePath evidencias/http-compose.json
if ($LASTEXITCODE -ne 0) { throw 'Falló la prueba HTTP' }
try {
    docker compose stop auth-service
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo detener auth-service' }
    docker compose run --rm --no-deps --env-from-file .env -v $mount catalog-service python /tests/client.py --dependency-down | Tee-Object -FilePath evidencias/caida-auth.json
    if ($LASTEXITCODE -ne 0) { throw 'Falló la prueba de dependencia' }
} finally {
    docker compose start auth-service
}
if ($LASTEXITCODE -ne 0) { throw 'No se pudo restaurar auth-service' }
$healthy = $false
for ($attempt = 0; $attempt -lt 30; $attempt++) {
    try {
        $auth = Invoke-WebRequest -Uri http://localhost:8001/health/ -TimeoutSec 3 -UseBasicParsing
        $catalog = Invoke-WebRequest -Uri http://localhost:8002/health/ -TimeoutSec 5 -UseBasicParsing
        if ($auth.StatusCode -eq 200 -and $catalog.StatusCode -eq 200) { $healthy = $true; break }
    } catch { }
    Start-Sleep -Seconds 2
}
if (-not $healthy) { throw 'Los servicios no recuperaron salud dentro del plazo' }
Write-Output 'Recuperación verificada: ambos health checks responden 200.'
