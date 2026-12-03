# DAW_SEMANA14_GRUPAL

Práctica de la Semana 14 de Desarrollo de Aplicaciones Web (IS093A). Dos servicios Django aislados muestran autenticación, catálogo, comunicación HTTP, contenedores, observabilidad y despliegue en Kubernetes. Es una configuración de laboratorio, no una instalación endurecida para producción.

## Arquitectura

```mermaid
flowchart LR
  Cliente -->|8001 / 8002| Compose
  Cliente -->|Ingress o port-forward| Ingress
  Ingress --> Auth
  Ingress --> Catalogo
  Compose --> Auth
  Compose --> Catalogo
  Catalogo -->|GET verify, JWT, X-Request-ID| Auth
  Auth --> AuthDB[(PostgreSQL Auth)]
  Catalogo --> CatalogDB[(PostgreSQL Catálogo)]
  Catalogo --> Redis[(Redis throttling)]
```

Cada servicio posee su proyecto, migraciones, Dockerfile, configuración y base de datos. No hay consultas cruzadas ni código compartido. Se usan Python 3.12, Django 5.2 LTS, DRF, PostgreSQL 15, PyJWT, Requests, Redis, Gunicorn, Docker Compose y Kubernetes/Minikube. Las imágenes son multi-stage, usan Python slim y ejecutan Django como UID 10001. Los ejecutables y dependencias se instalan en la imagen, sin entornos virtuales locales.

```text
auth-service/     Auth, usuarios, migraciones Django, Dockerfile y requirements
catalog-service/  Productos, migración propia, cliente HTTP y Dockerfile
k8s/              Namespace, configuración, datos, jobs, apps, Ingress y políticas
scripts/          Despliegue y pruebas PowerShell
tests/            Cliente HTTP, prueba Ingress y colección Postman
evidencias/       Resultados reales sin tokens ni contraseñas
```

## Configuración y Compose

Requisitos: Docker Desktop con Linux containers y Compose; PowerShell. Los puertos 8001 y 8002 deben estar libres. Copie `.env.example` a `.env` si no existe, y sustituya todos los valores de ejemplo por secretos aleatorios diferentes. En esta instalación `.env` ya contiene credenciales generadas; `LAB_USERNAME` y `LAB_PASSWORD` identifican al superusuario de laboratorio. No publique `.env`. Las contraseñas de PostgreSQL se establecen al crear los volúmenes: cambiarlas luego exige una migración de credenciales, no solo editar `.env`.

```powershell
docker info
docker compose config --quiet
docker compose up -d --build
docker compose ps
docker compose exec -T auth-service python manage.py test usuarios --noinput
docker compose exec -T catalog-service python manage.py test productos --noinput
.\scripts\test-compose.ps1
```

El último script prueba HTTP, detiene solo el Auth de este proyecto y lo restaura en `finally`; deja evidencias sin secretos. Espere a que expire la ventana de throttling antes de repetirlo. Las migraciones y los datos iniciales se aplican de forma idempotente al iniciar Compose. El usuario existente no se sobrescribe si se cambia `LAB_PASSWORD`; ajuste la contraseña con un comando Django explícito si fuera necesario. Los volúmenes son persistentes y las bases no se publican al anfitrión.

URLs: Auth `http://localhost:8001`, catálogo `http://localhost:8002`; `/admin/`, `/health/`, `/live/` y `/metrics/` en cada servicio. `http://localhost:8002/api/productos/` exige `Authorization: Bearer <JWT>`. La interfaz navegable DRF requiere proporcionar ese encabezado para la API protegida. La colección [Postman](tests/DAW_Semana14.postman_collection.json) permite configurar la contraseña localmente; no guarde ni comparta el token.

## Comunicación y API

| Origen → destino | Método y ruta | Cabeceras | Plazo y reintentos |
|---|---|---|---|
| Cliente → Auth | POST `/api/auth/login/`; GET `/api/auth/verify/` | JSON de credenciales; Bearer para verify | JWT HS256 con `sub`, `iss`, `aud`, `scope`, `iat`, `exp` |
| Cliente → catálogo | GET/POST `/api/productos/`; GET/PUT/PATCH/DELETE `/api/productos/{id}/` | Bearer y `X-Request-ID` opcional | Lectura requiere `catalog:read`; escritura `catalog:write` |
| Catálogo → Auth | GET `/api/auth/verify/` | Authorization y `X-Request-ID` | 3 s por intento, hasta 3 reintentos adicionales con backoff 0,5 para errores de conexión y 500/502/503/504; solo GET |
| Catálogo → Auth | GET `/health/` | Sin credenciales | 3 s, sin reintentos |

El catálogo valida localmente firma y claims y consulta Auth antes de autorizar cada operación. Un usuario activo de Django recibe permisos de escritura si es staff. JWT vencido o ausente produce 401; falta de scope 403; datos inválidos 400; límite 429; dependencia inaccesible 503. La búsqueda usa `?search=...`, filtro `?categoria=...` y paginación de 10 elementos. El ID es UUID generado si no se recibe un UUID válido; se añade a respuesta y logs JSON de ambos servicios. Los logs no incluyen contraseñas ni tokens.

