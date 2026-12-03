$ErrorActionPreference = 'Stop'
$namespace = 'daw14'
$mini = Join-Path $PSScriptRoot '..\tools\minikube.exe'
kubectl --context daw14 apply -f k8s/01-config.yaml
if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el namespace' }
$vars = @{}
Get-Content .env | ForEach-Object {
    if ($_ -match '^([A-Z_]+)=(.*)$') { $vars[$matches[1]] = $matches[2] }
}
foreach ($name in @('AUTH_DB_PASSWORD','CATALOG_DB_PASSWORD','AUTH_SECRET_KEY','CATALOG_SECRET_KEY','JWT_SECRET','LAB_USERNAME','LAB_PASSWORD')) {
    if (-not $vars[$name]) { throw "Falta $name en .env" }
}
$tempDir = Join-Path $PSScriptRoot '..\secrets'
New-Item -ItemType Directory -Force -Path $tempDir | Out-Null
$authFile = Join-Path $tempDir 'auth.env'
$catalogFile = Join-Path $tempDir 'catalog.env'
try {
    @("DJANGO_SECRET_KEY=$($vars.AUTH_SECRET_KEY)", "JWT_SECRET=$($vars.JWT_SECRET)", "DB_PASSWORD=$($vars.AUTH_DB_PASSWORD)", "DATABASE_URL=postgres://authuser:$($vars.AUTH_DB_PASSWORD)@auth-db:5432/authdb", "LAB_USERNAME=$($vars.LAB_USERNAME)", "LAB_PASSWORD=$($vars.LAB_PASSWORD)") | Set-Content -Encoding ascii $authFile
    @("DJANGO_SECRET_KEY=$($vars.CATALOG_SECRET_KEY)", "JWT_SECRET=$($vars.JWT_SECRET)", "DB_PASSWORD=$($vars.CATALOG_DB_PASSWORD)", "DATABASE_URL=postgres://cataloguser:$($vars.CATALOG_DB_PASSWORD)@catalog-db:5432/catalogdb") | Set-Content -Encoding ascii $catalogFile
    kubectl --context daw14 -n $namespace create secret generic auth-secrets --from-env-file=$authFile --dry-run=client -o yaml | kubectl --context daw14 apply -f -
    if ($LASTEXITCODE -ne 0) { throw 'Error al crear auth-secrets' }
    kubectl --context daw14 -n $namespace create secret generic catalog-secrets --from-env-file=$catalogFile --dry-run=client -o yaml | kubectl --context daw14 apply -f -
    if ($LASTEXITCODE -ne 0) { throw 'Error al crear catalog-secrets' }
} finally {
    Remove-Item -LiteralPath $authFile,$catalogFile -Force -ErrorAction SilentlyContinue
}
& $mini -p daw14 image load daw_semana14_p2-auth-service:latest
if ($LASTEXITCODE -ne 0) { throw 'Error cargando imagen auth' }
& $mini -p daw14 image load daw_semana14_p2-catalog-service:latest
if ($LASTEXITCODE -ne 0) { throw 'Error cargando imagen catalog' }
kubectl --context daw14 apply -f k8s/02-data.yaml
if ($LASTEXITCODE -ne 0) { throw 'Error al aplicar datos' }
foreach ($deploy in @('auth-db','catalog-db','redis')) {
    kubectl --context daw14 -n $namespace rollout status deployment/$deploy --timeout=300s
    if ($LASTEXITCODE -ne 0) { throw "No disponible: $deploy" }
}
kubectl --context daw14 -n $namespace delete job auth-migrate catalog-migrate --ignore-not-found
kubectl --context daw14 apply -f k8s/03-jobs.yaml
if ($LASTEXITCODE -ne 0) { throw 'Error al crear jobs' }
foreach ($job in @('auth-migrate','catalog-migrate')) {
    kubectl --context daw14 -n $namespace wait --for=condition=complete job/$job --timeout=300s
    if ($LASTEXITCODE -ne 0) { throw "No completado: $job" }
}
kubectl --context daw14 apply -f k8s/04-apps.yaml
kubectl --context daw14 apply -f k8s/05-ingress.yaml
kubectl --context daw14 apply -f k8s/06-network.yaml
foreach ($deploy in @('auth-deploy','catalog-deploy')) {
    kubectl --context daw14 -n $namespace rollout status deployment/$deploy --timeout=300s
    if ($LASTEXITCODE -ne 0) { throw "No disponible: $deploy" }
}
