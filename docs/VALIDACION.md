# Validación del despliegue

**Actualización:** el 18 de noviembre de 2026 se desplegó y verificó la variante Docker. Consulta [Despliegue Docker](DESPLIEGUE_DOCKER.md) y la evidencia separada en `.local/docker-verification/`. Lo que sigue conserva el registro histórico del despliegue nativo.

Fecha: 5 de noviembre de 2026, zona America/Lima. Se verificó la aplicación con datos ficticios y entrega de correo exclusivamente a Mailpit local.

| Verificación | Resultado |
| --- | --- |
| Compilación TypeScript y Vite | Correcta; frontend construido y servido por FastAPI |
| Pruebas de backend con PostgreSQL real | **16 passed**, ejecución final de 33,63 segundos |
| Migraciones Alembic | Aplicadas a PostgreSQL 18 en 127.0.0.1:55432 |
| Autenticación, logout y timeout | Comprobados por API; inicio de sesión también en navegador |
| Permisos | Rol Consulta rechazado en gestión de usuarios, participantes, auditoría, ajustes y exportaciones |
| Recuperación de contraseña | Token de un uso, expiración y revocación de sesiones comprobados con correo simulado en la prueba |
| Plantillas | Reglas locales con historial y validación de contenido comprobadas |
| LangFlow | Contrato REST comprobado con respuesta simulada; proveedor real pendiente |
| Campaña contra SMTP real | 10 mensajes capturados en Mailpit; sin entrega externa |
| Reintento de la misma campaña | 0 mensajes adicionales después de completar las entregas |
| Consentimiento retirado antes de un reintento | Mensaje pendiente cancelado, sin entrega posterior |
| n8n 2.46.6 | Servicio saludable, flujo publicado y ejecución real por CLI exitosa |
| Interacciones | 1 clic y 1 reporte confirmados; eventos repetidos no duplican resultados |
| GET educativo | No registra clic; requiere confirmación mediante POST |
| Dashboard y filtros | Datos de seis meses, cinco áreas y 50 participantes; filtros vacíos y fechas inválidas comprobados |
| Reportes | PDF, DOCX y XLSX reales; firmas/estructuras internas y hoja de resultados comprobadas |
| Bitácora | Eventos de navegación, exportación e intento de UPDATE rechazado por trigger SQL |
| Seguridad de origen | Escritura con Origin externo rechazada |
| Navegador | Inicio, formulario de campaña, menú móvil, búsqueda y paginación comprobados |
| Responsive | Vista de escritorio 1440×1000 y móvil 390×844; documento móvil de 375 px sin desbordamiento horizontal |
| Respaldo | `pg_dump` custom generado; restauración completa pendiente de un ejercicio separado |
| Compose | `docker compose config --quiet` correcto; contenedores sin ejecutar por motor Docker no disponible |

## Recorrido contra el servidor desplegado

Campaña: **Demostración verificada · Laboratorio local**, identificador `869ecce4-7f8a-490a-8910-f2e91343382a`. Sus resultados son visibles en el panel. Los participantes y sus correos pertenecen al dominio reservado ficticio `example.test`.

El resumen técnico está en `.local/verification/smoke.json`. Los archivos internos de comprobación son `sentinel-operacional.pdf`, `sentinel-operacional.docx` y `sentinel-operacional.xlsx` dentro de esa carpeta. Tras agregar el detalle de eventos al PDF, se volvió a generar desde el backend final y su tamaño fue de 23519 bytes; DOCX 53358 bytes y XLSX 8758 bytes. Esta comprobación confirma contenido binario y estructura; no sustituye una revisión editorial exhaustiva de todos los posibles reportes.

El respaldo inicial se generó en `.local/backups/sentinel-20261105-154118.dump`. No se restauró encima de datos existentes.

## Automatización verificada

El flujo `sentinel-scheduler` se importó con una credencial Header Auth local, se publicó y se ejecutó con la CLI oficial. Procesó la campaña **Programación verificada · n8n**, identificador `d0a1e739-54af-487a-a900-c5130d996d65`, pasando de programada a activa con diez entregas capturadas en Mailpit. La evidencia resumida está en `.local/verification/schedule.json`; la ejecución registrada por n8n terminó con estado `success`.

Se confirmó el servicio `/healthz` con HTTP 200 y el flujo publicado en la base de n8n. El Schedule Trigger está configurado cada minuto; el recorrido documentado se disparó manualmente por CLI. El editor de n8n puede solicitar la creación de su propietario local en el primer acceso; esto es independiente del usuario de la aplicación Sentinel.

## Límites de las afirmaciones

Los conectores LangFlow/LangChain no se han ejecutado contra un proveedor real. Las claves no se inventaron ni se buscaron entre credenciales personales del equipo. La generación por reglas locales se identifica expresamente en la interfaz. La validación básica de texto no equivale a una evaluación completa de seguridad semántica por IA.

Las pruebas de SMTP real verifican la captura local, no la entregabilidad en organizaciones externas. No se han realizado pruebas de carga, pentesting integral, certificación ISO ni validación operativa de alta disponibilidad. La finalidad educativa del proyecto está alineada con concientización y formación; no se afirma certificación del control A.6.3.
