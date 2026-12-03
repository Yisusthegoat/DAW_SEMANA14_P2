# Estado final — 3 de diciembre de 2026

Resultados observados en este equipo; no se infiere que una prueba limitada garantice comportamiento bajo toda carga. Las capturas son una actividad manual pendiente.

| Requisito | Archivo | Comando de verificación | Resultado real | Estado |
|---|---|---|---|---|
| Docker sin venv local | `*/Dockerfile`, `.gitignore` | `Test-Path auth-service/venv; Test-Path catalog-service/venv` | Ambos `False`; dependencias instaladas en imágenes | COMPLETADO |
| Aislamiento y DB por servicio (20 %) | `docker-compose.yml`, `k8s/02-data.yaml` | `docker compose ps`; `kubectl --context daw14 -n daw14 get pvc,svc` | Dos PostgreSQL separados y PVC vinculados; 20 productos | COMPLETADO |
| Dockerfiles y Compose (25 %) | `*/Dockerfile`, `docker-compose.yml` | `docker compose up -d --build`; `docker compose ps` | Imágenes construidas; cinco contenedores healthy, sin puertos de DB publicados | COMPLETADO |
| Manifiestos y rollout (25 %) | `k8s/`, `scripts/deploy-k8s.ps1` | `kubectl --context daw14 -n daw14 get pods,deploy,svc,ingress` | Jobs completados; ambos Deployments 3/3; Ingress interno responde | COMPLETADO |
| Ingress externo | `k8s/05-ingress.yaml` | `.\tools\minikube.exe -p daw14 tunnel` | No probado externamente; rutas probadas desde el clúster | PENDIENTE |
| NetworkPolicies efectivas | `k8s/06-network.yaml` | `kubectl --context daw14 -n daw14 get networkpolicy` | Objetos aplicados; aplicación efectiva por CNI bridge no verificada | PENDIENTE |
| JWT y comunicación (20 %) | `*/views.py`, `*/middleware.py` | `.\scripts\test-compose.ps1` | Login real, verificación HTTP y UUID propagado a logs de Auth | COMPLETADO |
| HTTP y caída | `tests/client.py`, `scripts/test-compose.ps1` | `.\scripts\test-compose.ps1` | 200, 201, 204, 400, 401, 403, 404, 429 y 503; Auth restaurado; health 200 | COMPLETADO |
| Tests Django | `*/tests.py` | `docker compose exec -T auth-service python manage.py test usuarios --noinput`; equivalente catálogo | 2 pruebas Auth y 4 catálogo superadas con PostgreSQL de prueba | COMPLETADO |
| Health, métricas y escalado (20 %) | `*/middleware.py`, `*/views.py`, `k8s/`, `scripts/scale-test.ps1` | `.\scripts\scale-test.ps1` | 2→3 réplicas, 116/116 respuestas health correctas; media 17,22 ms, máximo 142,37 ms | COMPLETADO |
| Cliente y Postman | `tests/client.py`, `tests/DAW_Semana14.postman_collection.json` | `.\scripts\test-compose.ps1`; importar colección | Cliente ejecutado en Docker y Kubernetes; JSON de colección válido, importación gráfica no realizada | COMPLETADO |
| Documentación (15 %) | `README.md`, `GUIA_EVIDENCIAS.md` | Inspección y comandos de guía | Arquitectura, decisiones, preguntas y pasos de captura escritos | COMPLETADO |
| Capturas y entrega | `GUIA_EVIDENCIAS.md` | Seguir la guía | No generadas; usuario debe capturarlas y entregar | PENDIENTE |

Detalles: el test de caída final observó 503 tras 18,14 s, seguido de recuperación verificada. Durante la descarga y arranque de Minikube se observaron tiempos de espera transitorios en Compose; se ajustó Gunicorn a cuatro hilos y las pruebas posteriores pasaron. El cliente de carga usa `/health/`, no operaciones de catálogo, y no demuestra cero interrupciones en toda circunstancia. Métricas son por proceso y el throttling de DRF con Redis es aproximado bajo concurrencia. Ingress externo, aplicación efectiva de NetworkPolicy, TLS y endurecimiento para producción no están verificados. Los port-forward son procesos temporales y pueden terminar cuando se reemplazan pods.
