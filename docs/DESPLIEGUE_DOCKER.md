# Despliegue Docker de Sentinel

Despliegue local realizado el **18 de noviembre de 2026**, zona America/Lima. Docker Desktop 4.69.0, motor Linux 29.4.0 y Docker Compose 5.1.1.

## Servicios

| Servicio | Implementación | Dirección local |
| --- | --- | --- |
| Aplicación | Imagen propia multietapa: React compilado y FastAPI/Python 3.12 | http://localhost:8000 |
| API | OpenAPI servido por FastAPI | http://localhost:8000/docs |
| PostgreSQL | `postgres:16-alpine`, versión observada 16.16 | 127.0.0.1:55432 |
| Correo de prueba | `axllent/mailpit:v1.33.0` | http://localhost:8025; SMTP 1025 |
| Automatización | `docker.n8n.io/n8nio/n8n:2.46.6` | http://localhost:5678 |

Los puertos se publican en loopback. El contenedor de la aplicación se conecta a `postgres:5432` y `mailpit:1025`; n8n usa `http://app:8000/api/automation/tick`. LangFlow es opcional y no se necesita para el generador local por reglas.

El laboratorio CRISP-DM utiliza el servicio `lab` en http://localhost:8501, conectado a FastAPI por `http://app:8000`. Se construye con `Dockerfile.lab` y se puede iniciar junto a la aplicación con `docker compose up -d --build --wait app lab`. Los datasets, experimentos y modelos se conservan en el volumen `lab_data`; no se guardan en la base de participantes ni envían correo. Consulta [el recorrido y protocolo](LABORATORIO_CRISP_DM.md).

## Arrancar y detener el despliegue existente

Desde PowerShell, situado en la carpeta del proyecto, con Docker Desktop iniciado:

```powershell
docker compose --profile automation up -d --wait
docker compose --profile automation ps
docker compose --profile automation logs --tail 50
```

Después de editar código del backend o frontend:

```powershell
docker compose --profile automation up -d --build --wait
```

Para detener conservando datos:

```powershell
docker compose --profile automation stop
```

La política `restart: unless-stopped` recupera los servicios cuando el motor vuelve a estar disponible, excepto los detenidos expresamente. No se modificó la configuración de inicio de Windows ni de Docker Desktop.

Si Windows reserva el puerto `55432` o este está ocupado, configura `POSTGRES_HOST_PORT=15432` en `.env` y vuelve a arrancar con Docker Compose. Esta opción cambia únicamente el puerto de acceso desde el equipo; la aplicación sigue conectándose a `postgres:5432` y conserva el volumen existente. En la reactivación del 2 de diciembre de 2026 se utilizó `15432` porque Windows tenía reservado el rango `55414–55513` y otro proceso ocupaba `5433`.

## Primera instalación en otra máquina

Requisitos: Docker Desktop con contenedores Linux, Docker Compose y PowerShell 7 para los scripts.

```powershell
.\scripts\bootstrap.ps1
docker compose up -d --build --wait
.\scripts\n8n-docker.ps1
```

`bootstrap.ps1` genera secretos locales cuando falta `.env` y conserva una configuración existente. No hacen falta Python, Node ni PostgreSQL instalados en el host para esta variante: la compilación y ejecución ocurren en contenedores.

`n8n-docker.ps1` se usa en la configuración inicial o para reimportar explícitamente el flujo. Detiene n8n para evitar dos procesos sobre su base SQLite, importa credencial y flujo, publica y vuelve a arrancar el servicio. El flujo se ejecuta cada minuto y procesa campañas previamente creadas, autorizadas y con fecha vencida. No crea campañas nuevas.

El usuario de Sentinel y su contraseña están en `.local/access.txt`. El propietario del editor n8n se configura en su asistente de primer acceso, con credenciales independientes. La ejecución del flujo publicado no depende de completar ese asistente.

El acceso local admite `http://localhost:8000` y `http://127.0.0.1:8000`. La comprobación de origen acepta sus alias de loopback únicamente cuando coinciden el protocolo y el puerto configurados; los sitios externos siguen bloqueados. El formulario incluye un botón de ojo para mostrar u ocultar la contraseña sin enviar el formulario. La evidencia de esta corrección está en `.local/auth-qa/`.

## Datos y respaldo

Los volúmenes `sentinel-lab_postgres_data` y `sentinel-lab_n8n_data` mantienen los datos de esos servicios. Conserva también `.env`, que contiene las claves necesarias. La aplicación no almacena sus datos en la capa efímera del contenedor.

La base PostgreSQL 18 del despliegue nativo permanece en `.local/pgdata`, sin migración ni sobrescritura. El volumen Docker contiene una base PostgreSQL 16 independiente, inicializada con 50 participantes ficticios, seis campañas de ejemplo y las campañas de comprobación Docker. No arranques PostgreSQL nativo sobre el mismo puerto 55432 mientras Docker esté activo.

Mailpit conserva el buzón en la capa de su contenedor, sin volumen dedicado. Recrear ese contenedor puede vaciar los correos capturados; los resultados de las campañas permanecen en PostgreSQL.

Respaldo de la base Docker:

```powershell
.\scripts\backup.ps1 -Docker
```

El archivo se guarda en `.local/backups/`. `docker compose down` conserva los volúmenes con nombre; **`down -v` elimina las bases Docker**, por lo que no debe usarse como comando rutinario de parada.

## Validación

Se comprobaron imagen construida, cuatro contenedores saludables, migración Alembic `c8e8a1e27401 (head)`, PostgreSQL 16.16, inicio de sesión y tres recursos estáticos del frontend. La campaña manual de aceptación entregó diez mensajes a Mailpit; repetir el despacho no añadió entregas. Un GET educativo no registró clic; confirmar dos veces cada evento dejó un clic y un reporte. Las exportaciones PDF, DOCX y XLSX se descargaron y se verificó su estructura.

La evidencia detallada y los reportes de comprobación están en `.local/docker-verification/`, separados de la validación nativa del 5 de noviembre. El resumen del temporizador real de n8n se encuentra en `schedule.json`. Los datos de las comprobaciones son ficticios y los mensajes se capturan localmente en Mailpit.
