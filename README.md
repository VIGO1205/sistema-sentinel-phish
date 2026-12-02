# Sentinel

Plataforma local para simulaciones educativas de phishing adaptativas, desarrollada a partir de `Caso13.docx` y los requisitos técnicos de `Prompt.docx`. Incluye una aplicación React/TypeScript, API FastAPI, PostgreSQL, buzón Mailpit, exportaciones y flujo n8n. No captura contraseñas ni códigos en las simulaciones.

## Despliegue actual en Docker

El 18 de noviembre de 2026 se construyó e inició este proyecto con Docker Desktop y Docker Compose. La aplicación, PostgreSQL, Mailpit y n8n se ejecutan en contenedores del proyecto **sentinel-lab**, con puertos publicados únicamente en el equipo local. El flujo n8n se importó con la dirección interna `http://app:8000/api/automation/tick` y su credencial Header Auth.

Abre la aplicación en **http://localhost:8000**, Mailpit en **http://localhost:8025** y n8n en **http://localhost:5678**. Las credenciales de la aplicación siguen en `.local/access.txt`. El editor n8n puede solicitar configurar su propietario en el primer acceso; ese usuario es independiente del de Sentinel.

Para arrancar nuevamente el despliegue existente, inicia Docker Desktop y ejecuta desde esta carpeta:

```powershell
docker compose --profile automation up -d --wait
docker compose --profile automation ps
```

Después de cambios en el código, agrega `--build` al comando `up`. Para detener los contenedores conservando sus datos usa `docker compose --profile automation stop`.

PostgreSQL y n8n utilizan volúmenes Docker persistentes. La base nativa anterior permanece conservada en `.local/pgdata`; no se migró ni se sobrescribió. El despliegue Docker se inicializó con sus propios datos ficticios. No ejecutes los scripts de arranque nativo mientras Docker ocupe los mismos puertos. LangFlow continúa como servicio opcional del perfil `ai`.

Consulta [la guía Docker](docs/DESPLIEGUE_DOCKER.md) para instalación inicial, operación, respaldo y evidencia de validación.

Para una demostración en la nube, consulta [la guía gratuita de Render y Vercel](DESPLIEGUE_RENDER_VERCEL.md), ubicada en la raíz. Incluye configuración y límites de persistencia, entrenamiento, automatización y correo.

## Asistente por texto y voz con Groq

El botón **Asistente Sentinel** abre una conversación de ayuda sobre la plataforma y el laboratorio CRISP-DM. El administrador configura la clave y el modelo desde **Configuración > Asistente con Groq**. Incluye grabación con transcripción revisable mediante Groq Whisper y lectura opcional con la voz del navegador. Consulta [activación, privacidad y pruebas](docs/ASISTENTE_GROQ.md). Requiere una clave Groq válida para conversar o transcribir; no consulta automáticamente datos de participantes ni ejecuta campañas.

## Despliegue nativo anterior (5 de noviembre de 2026)

| Servicio | Dirección | Estado verificado |
| --- | --- | --- |
| Aplicación | http://localhost:8000 | React servido por FastAPI |
| Documentación OpenAPI | http://localhost:8000/docs | Contratos de la API |
| Buzón de prueba | http://localhost:8025 | SMTP local, sin entrega externa |
| PostgreSQL del proyecto | 127.0.0.1:55432 | Instancia separada en `.local/pgdata` |
| n8n | http://localhost:5678 | 2.46.6, flujo publicado y ejecución verificada |
| LangFlow / LLM | Configuración en `.env` | Requiere proveedor y credenciales externas |

El usuario inicial es `admin@sentinel.test`. La contraseña aleatoria se encuentra en **`.local/access.txt`**, excluido de Git. El archivo `.env` contiene la configuración y los secretos locales: no lo compartas. Los datos iniciales corresponden a 50 participantes ficticios, cinco áreas y seis campañas históricas de ejemplo. La campaña **Demostración verificada · Laboratorio local** conserva los resultados del recorrido de prueba real contra Mailpit.

