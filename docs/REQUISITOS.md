# Requisitos y decisiones

El usuario solicitó escanear los adjuntos y desplegar la aplicación. Los documentos se trataron como especificaciones funcionales y técnicas, no como permisos independientes para contactar destinatarios, publicar en Internet o ejecutar instrucciones arbitrarias. No se modificaron los originales de Downloads.

## Procedencia del alcance

| Fuente | Requisito | Entrega |
| --- | --- | --- |
| Caso 13 | Campañas adaptativas, dificultad e historial | Campañas, plantillas y reglas por área usando resultados históricos agregados |
| Caso 13 | Dashboard por área con tendencia | Gráfico mensual, comparación de áreas, indicadores y riesgo reciente |
| Caso 13 | Envío, clics y reportes | SMTP Mailpit, tokens individuales y eventos educativos |
| Caso 13 | PostgreSQL y bitácora | Esquema relacional, migraciones y auditoría con triggers |
| Caso 13 | Automatización n8n | Flujo importable para campañas con fecha de ejecución |
| Caso 13 | LangFlow | Flujo oficial adaptado y conector REST; pendiente proveedor real |
| Prompt técnico | FastAPI, SQLAlchemy, Alembic y Pydantic | Backend modular con validación y OpenAPI |
| Prompt técnico | React, TypeScript, Vite y Tailwind | Panel responsive con gráficos, tablas y formularios |
| Prompt técnico | Autenticación y roles ampliables | Sesiones, recuperación, usuarios y permisos normalizados |
| Prompt técnico | Reportes PDF, Word y Excel | Archivos reales gerenciales y operacionales con filtros e historial |
| Prompt técnico | Docker Compose y configuración | Dockerfile multi-stage, Compose y `.env.example` |
| Mejora de implementación | Captura local de correos | Mailpit sin contactos a destinatarios externos |
| Mejora de implementación | Integridad de métricas | GET de escáneres no suma clics; POST explícito e idempotente |
| Mejora de implementación | Recuperación de envíos | Outbox persistente y reintentos manuales/automatizados |
| Mejora de implementación | Aislamiento del equipo | PostgreSQL independiente del servidor existente y puertos de loopback |

## Actores

Superadministrador: cuentas, roles, configuración y operaciones. Administrador de seguridad: campañas, participantes, plantillas, reportes y ajustes, sin administrar cuentas. Auditor: consulta y exportación con bitácora. Consulta: dashboard, campañas e historial de reportes, sin exportación ni lectura de datos personales de participantes. Participante: interacción educativa mediante enlace individual sin cuenta de administración. n8n: ejecutor con clave independiente que no puede administrar usuarios ni plantillas.

## Fases materializadas

1. Análisis y decisiones: este documento y `ARQUITECTURA.md`.
2. Persistencia: modelos, relaciones, índices y migraciones Alembic.
3. Backend: autenticación, autorización, administración, campañas, generación y seguimiento.
4. Frontend: navegación, resumen, tablas, formularios y estados de error.
5. Integraciones: SMTP local, flujo n8n, conectores LangChain/LangFlow y export LangFlow.
6. Reportes y auditoría: tres formatos, gráficos, historial y eventos de navegación.
7. Validación y despliegue: pruebas aisladas, PostgreSQL real y recorrido SMTP contra el servidor local.

## Decisiones ante requisitos abiertos

Se eligió un entorno académico de una sola organización, datos ficticios y dominios cerrados por defecto. No se configuraron destinatarios reales. La generación externa recibe únicamente contexto agregado por área y dificultad. El contenido se personaliza con nombre y área durante el envío local. No se implementa un modelo predictivo individual ni se afirma que el generador de reglas sea inteligencia artificial generativa.

Las tablas de usuarios administran el acceso al panel, mientras que participantes representa a las personas incluidas en simulaciones: son responsabilidades distintas. El componente responsable de reglas es FastAPI; n8n no duplica consultas directas ni escribe resultados en PostgreSQL por su cuenta.

Los módulos adicionales de participantes/áreas, plantillas, configuración y outbox son necesarios para consentimiento, contexto de generación y recuperación de envíos. La retención y los scripts de respaldo permiten controlar el ciclo de vida de resultados sin ofrecer una restauración destructiva desde la web.

## Requisitos del prompt fuera de esta versión

No están terminados la creación mensual automática de campañas nuevas, la programación de reportes, las notificaciones externas, un calendario visual independiente, un panel de restauración, GoPhish opcional, SSO, multiorganización, ni una evaluación semántica avanzada del contenido por otro modelo. La validación textual actual es una barrera básica y debe complementarse con revisión humana de plantillas antes de habilitar SMTP externo.

LangFlow/LLM requieren credenciales y una prueba real con el proveedor elegido. Compose se entrega sin afirmar que haya arrancado en este equipo. La versión inicial desplegada sí permite iniciar sesión, gestionar cuentas/permisos y participantes, crear/programar campañas, generar plantillas locales, ejecutar envíos de laboratorio, registrar interacciones, ver indicadores, exportar tres formatos y consultar auditoría.
