# Automatización de campañas

`sentinel-scheduler.json` contiene dos entradas: ejecución manual y Schedule Trigger cada minuto. Ambas llaman a `POST /api/automation/tick`. FastAPI selecciona campañas autorizadas con fecha vencida, persiste resultados, envía por SMTP y reintenta mensajes pendientes.

## Instancia nativa

`scripts/n8n-local.ps1` importa una credencial **Header Auth** y el flujo en la instancia exclusiva `.local/n8n-data`. La clave se lee de `.env`, se importa desde un archivo temporal y se elimina ese archivo al terminar. No se incorpora a los JSON versionados ni a las líneas de comandos. Inicia n8n únicamente en `127.0.0.1:5678`.

Abre el editor y configura su propietario local si aparece el asistente. El JSON se importa desactivado; en el despliegue de este equipo ya se publicó y verificó. Para una instalación nueva usa `scripts/n8n-local.ps1 -Publish` cuando hayas revisado el calendario y los destinatarios autorizados. Los siguientes arranques conservan el flujo importado y su estado de publicación. Para volver a importar explícitamente usa `-ImportOnly` y después `-Publish`. Para una ejecución manual por CLI usa `-Execute`; la salida se guarda en `.local/n8n-execution.log`. No ejecutes la CLI mientras otra instancia ocupa el puerto de su Task Broker (5679).

## Docker

En el despliegue Docker actual el flujo ya se encuentra importado y publicado. Para configurar una instancia nueva, con la aplicación Docker saludable, ejecuta `scripts/n8n-docker.ps1` desde PowerShell 7. El script detiene n8n durante la importación, transforma la URL al nombre interno `app`, importa la credencial desde un archivo temporal que elimina al terminar, publica el flujo y arranca n8n comprobando su salud. `AUTOMATION_KEY` también se utiliza como clave persistente de cifrado; consérvala junto con el volumen `n8n_data`.

Para arranques posteriores usa `docker compose --profile automation up -d --wait`. No es necesario reimportar el flujo. El propietario del editor se configura por separado en el primer acceso.

Alternativamente, la configuración manual se realiza así:

Importa el JSON en el editor n8n y cambia la URL del nodo HTTP a `http://app:8000/api/automation/tick`. Crea la credencial **Sentinel Automation** de tipo Header Auth con nombre `x-automation-key` y valor `AUTOMATION_KEY`. Asóciala al nodo; los identificadores de credenciales son locales a cada instancia.

El disparador puede cambiarse a una regla mensual, por ejemplo el primer día del mes. Esa regla solo procesa campañas ya creadas y autorizadas; no crea campañas nuevas ni infiere el consentimiento de participantes. Para cumplir un calendario mensual prepara previamente las campañas y sus fechas.

La clave de automatización solo habilita el endpoint de despacho. No equivale a una sesión de superadministrador. No pegues la clave en el JSON del nodo ni en capturas del editor.
