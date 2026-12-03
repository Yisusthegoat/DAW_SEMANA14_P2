# Resultados verificados — 2026-12-03

- Docker Engine 29.10.1 y Compose 5.8.1; cinco servicios Compose saludables.
- Pruebas Django con bases PostgreSQL de prueba: 2 de Auth y 4 de catálogo aprobadas.
- Cliente HTTP real en Compose y Kubernetes: resultados en `http-compose.json` y `http-k8s.json`. Se verificó en logs de Auth el UUID de solicitud propagado desde el catálogo.
- Auth detenido: catálogo respondió 503 tras 18,14 segundos y su health devolvió 503; Auth fue restaurado y ambos health checks devolvieron 200. Véase `caida-auth.json`.
- Minikube perfil `daw14`: migraciones completas, ambos Deployments pasaron de dos a tres réplicas. Resultados de carga en `carga-k8s.json` y réplicas en `replicas-k8s.txt`.
- Ingress: login y catálogo devolvieron 200 desde dentro del clúster; acceso externo no comprobado. Port-forward local de ambos health checks devolvió 200.
- Durante el arranque de Minikube hubo esperas HTTP y reinicios de worker en Compose; tras ajustar la concurrencia de Gunicorn se repitieron las pruebas exitosamente.

No hay capturas de pantalla. La efectividad de NetworkPolicies en el CNI no se ha verificado y la prueba de carga cubre health, no todos los casos de uso.
