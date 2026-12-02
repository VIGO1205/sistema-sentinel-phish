# Desplegar Sentinel en Render y Vercel gratis

Guía para una **demostración académica**, revisada el 2 de diciembre de 2026. El repositorio está preparado para Docker local; esta guía indica la configuración manual en la nube. Los ejemplos `TU-API`, `TU-LAB` y `TU-FRONTEND` se reemplazan por las direcciones reales. No se ha realizado un despliegue en esas cuentas.

## Qué servicios puedes alojar

| Componente | Destino | Alcance gratuito |
| --- | --- | --- |
| React | Vercel Hobby | Interfaz estática; usar dentro de las condiciones y cuotas del plan. |
| FastAPI y chatbot | Render Web Service Free | API y llamadas a Groq. El entrenamiento puede superar la memoria o CPU disponibles; para los experimentos completos conserva Docker local. |
| PostgreSQL | Render Postgres Free | Base temporal: caduca a los 30 días. Respaldar antes de que expire. |
| Streamlit | Otro Render Web Service Free | Panel conectado a FastAPI por HTTPS. Comparte la cuota de horas del workspace. |
| Groq | GroqCloud | Usa tu clave y los modelos disponibles en tu cuenta; tiene cuota propia, independiente del hosting. |
| n8n | Render, opcional y temporal | Su temporizador no es fiable cuando el servicio duerme. Con SQLite pierde configuración al reiniciar; conservarlo local para automatización estable. |
| Mailpit | Docker local | La instalación actual usa SMTP entre contenedores. No funciona trasladando únicamente su interfaz web a Render Free. |
| LangFlow | Docker local, opcional | No es necesario para el chatbot Groq. No se recomienda este servicio pesado en una instancia Free. |