Redis comparte el estado de throttling entre réplicas (60 solicitudes/minuto por usuario o IP). DRF usa operaciones de caché no atómicas y es un límite aproximado bajo alta concurrencia; no es una defensa completa contra abuso. La verificación remota por solicitud crea dependencia síncrona y añade latencia. Los secretos HS256 son compartidos entre servicios, de modo que cualquier servicio con la clave puede firmar tokens. No hay TLS, revocación inmediata por cambio de permisos, rotación de secretos ni endurecimiento para producción. El Admin es público en la red local y debe protegerse en un entorno real.

## Kubernetes

Se descargó el ejecutable oficial en `tools/minikube.exe`, que está excluido de Git. Para instalarlo en otra copia del proyecto ejecute `.\scripts\install-minikube.ps1`; véase también [la guía oficial de Minikube](https://minikube.sigs.k8s.io/docs/start/). No requiere Winget. Con 8 CPU y 13,81 GiB disponibles, se creó un perfil dedicado con 4 CPU y 6144 MiB:

```powershell
.\tools\minikube.exe start -p daw14 --driver=docker --cpus=4 --memory=6144 --container-runtime=docker
.\tools\minikube.exe -p daw14 addons enable ingress
docker compose build
.\scripts\deploy-k8s.ps1
kubectl --context daw14 -n daw14 get pods,svc,ingress,deploy,pvc
.\scripts\scale-test.ps1
```

El script crea Secrets a partir de `.env` mediante archivos temporales excluidos y los elimina; Kubernetes Secrets son base64 y necesitan RBAC y cifrado adicional en producción. Carga las imágenes, espera las bases, ejecuta jobs de migración y aplica las apps, Ingress y NetworkPolicies. Los manifiestos tienen dos réplicas iniciales, rolling update, límites, non-root, readiness `/health/`, liveness `/live/` y salida ordenada. Las políticas restringen acceso a bases y Redis; el CNI bridge predeterminado de Minikube puede no aplicar NetworkPolicy: la efectividad no fue comprobada. Cambios en imágenes con el mismo tag requieren volver a cargarlas y reiniciar los Deployments; para un despliegue reproducible use tags inmutables.

Para acceso local sin túnel, en terminales separadas:

```powershell
kubectl --context daw14 -n daw14 port-forward service/auth-service 18001:8000
kubectl --context daw14 -n daw14 port-forward service/catalog-service 18002:8000
```

Durante esta ejecución ambos `/health/` respondieron 200 mediante esos puertos. El Ingress enruta `/api/auth` y `/api/productos`; se verificó desde dentro del clúster. El acceso externo por Ingress no se comprobó; en Windows puede requerir `minikube -p daw14 tunnel` y una terminal abierta. No confundir esa prueba interna con acceso externo.

Para acceder al controlador Ingress desde el propio equipo sin configurar un túnel administrativo, ejecute `.\scripts\ingress-local.ps1` y mantenga abierta esa terminal. Las rutas quedan disponibles en `http://localhost:18080/api/auth/login/` y `http://localhost:18080/api/productos/`. Este acceso usa `kubectl port-forward` al controlador; no equivale a exponer Ingress a otros equipos.

## Salud, métricas y resultados

`/live/` comprueba el proceso; `/health/` consulta la base propia y, en catálogo, Auth y Redis. `/metrics/` entrega conteos de solicitudes, respuestas inferiores a 400, errores HTTP y duración acumulada. Se acumulan en memoria por proceso, se reinician con este y no se agregan automáticamente entre pods. Para vigilancia real se requiere recolección y agregación externas.

En esta ejecución: Compose construyó ambas imágenes y sus cinco contenedores llegaron a healthy; 20 productos fueron generados. Los tests Django pasaron (2 Auth y 4 catálogo); el cliente real comprobó 200, 201, 204, 400, 401, 403, 404 y 429, además de propagación de request ID. Con Auth detenido, catálogo devolvió 503 y se restauró Auth. Kubernetes ejecutó migraciones, alcanzó 2/2 y luego 3/3 réplicas por servicio. En una carga de 60 s contra `/health/` durante el escalado se registraron 116 respuestas correctas, 0 fallidas, media 17,22 ms y máximo 142,37 ms. Esta muestra limitada no demuestra ausencia universal de downtime. Consulte [ESTADO_FINAL.md](ESTADO_FINAL.md) y `evidencias/` para el estado actualizado.

## Reflexión

Un monolito es razonable para un dominio y equipo pequeños cuando la simplicidad operativa importa más que el despliegue o escalado independiente. Los microservicios añaden fallas de red, observabilidad y coordinación. Sin readiness, el Service puede enviar tráfico a una réplica aún incapaz de responder; liveness no sustituye readiness. Kubernetes reduce interrupciones con varias réplicas, readiness, rolling updates y capacidad suficiente, pero no garantiza cero errores ante cualquier falla.

Una transacción garantiza consistencia dentro de una base de datos; la consistencia eventual permite que copias de datos entre servicios converjan más tarde. Aquí cada servicio es dueño de su base y se consulta Auth por API; no se implementa una transacción distribuida ni un mecanismo de eventos de consistencia eventual.

## Capturas

Use [GUIA_EVIDENCIAS.md](GUIA_EVIDENCIAS.md) para obtenerlas manualmente. No hay capturas generadas por el proyecto.
