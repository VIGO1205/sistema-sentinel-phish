# Flujo educativo de LangFlow

`sentinel-adaptativo.json` deriva del proyecto oficial **Basic Prompting**, de LangFlow, con su licencia conservada en `LICENSE.langflow.txt`.

1. Inicia LangFlow 1.13.x (`docker compose --profile ai up -d langflow`).
2. Inicia sesión con las credenciales de `.env`; crea una API key de LangFlow.
3. Importa `sentinel-adaptativo.json` desde **Upload a flow**.
4. En **Language Model**, selecciona el proveedor/modelo y configura su API key como variable secreta. No publiques una exportación con claves.
5. Ejecuta el flujo con un contexto agregado de prueba. Debe devolver JSON con `subject` y `body`.
6. Copia el identificador del flujo y la API key de LangFlow a `LANGFLOW_FLOW_ID` y `LANGFLOW_API_KEY` en `.env`.
7. Reinicia FastAPI; selecciona **LangFlow** en **Plantillas → Generar plantilla**.

El backend revalida longitud, enlaces externos y solicitudes de credenciales antes de guardar el resultado. Las credenciales del proveedor permanecen en LangFlow; no se envían destinatarios ni correos personales al modelo. Los mensajes del flujo no se conservan en su historial.

El archivo ha sido verificado como JSON y mantiene los cuatro nodos y conexiones del starter oficial. Su importación y ejecución real requieren una instancia LangFlow y credenciales configuradas; no se han validado con un proveedor externo en este equipo.

Fuente: https://github.com/langflow-ai/langflow/tree/main/src/backend/base/langflow/initial_setup/starter_projects
