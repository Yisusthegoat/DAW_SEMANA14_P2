$ErrorActionPreference = 'Stop'
$existing = Get-NetTCPConnection -State Listen -LocalPort 18080 -ErrorAction SilentlyContinue
if ($existing) { throw 'El puerto 18080 ya está ocupado; cierre el proceso existente o utilice otro puerto.' }
Write-Output 'Ingress disponible mientras esta terminal permanezca abierta: http://localhost:18080'
kubectl --context daw14 -n ingress-nginx port-forward service/ingress-nginx-controller 18080:80 --address 127.0.0.1
if ($LASTEXITCODE -ne 0) { throw 'No se pudo iniciar el acceso local a Ingress.' }