**Límites que afectan este proyecto:** Render Free duerme tras 15 minutos sin tráfico, comparte 750 horas mensuales entre servicios y no permite discos persistentes. Los archivos del laboratorio, datasets, modelos y la clave guardada desde la interfaz se pierden con reinicios o suspensión: descarga evidencia y configura `GROQ_API_KEY` como variable de Render. No equivale al volumen persistente de Docker. Render Free tampoco recibe tráfico privado entre web services y bloquea SMTP saliente en 25, 465 y 587. [Límites oficiales](https://render.com/docs/free).

## 1. Crear PostgreSQL

En Render: **New > Postgres > Free**. Elige una región y conserva su **Internal Database URL**; FastAPI debe estar en la misma región. En la URL cambia solamente el prefijo `postgresql://` o `postgres://` por `postgresql+psycopg://`, conservando usuario, contraseña, host y base. No uses SQLite para la instalación pública.

## 2. Crear FastAPI en Render

1. **New > Web Service**, conecta `VIGO1205/sistema-sentinel-phish`, rama `main`.
2. Selecciona **Docker**, plan **Free**, misma región que PostgreSQL, raíz del repositorio y Dockerfile `./Dockerfile`.
3. No sobrescribas el comando de inicio: ya ejecuta Alembic y Uvicorn. Configura `PORT=8000`, que coincide con el puerto del Dockerfile, y Health Check Path `/api/health`.
4. Agrega estas variables en **Environment**, sustituyendo los valores ilustrativos:

```dotenv
DATABASE_URL=postgresql+psycopg://USUARIO:CLAVE@HOST/BASE
PORT=8000
APP_URL=https://TU-FRONTEND.vercel.app
LAB_URL=https://TU-LAB.onrender.com
ADMIN_EMAIL=admin@admin.com
ADMIN_PASSWORD=ELIGE_UNA_CONTRASENA_NUEVA_DE_12_O_MAS_CARACTERES
AUTOMATION_KEY=GENERA_UN_SECRETO_ALEATORIO_LARGO
COOKIE_SECURE=true
SEED_DEMO=true
ALLOWED_DOMAINS=example.test
MAIL_MODE=disabled
AI_PROVIDER=local
LAB_STORAGE_DIR=/app/.local/lab
GROQ_API_KEY=PEGA_TU_CLAVE_SOLO_EN_EL_PANEL_DE_RENDER
GROQ_CHAT_MODEL=openai/gpt-oss-120b
GROQ_TRANSCRIPTION_MODEL=whisper-large-v3-turbo
```

`MAIL_MODE=disabled` deja los envíos sin entregar; esta modalidad de demostración no tiene buzón SMTP en la nube. La clave y el modelo Groq locales no se transfieren por Git: configura tus propios valores. `ADMIN_PASSWORD` inicializa una base vacía; cambiar la variable después no cambia la contraseña de usuarios ya creados. No publiques la contraseña local de demostración.

5. Despliega y abre `https://TU-API.onrender.com/api/health`: debe responder `status: ok`. El primer arranque puede tardar. Aunque el Dockerfile también incluye React, usa el frontend de Vercel: `APP_URL` debe coincidir exactamente con ese origen para autorizar sus formularios.

## 3. Crear el frontend en Vercel

Importa el mismo repositorio en **Vercel Hobby**. Elige **Vite**, Root Directory `frontend`, Install Command `npm ci`, Build Command `npm run build` y Output Directory `dist`.

Antes del despliegue definitivo, crea **`frontend/vercel.json`** en la carpeta ya existente, reemplaza `TU-API` por el host real de Render y sube ese archivo:

```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "rewrites": [
    { "source": "/api/:path*", "destination": "https://TU-API.onrender.com/api/:path*" },
    { "source": "/learn/:path*", "destination": "https://TU-API.onrender.com/learn/:path*" },
    { "source": "/docs", "destination": "https://TU-API.onrender.com/docs" },
    { "source": "/openapi.json", "destination": "https://TU-API.onrender.com/openapi.json" },
    { "source": "/:path*", "destination": "/index.html" }
  ]
}
```

El proxy conserva las llamadas del navegador bajo el dominio del frontend y permite usar las cookies de sesión existentes. **No agregues claves a variables `VITE_*`**: son públicas. No hace falta cambiar `api.ts` ni abrir CORS para todos los dominios. Después, actualiza `APP_URL` en Render con la URL estable de producción de Vercel y vuelve a desplegar la API; las URL de Preview distintas no están autorizadas automáticamente. [Rewrites oficiales de Vercel](https://vercel.com/docs/rewrites).

## 4. Crear Streamlit en Render

Crea otro **Web Service > Docker > Free**, desde el mismo repositorio y raíz, usando `./Dockerfile.lab`. Conserva el comando de inicio y configura:

```dotenv
PORT=8501
SENTINEL_API_URL=https://TU-API.onrender.com
SENTINEL_UI_URL=https://TU-FRONTEND.vercel.app
```

Health Check Path: `/_stcore/health`. Usa la URL pública HTTPS de FastAPI, sin `/api` al final: `client.py` lo añade. Después actualiza `LAB_URL` en FastAPI con la URL real de Streamlit. Inicia sesión en Streamlit con la misma cuenta; las cookies de Vercel no se comparten automáticamente entre dominios. `SENTINEL_UI_URL` configura los botones «Volver a Sentinel».

## 5. Automatización y correo

Para probar temporalmente n8n en Render, crea un Web Service desde la imagen `docker.n8n.io/n8nio/n8n:2.46.6`, Free, y configura `PORT=5678`, `N8N_PORT=5678`, `N8N_LISTEN_ADDRESS=0.0.0.0`, `N8N_HOST=TU-N8N.onrender.com`, `N8N_PROTOCOL=https`, `N8N_EDITOR_BASE_URL=https://TU-N8N.onrender.com`, `WEBHOOK_URL=https://TU-N8N.onrender.com/`, `N8N_SECURE_COOKIE=true`, `GENERIC_TIMEZONE=America/Lima` y un `N8N_ENCRYPTION_KEY` privado estable. Health Check: `/healthz`. Configura el propietario, importa el flujo `workflows/n8n/sentinel-scheduler.json` y cambia su petición a `POST https://TU-API.onrender.com/api/automation/tick`, con la credencial de cabecera `X-Automation-Key` igual a `AUTOMATION_KEY`. No uses las direcciones internas `http://app:8000` de Docker.

Esto **no proporciona automatización permanente ni correo funcional**: n8n Free duerme y su SQLite es efímero. Para conservar n8n necesitaría PostgreSQL propio/configurado y resolver igualmente la suspensión. Mailpit necesita SMTP accesible desde FastAPI; los web services gratuitos no reproducen esa red de Docker. Entrega de correos reales requeriría una integración HTTPS de correo y autorización de destinatarios, todavía no implementada. Mantén Mailpit y n8n en Docker local para comprobar el circuito completo. LangFlow puede seguir local o desactivado: Groq funciona sin él.

## 6. Verificación final

1. Abre `https://TU-FRONTEND.vercel.app/api/health`: debe responder JSON de FastAPI, no el HTML de React.
2. Inicia sesión en Vercel, recarga y comprueba que la sesión se conserve. Un `403` al enviar indica que debes revisar `APP_URL`; un `404` o HTML en `/api` indica rewrites incorrectos.
3. Abre Streamlit desde el laboratorio, inicia sesión y prueba un dataset pequeño. Descarga resultados al finalizar: este almacenamiento no es permanente.
4. Envía una consulta al chatbot y prueba el micrófono por HTTPS. Despierta la API primero si falla la primera solicitud tras inactividad.
5. Para entrenamiento completo, correo y programación estable, usa `docker compose --profile automation up -d --build --wait` localmente.

Esta guía configura una instalación nueva; no migra automáticamente participantes, campañas ni modelos del Docker local. Comprueba las cuotas y el tipo de plan antes de crear cada servicio: no actives discos, workers ni planes de pago si necesitas mantener coste cero. Consulta [Vercel Hobby](https://vercel.com/docs/plans/hobby) y [Render Web Services](https://render.com/docs/web-services).
