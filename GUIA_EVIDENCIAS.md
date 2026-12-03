# Guía para capturas de la práctica

No se generan capturas automáticamente. Oculte valores de `.env`, contraseñas, tokens completos y Secrets. Ejecute los comandos desde la raíz del proyecto en PowerShell. Mantenga Docker Desktop abierto y el perfil `daw14` iniciado.

## Fase 1: entorno y arquitectura

1. Ejecute `docker info`, `docker compose version`, `kubectl version --client` y `.\tools\minikube.exe version`. Capture versiones y estado de Docker, sin información privada de la máquina.
2. En VS Code abra `auth-service/`, `catalog-service/`, `docker-compose.yml` y `k8s/`. Capture el árbol que muestra servicios y migraciones independientes.
3. Ejecute `docker compose config --services` y `docker compose ps`; capture los cinco servicios y sus estados. Las credenciales no aparecen en estos comandos. Evite capturar `docker compose config` completo porque expone variables.

## Fases 2–5: APIs y comunicación

1. Ejecute los tests `docker compose exec -T auth-service python manage.py test usuarios --noinput` y `docker compose exec -T catalog-service python manage.py test productos --noinput`; capture los resultados.
2. Importe `tests/DAW_Semana14.postman_collection.json`, escriba el usuario y contraseña de `.env` en las variables locales, ejecute Login y capture solo código 200 y campos no sensibles, ocultando el token y contraseña. Ejecute Listar productos y capture su respuesta paginada; pruebe Crear, Actualizar y Eliminar.
3. Ejecute `.\scripts\test-compose.ps1`. Capture las respuestas 401, 403, 429 y 503 y el mensaje de recuperación. El script detiene y restaura únicamente Auth de este proyecto. Consulte también `evidencias/http-compose.json` y `evidencias/caida-auth.json`.
4. Ejecute `docker compose logs --tail 30 auth-service` y `docker compose logs --tail 30 catalog-service`; capture un UUID `request_id` coincidente en una solicitud y su verificación. No capture encabezados o tokens.

## Fase 6: Docker

1. Ejecute `docker compose ps` y capture estados saludables y los puertos 8001/8002.
2. Abra `http://localhost:8001/admin/` y `http://localhost:8002/admin/`; capture las páginas de acceso o administración sin revelar credenciales. Abra `/health/`, `/live/` y `/metrics/` en ambos puertos y capture respuestas.
3. Abra `http://localhost:8002/api/productos/` con un cliente que permita enviar `Authorization: Bearer <token>` y capture la respuesta, sin mostrar el encabezado secreto.

## Fases 7–8: Kubernetes y escalado

1. Ejecute `.\tools\minikube.exe -p daw14 status`, `kubectl --context daw14 get nodes` y `kubectl --context daw14 -n daw14 get pods,svc,ingress,deploy,pvc`; capture el estado de recursos. No ejecute `kubectl get secret -o yaml` en capturas.
2. Ejecute `.\scripts\scale-test.ps1`; capture el escalado a tres réplicas, los resultados de carga y `kubectl --context daw14 -n daw14 get deployments`. La carga consulta health; no prueba todo el tráfico de la aplicación. Si ya hay tres réplicas, primero reduzca ambos Deployments a dos y espere su rollout antes de repetir la demostración.
3. En dos terminales ejecute `kubectl --context daw14 -n daw14 port-forward service/auth-service 18001:8000` y `kubectl --context daw14 -n daw14 port-forward service/catalog-service 18002:8000`. Abra `http://localhost:18001/health/` y `http://localhost:18002/health/`; capture respuestas. Estos port-forward requieren terminales activas y no demuestran acceso externo por Ingress.
4. Para evidenciar Ingress dentro del clúster ejecute `Get-Content -Raw tests\ingress.py | kubectl --context daw14 -n daw14 exec -i deployment/auth-deploy -- python -` y capture `login: 200` y `catalog: 200`. Espere al menos un minuto después de probar el throttling. Para acceso externo puede requerirse `.\tools\minikube.exe -p daw14 tunnel` y una terminal mantenida abierta; pruébelo antes de afirmar que funciona.
5. Para acceder localmente a las rutas a través del controlador Ingress, ejecute `.\scripts\ingress-local.ps1` en una terminal y manténgala abierta. Use `http://localhost:18080/api/auth/login/` y `http://localhost:18080/api/productos/` desde Postman; este port-forward solo expone el controlador al propio equipo.

## Fases 9–12: resultados y entrega

1. Capture `evidencias/http-compose.json`, `evidencias/caida-auth.json`, `evidencias/http-k8s.json`, `evidencias/carga-k8s.json` y `evidencias/replicas-k8s.txt` si están presentes y contienen resultados de la ejecución actual.
2. Revise `README.md` y `ESTADO_FINAL.md`, complete los nombres de integrantes y prepare el enlace o ZIP de entrega. Ejecute `git status --short` y compruebe que `.env`, entornos virtuales, archivos de Secrets y tokens no aparecen entre los archivos a versionar. No suba credenciales ni tokens a GitHub.