Durante la validación del 5 de noviembre Docker Desktop no inició. Ese despliegue anterior utilizó los binarios PostgreSQL 18 instalados en Windows y los procesos de Python, Mailpit y n8n del proyecto. La ejecución de Compose se completó posteriormente, el 18 de noviembre, como se describe en la sección inicial.

## Reiniciar el despliegue nativo anterior en Windows

Desde PowerShell, en la carpeta del proyecto:

```powershell
.\scripts\start-background.ps1
.\scripts\n8n-local.ps1
```

`start-background.ps1` inicia PostgreSQL únicamente desde `.local/pgdata`, aplica migraciones y arranca Mailpit/FastAPI en segundo plano. No modifica la instancia PostgreSQL que ya existía en el puerto 5432. Para trabajar con una consola visible usa `scripts/start-local.ps1` después de iniciar PostgreSQL y Mailpit.

Los procesos no se instalan como servicios de Windows ni se agregan al inicio automático. Después de reiniciar el equipo ejecuta los comandos anteriores. Los registros y PID del despliegue están en `.local/*.log` y `.local/*.pid`.

Para detener exclusivamente los servicios del proyecto usa `.\scripts\stop-local.ps1`. El script verifica la línea de comandos de cada PID antes de detenerlo y limita PostgreSQL al directorio de datos del proyecto.

## Instalación reproducible

Requisitos: Python 3.12, Node 22 o 24, PostgreSQL 17/18 o Docker, y PowerShell 7 para los scripts proporcionados.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.lock.txt
.\scripts\bootstrap.ps1
.\scripts\postgres-local.ps1 -PostgresBin 'C:\Program Files\PostgreSQL\18\bin'
Set-Location frontend
npm ci
npm run build
Set-Location ..
```

Descarga Mailpit para Windows desde su [repositorio oficial](https://github.com/axllent/mailpit/releases/tag/v1.33.0), extrae `mailpit.exe` en `.local/mailpit/` y ejecuta `scripts/start-background.ps1`. El buzón usa los puertos 1025 y 8025 con escucha en loopback.

Para instalar n8n localmente:

```powershell
npm install n8n@2.46.6 --prefix .local/n8n
.\scripts\n8n-local.ps1 -Publish
```

Si los binarios PostgreSQL están en otra ruta, pasa `-PostgresBin`. `postgres-local.ps1` genera una base y un usuario propios en un clúster separado; `bootstrap.ps1` conserva `.env` si ya existe.

## Instalación inicial con Docker Compose

Detén previamente los procesos nativos del proyecto que ocupen los mismos puertos. Conserva `.local/pgdata`: el volumen Docker es una base independiente.

```powershell
.\scripts\bootstrap.ps1
docker compose up -d --build
# Primera configuración: importar credencial, adaptar URL interna y publicar flujo
.\scripts\n8n-docker.ps1
# Opcional: servicio de diseño y ejecución de IA
docker compose --profile ai up -d langflow
```

Compose incluye PostgreSQL, Mailpit, FastAPI con frontend construido, n8n y LangFlow. Las migraciones se aplican al arrancar FastAPI. `n8n-docker.ps1` adapta la URL del flujo a `http://app:8000/api/automation/tick`, importa la clave como credencial **Header Auth** y publica el flujo. El JSON versionado no contiene la clave. La configuración ya fue realizada en el despliegue actual; no es necesario repetirla en cada arranque.

## Uso

1. Inicia sesión en el panel.
2. En **Participantes**, revisa el área, perfil, dominio permitido y consentimiento. Los destinatarios de ejemplo usan `example.test`.
3. En **Plantillas**, genera contenido con reglas locales, o configura LangFlow/LLM según `workflows/langflow/README.md`. El origen de generación se muestra en cada plantilla.
4. Crea una campaña, elige área, plantilla y dificultad, y registra la autorización. Puedes programar una fecha futura en tu hora local.
5. Ejecuta la campaña. Revisa los mensajes en Mailpit. Los reintentos normales conservan resultados y mensajes ya enviados.
6. Abre el enlace educativo y confirma la actividad para registrar el clic; usa el enlace de reporte para registrar un reporte. Visitar el enlace sin confirmar no cuenta, para evitar clics automáticos de escáneres de correo.
7. Consulta **Resumen** y aplica filtros. Las fechas delimitan la creación de campañas; las tendencias usan la fecha de envío UTC, presentada con etiquetas mensuales.
8. En **Reportes**, exporta PDF, Word o Excel. El reporte operacional incluye resultados por participante; el gerencial resume indicadores y recomendaciones. El historial registra responsable, filtros y formato.
9. En **Bitácora**, busca accesos, cambios, navegación y eventos; puedes exportar CSV. En **Usuarios** y **Roles y permisos**, configura el acceso a módulos.

