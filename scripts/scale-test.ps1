$ErrorActionPreference = 'Stop'
kubectl --context daw14 -n daw14 delete job load-test --ignore-not-found
kubectl --context daw14 apply -f k8s/07-load-job.yaml
if ($LASTEXITCODE -ne 0) { throw 'No se pudo iniciar la carga' }
kubectl --context daw14 -n daw14 wait --for=condition=ready pod -l job-name=load-test --timeout=180s
if ($LASTEXITCODE -ne 0) { throw 'Pod de carga no disponible' }
kubectl --context daw14 -n daw14 scale deployment auth-deploy --replicas=3
if ($LASTEXITCODE -ne 0) { throw 'Falló el escalado auth' }
kubectl --context daw14 -n daw14 scale deployment catalog-deploy --replicas=3
if ($LASTEXITCODE -ne 0) { throw 'Falló el escalado catálogo' }
foreach ($deploy in @('auth-deploy','catalog-deploy')) {
    kubectl --context daw14 -n daw14 rollout status deployment/$deploy --timeout=180s
    if ($LASTEXITCODE -ne 0) { throw "Rollout falló: $deploy" }
}
kubectl --context daw14 -n daw14 wait --for=condition=complete job/load-test --timeout=120s
if ($LASTEXITCODE -ne 0) { throw 'Falló la carga' }
kubectl --context daw14 -n daw14 logs job/load-test | Tee-Object -FilePath evidencias/carga-k8s.json
kubectl --context daw14 -n daw14 get deployments auth-deploy catalog-deploy | Tee-Object -FilePath evidencias/replicas-k8s.txt
