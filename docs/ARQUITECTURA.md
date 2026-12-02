# Arquitectura de Sentinel

La API concentra permisos, autorización de campañas, validación de contenido, seguimiento e indicadores. n8n solo inicia la ejecución de campañas autorizadas; LangFlow y LangChain generan contenido y no deciden destinatarios ni permisos.

```mermaid
flowchart LR
    U[Operador autorizado] --> R[React y TypeScript]
    R --> F[FastAPI y RBAC]
    F --> P[(PostgreSQL)]
    N[n8n Schedule Trigger] -->|clave de automatización| F
    F --> L[LangFlow o LangChain]
    L --> M[Modelo configurable]
    F --> O[Outbox persistente]
    O --> S[Mailpit SMTP local]
    S --> E[Página educativa]
    E -->|POST clic o reporte| F
    F --> X[PDF Word Excel]
```

## Responsabilidades

| Componente | Responsabilidad |
| --- | --- |
| React/Vite/Tailwind/Lucide/Recharts | Rutas de trabajo, formularios, gráficos, tablas y descarga de archivos |
| FastAPI/Pydantic | Contratos REST, validación, seguridad, reglas e integraciones |
| SQLAlchemy/Alembic | Persistencia relacional y migraciones versionadas |
| PostgreSQL | Integridad, índices, bloqueos de despacho y auditoría |
| LangChain | Construcción de mensajes y ejecución de un modelo configurable |
| LangFlow | Flujo visual importable que devuelve `subject` y `body` |
| n8n | Disparador periódico y llamada autenticada a campañas pendientes |
| Mailpit | Captura local de SMTP para verificar los mensajes sin contactar terceros |

El frontend construido se sirve desde el mismo origen que la API. La cookie de sesión no se expone a JavaScript. PostgreSQL, n8n y el buzón se enlazan a loopback en el despliegue nativo. Compose usa una red privada y expone únicamente puertos de loopback.

## Modelo relacional

```mermaid
erDiagram
    roles ||--o{ permissions : autoriza
    roles ||--o{ users : asigna
    departments ||--o{ users : agrupa
    users ||--o{ sessions : inicia
    users ||--o{ password_resets : solicita
    users ||--o{ campaigns : crea
    departments ||--o{ participants : contiene
    departments ||--o{ templates : contextualiza
    departments ||--o{ campaigns : segmenta
    templates ||--o{ campaigns : utiliza
    campaigns ||--o{ user_results : registra
    participants ||--o{ user_results : participa
    user_results ||--o| outbox : despacha
```

Todas las entidades usan UUID como PK salvo sesiones y tokens de recuperación, cuya PK es el hash SHA-256 de un secreto aleatorio. `permissions` normaliza el par rol/código, con unicidad compuesta. `user_results` impone unicidad campaña/participante y token. `outbox` admite una sola entrada por resultado. Roles, departamentos y correos de cuentas y participantes tienen restricciones únicas según su entidad. Los campos relacionales emplean FK; se indexan estados de campaña, programación, fechas de resultados y auditoría, sesiones y asignaciones de área. `audit_logs` y `reports` conservan snapshots de responsables para que el historial no cambie al renombrar una cuenta.

Las migraciones iniciales materializan el esquema y la protección de auditoría. El servidor no ejecuta `create_all` durante su arranque. Para nuevos cambios, crea una migración Alembic y revisa su SQL antes de aplicarla.

## Flujo de campaña

La dificultad se define en la plantilla. Al crear una campaña, la API copia ese nivel y el formulario lo muestra sin un segundo selector editable. Si un cliente anterior envía un nivel contradictorio, se rechaza con HTTP 422. El nivel almacenado en campañas anteriores se conserva como parte del registro histórico.

Los ejercicios locales nuevos distinguen tres diseños: práctica guiada con comprobaciones numeradas, aviso de procedimiento con ayuda breve y coordinación laboral con menos pistas directas. Un historial de clics superior a 25% puede añadir una aclaración educativa sin sustituir el escenario propio de cada nivel. Son criterios de diseño; no una escala de dificultad calibrada mediante participantes reales.

Las plantillas guardadas no se reescriben automáticamente. «Crear nueva versión con este nivel» genera otra plantilla local usando el historial actual, para seleccionarla en una nueva campaña. Las nuevas instalaciones siembran plantillas de los tres niveles y campañas de ejemplo con niveles coincidentes.