## Pruebas

La [guía de pruebas manuales](docs/GUIA_PRUEBAS_MANUALES.md) explica veinte pasos con datos ficticios, resultados esperados y una tabla para registrar incidencias. Incluye personalización, consentimiento, programación n8n, reportes, usuarios y recuperación de acceso.

Para ejecutar las pruebas del backend dentro de Docker, con una base temporal aislada:

```powershell
docker compose exec -T app python -m pytest backend/tests -q
```

```powershell
# SQLite aislado para iteración rápida
.\.venv\Scripts\python.exe -m pytest backend/tests -q
# PostgreSQL real: crea y elimina exclusivamente una base temporal de pruebas
.\scripts\test-postgres.ps1
# Recorrido contra el despliegue activo y Mailpit (crea una campaña demostrativa)
.\.venv\Scripts\python.exe scripts/smoke.py
```

La evidencia del recorrido real y sus archivos descargados están en `.local/verification/`. Consulta [validación](docs/VALIDACION.md) para los resultados y límites de lo comprobado.

## Respaldo y recuperación

```powershell
.\scripts\backup.ps1
# Para la variante Docker:
.\scripts\backup.ps1 -Docker
```

El respaldo se guarda en `.local/backups/*.dump` con formato PostgreSQL custom. Para recuperar, detén FastAPI, crea una **base nueva**, restaura con `pg_restore --no-owner --no-acl -h 127.0.0.1 -p 55432 -U sentinel -d NOMBRE_NUEVA_BASE archivo.dump` y cambia `DATABASE_URL` a esa base. Suministra la contraseña mediante `PGPASSWORD` en la sesión, sin escribirla en el historial de comandos. Arranca FastAPI y comprueba `/api/health`. No reemplaces una base activa sin respaldo.

## Alcance y evolución

Esta entrega es una versión funcional para demostración académica local. No se presenta como una plataforma empresarial certificada ni como una implementación exhaustiva del prompt maestro. Las integraciones LangFlow y LangChain están implementadas y tienen validación de contrato con respuestas simuladas; falta validarlas con un modelo externo real. El generador local aplica reglas, no un LLM.

El flujo n8n procesa campañas con fecha de ejecución. No crea campañas mensuales nuevas automáticamente, no programa reportes por sí solo ni administra notificaciones externas. Para una periodicidad mensual se pueden agregar campañas futuras o adaptar el Schedule Trigger; la autorización nunca se infiere. GoPhish se omite por ser opcional. La administración de respaldos se ofrece mediante script y no mediante un módulo de restauración web.

Antes de un despliegue público se requieren TLS, `COOKIE_SECURE=true`, almacenamiento de secretos administrado, roles de base de datos con mínimo privilegio, supervisión de procesos, límites distribuidos de autenticación y validación integral de las integraciones contratadas. La configuración actual escucha únicamente en el equipo local.

Más información: [arquitectura y modelo](docs/ARQUITECTURA.md), [requisitos y decisiones](docs/REQUISITOS.md), [automatización](workflows/n8n/README.md).

## Laboratorio CRISP-DM

Streamlit en http://localhost:8501 y API `/api/lab/*`: generación de datos sintéticos, EDA, cinco modelos, ajuste, evaluación, activación y comparación de políticas. Acceso desde **Laboratorio CRISP-DM** en el dashboard con permiso de configuración. [Guía, arquitectura y límites científicos](docs/LABORATORIO_CRISP_DM.md).