1. La API valida plantilla, área, fecha y autorización del operador.
2. Durante el despacho bloquea la fila de campaña para serializar solicitudes concurrentes en PostgreSQL.
3. Selecciona participantes activos con consentimiento y dominio configurado.
4. Crea resultados únicos y una outbox persistente; guarda únicamente el hash del token en resultados. El texto del mensaje de la outbox contiene el enlace educativo.
5. Envía por SMTP y marca la entrega; la outbox pendiente puede reintentarse. Cada mensaje se bloquea durante el envío para evitar trabajadores simultáneos sobre la misma fila. Antes de cada intento se vuelven a comprobar autorización, consentimiento, cuenta activa, destinatario y dominio: si cambiaron, se cancela el mensaje pendiente.
6. La página educativa registra la interacción mediante POST; el GET no altera resultados. Los eventos repetidos conservan un único timestamp por tipo.
7. El dashboard calcula tasas a partir de entregas, sin contar correos pendientes en el denominador. Un participante puede hacer clic y también reportar; no son eventos mutuamente excluyentes.

SMTP no ofrece una transacción atómica con PostgreSQL. Una interrupción después de aceptar el mensaje y antes de confirmar la base podría causar un duplicado al reintentar. El mecanismo garantiza idempotencia en solicitudes normales, no entrega exactamente una vez ante cualquier fallo de infraestructura.

## Sesiones, permisos y auditoría

Se utiliza PBKDF2-HMAC-SHA256 con sal aleatoria y 600000 iteraciones. Las sesiones son secretos opacos aleatorios con hash en base de datos, cookie HttpOnly/SameSite Strict, vencimiento absoluto y timeout por inactividad. Cerrar sesión elimina la sesión; cambiar contraseña o rol, o desactivar la cuenta, revoca las sesiones afectadas. La recuperación usa un token de un solo uso de veinte minutos enviado al SMTP configurado.

Los permisos se comprueban en cada endpoint, independientemente de los botones visibles. Los inicios fallidos tienen límite por IP en memoria; el servidor local usa un único proceso. Las escrituras JSON controlan Origin; las páginas educativas no contienen formularios de credenciales. El backend añade cabeceras de contenido, aislamiento de frames y una política CSP.

Cada operación relevante crea una bitácora con actor, rol, IP, sesión parcial, acción, módulo, resultado y fecha. Las entradas y salidas de módulos se registran desde React. Un cierre abrupto no puede proporcionar una hora exacta de salida; la validez operativa de sesión termina por inactividad. No se fabrican eventos de salida exacta. Los triggers SQL impiden UPDATE/DELETE normales sobre la bitácora; un administrador con acceso de propietario a PostgreSQL aún puede alterar el esquema. No se afirma una garantía criptográfica de inmutabilidad.

## API

El contrato ejecutable completo se consulta en `/docs` y `/openapi.json`. Principales grupos:

| Ruta | Propósito | Autorización |
| --- | --- | --- |
| `/api/auth/*` | Inicio, cierre, identidad y recuperación | Sesión o token según operación |
| `/api/dashboard` | Indicadores y filtros | `dashboard:read` |
| `/api/departments` | Áreas | Sesión; escritura `participants:write` |
| `/api/participants/*` | Gestión e historial | `participants:read/write` |
| `/api/templates/*` | Plantillas y generación | `templates:read/write` |
| `/api/campaigns/*` | Creación, ejecución y cierre | `campaigns:read/write` |
| `/api/automation/tick` | Despacho de campañas programadas | Header `x-automation-key` |
| `/learn/{token}` | Contenido educativo | Token aleatorio; sin mutaciones GET |
| `/api/tracking` | Clic o reporte | Token aleatorio; solo tipos permitidos |
| `/api/reports/*` | Historial y archivos | `reports:read/export` |
| `/api/audit/*` | Consulta y CSV | `audit:read`; CSV también `reports:export` |
| `/api/users`, `/api/roles` | Cuentas y RBAC | `users:manage` |
| `/api/settings/*` | Estado, reintento y retención | `settings:manage` |

## Retención

El valor por defecto es 180 días. La acción explícita del administrador elimina resultados y mensajes de campañas cerradas anteriores al límite, además de sesiones/tokens vencidos. Conserva las campañas agregadas y la bitácora. La interfaz pide confirmación antes de aplicar la eliminación. La recuperación de resultados eliminados depende de un respaldo previo. Los enlaces educativos expiran a los noventa días.
