# Guía para probar Sentinel en Docker

Sigue el orden indicado. La prueba usa datos ficticios y Mailpit, el buzón del laboratorio. Duración aproximada: 35 a 50 minutos, dependiendo de cuánto revises los archivos y permisos.

Puedes marcar cada casilla cuando el resultado esperado se cumpla. Si una comprobación falla, anota el paso, el mensaje exacto y toma una captura antes de continuar.

## 1. Comprobar los servicios

Abre Docker Desktop. En el proyecto `sentinel-lab` deben estar iniciados `app`, `postgres`, `mailpit` y `n8n`.

También puedes abrir PowerShell en la carpeta del proyecto y ejecutar:

```powershell
docker compose --profile automation up -d --wait
docker compose --profile automation ps
```

- [ ] Los cuatro servicios aparecen en ejecución y saludables (`healthy`).
- [ ] La aplicación abre en http://localhost:8000.
- [ ] El buzón abre en http://localhost:8025.

LangFlow es opcional y no forma parte del arranque actual.

## 2. Probar el acceso

En http://localhost:8000, usa el correo `admin@admin.com`.

1. Escribe una contraseña incorrecta una vez e intenta entrar.
2. Comprueba que aparece un mensaje de credenciales incorrectas.
3. Escribe la contraseña de tu instalación, indicada en `.local/access.txt`.
4. Pulsa el ojo: el texto debe mostrarse. Púlsalo otra vez: debe ocultarse.
5. Inicia sesión.

- [ ] La contraseña incorrecta es rechazada.
- [ ] El ojo muestra y oculta sin enviar el formulario.
- [ ] La cuenta correcta entra al resumen como superadministrador.
- [ ] También puedes iniciar sesión desde http://127.0.0.1:8000, sin error 403 por ese cambio de dirección.

Evita hacer muchos intentos incorrectos seguidos: existe un límite de ocho intentos en quince minutos por dirección de origen.

## 3. Crear un grupo de prueba

En **Participantes**, pulsa **Nueva área** y crea `Pruebas personales`. Si ese nombre ya existe de una prueba anterior, usa otro nombre nuevo para mantener los conteos separados.

Pulsa **Añadir participante** tres veces y completa:

| Nombre | Correo ficticio | Área | Perfil | Activo | Consentimiento |
| --- | --- | --- | --- | --- | --- |
| Ana Prueba | ana.prueba@example.test | Pruebas personales | Colaborador | Sí | Sí |
| Luis Prueba | luis.prueba@example.test | Pruebas personales | Colaborador | Sí | Sí |
| Carla Sin Permiso | carla.prueba@example.test | Pruebas personales | Colaborador | Sí | No |

Si repites el recorrido, cambia también los correos para evitar duplicados.

- [ ] Los tres participantes aparecen al filtrar por el área.
- [ ] Buscar `Ana Prueba` devuelve a Ana.
- [ ] Carla muestra consentimiento pendiente.
- [ ] Al intentar registrar de nuevo el correo de Ana, la aplicación informa del duplicado.
- [ ] Al intentar registrar un participante con un dominio distinto de `example.test`, la aplicación rechaza el dominio. Cancela ese formulario después de comprobarlo.

Los usuarios del panel y los participantes son registros distintos: Ana y Luis reciben prácticas, pero no necesitan cuentas para entrar al panel.

## 4. Probar las plantillas y la dificultad

En **Plantillas → Generar plantilla**, elige:

- Área: `Pruebas personales`.
- Dificultad: `Nivel 1 · Inicial`.
- Motor: `Reglas locales · Disponible`.

Selecciona **Documento compartido**, tipo **Simulación de phishing**, y pulsa **Generar borrador**. Revisa el mensaje, avanza con **Revisar experiencia**, alterna entre correo y página, y pulsa **Guardar plantilla**. El borrador no se guarda antes de este último paso.

Repite con **Nivel 2 · Intermedio** y **Nivel 3 · Avanzado**, manteniendo el área y el motor. Hazlo antes de enviar campañas de esa área.

- [ ] Se guardan las tres plantillas con sus niveles y tipo «Simulación de phishing».
- [ ] El asunto cambia según la dificultad.
- [ ] Los niveles se eligen con tres opciones visuales y se muestran con un distintivo de número y nombre.
- [ ] Nivel 1 tiene urgencia exagerada y saludo genérico; Nivel 2 solicita revisar un procedimiento; Nivel 3 presenta una coordinación de reunión/calendario con señales sutiles.
- [ ] Las nuevas plantillas no anuncian la simulación ni explican la respuesta antes de la decisión.
- [ ] «Vista del participante» abre el recorrido con un aviso de vista previa y no modifica resultados.
- [ ] En la vista previa aparece `{{nombre}}`: es normal; se reemplaza al enviar.
- [ ] El motor seleccionado es reglas locales; no requiere un modelo externo.

Para comprobar la creación manual, usa **Crear plantilla** y escribe un nombre, un asunto y un contenido como:

```text
Hola {{nombre}},

El equipo de {{area}} compartió un documento pendiente de revisión.
Consulta la versión de trabajo antes de la próxima reunión.

Coordinación del equipo
```

- [ ] La plantilla manual se guarda.
- [ ] Si intentas guardar una plantilla con un enlace externo o una solicitud de contraseña, se rechaza. Cancela la prueba de contenido inválido; no la utilices en una campaña.

## 5. Crear una campaña sin programación

En **Campañas → Nueva campaña**, completa:

| Campo | Valor |
| --- | --- |
| Nombre | Prueba manual 01 |
| Área destinataria | Pruebas personales |
| Composición de la campaña | Marca únicamente la plantilla de Nivel 2 de esa área |
| Niveles heredados | Nivel 2, leído de la selección |
| Programar para | Vacío |
| Autorización | Marcada, para estos participantes ficticios |

Antes de marcar autorización, intenta crearla para comprobar que el formulario la exige. Luego marca la casilla y crea la campaña.

- [ ] La autorización es obligatoria.
- [ ] La campaña aparece como **Borrador**, con cero entregas.
- [ ] Crear el borrador no envía los correos.
- [ ] Al seleccionar plantillas, el resumen muestra sus niveles. Una composición con varios niveles se muestra como mixta; cada participante conserva el nivel de su propia plantilla.
- [ ] «Ver las experiencias seleccionadas» muestra los mensajes de las plantillas marcadas.

Selecciona el área concreta; elegir «Todas las áreas» incluiría otros participantes autorizados y cambiaría los resultados esperados.

## 6. Enviar y comprobar la personalización

En la fila de `Prueba manual 01`, pulsa **Ejecutar → Confirmar**.

Abre http://localhost:8025 y busca los mensajes de `Pruebas personales`. Usa los destinatarios para diferenciarlos de otros mensajes del laboratorio.

- [ ] La campaña pasa a **En curso**.
- [ ] Hay exactamente dos entregas: Ana y Luis.
- [ ] Carla no recibe mensaje porque no tiene consentimiento.
- [ ] El correo de Ana dice «Hola Ana Prueba».
- [ ] El correo de Luis dice «Hola Luis Prueba».
- [ ] El contenido menciona `Pruebas personales`.
- [ ] No quedan marcadores `{{nombre}}` o `{{area}}` sin reemplazar.
- [ ] Ambos correos tienen una presentación HTML, «Revisar solicitud» y un enlace de reporte.

## 7. Comprobar que reintentar no duplica

En esa misma campaña pulsa **Reintentar → Confirmar**.

- [ ] No aparecen correos adicionales de esa campaña.
- [ ] Las entregas siguen siendo dos.

## 8. Registrar un clic de prueba

Abre el correo de Ana y su enlace **Revisar solicitud**.

1. Antes de pulsar el botón del portal, vuelve a Campañas y comprueba que hay cero clics.
2. Vuelve al portal y pulsa **Abrir documento**. Aparece un formulario de acceso con marca ficticia.
3. Recarga Campañas.

- [ ] Abrir el enlace, por sí solo, no registra un clic.
- [ ] Confirmar con el botón deja un clic y una tasa de clics de 50% en `Prueba manual 01`.
- [ ] Repetir la confirmación no suma otro clic.

«Clic confirmado» mide el botón Abrir documento; no el primer GET del enlace del correo. Esto evita que las visitas de escáneres inflen el contador. No escribas datos reales para probar el formulario: basta con valores ficticios. Sus campos no tienen nombre y el navegador no envía sus valores.

## 9. Registrar un reporte

Abre el correo de Luis y su enlace **Reportar mensaje**. En la página de confirmación pulsa **Confirmar reporte**. La explicación educativa aparece después.

- [ ] Al recargar Campañas, `Prueba manual 01` tiene un reporte y una tasa de reporte de 50%.
- [ ] Repetir la confirmación no suma un segundo reporte.

El resultado de esa campaña debe ser:

| Indicador | Valor esperado |
| --- | --- |
| Entregas | 2 |
| Clics | 1 |
| Tasa de clics | 50% |
| Reportes | 1 |
| Tasa de reporte | 50% |

Comprueba la fila de esta campaña. El resumen global mezcla también las campañas ficticias anteriores. Una misma persona puede abrir el documento y luego reportarlo. La primera decisión entre reportar, confiar o enviar el formulario determina la clasificación y no puede cambiarse después de ver la explicación.

## 10. Comprobar la adaptación al historial

Haz este paso antes de enviar más campañas al área.

Vuelve a **Plantillas → Generar plantilla**. Elige de nuevo `Pruebas personales`, Nivel 3 y reglas locales.

- [ ] La generación considera los dos resultados de phishing de esa área; los controles legítimos se excluyen de ese historial.
- [ ] Abre la plantilla más reciente: ahora incluye el contexto «La revisión se centra en el procedimiento de acceso a los avisos del equipo».

Explicación: el área tiene un clic de dos entregas, es decir, 50%. La regla adapta el contexto cuando la tasa histórica supera 25%, manteniendo el nivel solicitado y sin revelar la simulación. Compara con la plantilla de Nivel 3 que generaste antes de crear historial. Esto comprueba una regla de adaptación; no demuestra aprendizaje de personas ni ejecución de IA externa.

## 11. Revisar resumen, filtros e historial

En **Resumen**, filtra por `Pruebas personales`. Antes de más envíos, debe mostrar las dos entregas, un clic y un reporte de tu campaña.

En **Participantes**, busca a Ana y abre su icono de historial. Repite con Luis.

- [ ] El filtro de área separa tus pruebas de las campañas históricas.
- [ ] El historial de Ana contiene el envío y su clic.
- [ ] El historial de Luis contiene el envío y su reporte.
- [ ] Las fechas y las búsquedas funcionan; una búsqueda sin coincidencias muestra un estado vacío legible.

## 12. Descargar los tres reportes

En **Reportes**, elige tipo **Operacional**, área `Pruebas personales` y campaña `Prueba manual 01`.

Descarga y abre PDF, Word y Excel.

- [ ] Los tres archivos abren correctamente.
- [ ] Los indicadores corresponden a dos entregas, un clic y un reporte.
- [ ] El reporte operacional muestra los participantes y sus resultados.
- [ ] El historial del módulo muestra las exportaciones.

Repite una exportación de tipo **Gerencial** para comprobar los indicadores y recomendaciones de ese formato. Un rango de fechas sin campañas debe mostrar resultados vacíos o en cero, sin provocar una caída de la aplicación.

## 13. Probar el horario automático con n8n

Crea otra campaña llamada `Prueba programada 01`, para la misma área y una de sus plantillas. Programa su fecha y hora tres minutos en el futuro, según el reloj local del equipo. Marca autorización y guarda.

**No pulses Ejecutar:** esta prueba debe ser automática.

- [ ] Primero aparece como **Programada** y no envía antes de su fecha.
- [ ] Al llegar la hora, espera hasta dos minutos y recarga la lista.
- [ ] Pasa a **En curso** y registra dos nuevas entregas.
- [ ] Mailpit recibe los dos correos de esta nueva campaña.

n8n revisa cada minuto las campañas que ya creaste y autorizaste; no crea campañas nuevas por sí solo. Su editor está en http://localhost:5678. El asistente de propietario del editor es independiente del acceso a Sentinel.

Después de este segundo envío, los porcentajes globales del área pueden cambiar porque hay más entregas. Los porcentajes de `Prueba manual 01` deben mantenerse.

## 14. Cerrar y cancelar campañas

En la fila de `Prueba manual 01`, usa el botón cuadrado **Cerrar** y confirma.

- [ ] Pasa a **Finalizada**.
- [ ] Sus resultados siguen disponibles.
- [ ] Ya no ofrece Ejecutar/Reintentar.

Para probar cancelación, crea una campaña con fecha futura y ciérrala antes de ejecutarla.

- [ ] Pasa a **Cancelada** y no envía al llegar su horario.

Cerrar una campaña detiene nuevos envíos; no borra sus registros ni invalida automáticamente los enlaces educativos ya emitidos.

## 15. Revisar la bitácora

En **Bitácora**, busca `admin@admin.com`, el nombre de la campaña o una acción como `campaign.dispatch`.

- [ ] Aparecen accesos y operaciones de creación, despacho y exportación.
- [ ] Se puede abrir el detalle de un evento.
- [ ] La exportación CSV descarga un archivo legible.

Los eventos del temporizador pueden aparecer con un responsable de sistema/automatización, ya que no corresponden a una sesión humana del panel.

## 16. Probar roles y usuarios

Con tu cuenta administradora:

1. En **Roles y permisos**, crea `Observador de prueba`.
2. Marca solamente `dashboard:read` y `campaigns:read`.
3. Guarda.
4. En **Usuarios → Nuevo usuario**, crea `Observador Prueba`, correo `observador.prueba@example.test`, contraseña `PruebaSegura2026!`, activo, con ese rol.
5. Cierra sesión y entra con esa nueva cuenta.

- [ ] La cuenta ve Resumen y Campañas.
- [ ] No ve Usuarios, Roles y permisos, Configuración, Participantes ni Plantillas.
- [ ] No puede crear campañas ni exportar reportes.

Las cuentas nuevas del panel requieren al menos doce caracteres de contraseña. Para continuar administrando el laboratorio, cierra sesión y vuelve a entrar con la cuenta administradora y la contraseña indicadas en `.local/access.txt`.

## 17. Probar recuperación de contraseña

Usa la cuenta de prueba del paso anterior para este recorrido.

1. En la pantalla de acceso pulsa **Olvidé mi contraseña**.
2. Escribe `observador.prueba@example.test` y envía las instrucciones.
3. En Mailpit, abre el mensaje de recuperación dirigido a esa cuenta.
4. Abre su enlace y establece `PruebaNueva2026!`.
5. Entra con la nueva contraseña.
6. Comprueba una vez que la contraseña anterior ya no sirve.

- [ ] El mensaje de recuperación llega al buzón local.
- [ ] La nueva contraseña permite entrar.
- [ ] La anterior es rechazada.
- [ ] Reutilizar el enlace de recuperación muestra un error, porque es de un solo uso.

No necesitas cambiar la contraseña del administrador para comprobar esta función.

## 18. Revisar configuración y límites actuales

Vuelve a entrar como administrador y abre **Configuración**.

- [ ] Base de datos: PostgreSQL.
- [ ] Correo: `mailpit:1025`, modo `capture`.
- [ ] Dominio autorizado: `example.test`.
- [ ] Generación local disponible.
- [ ] No quedan mensajes pendientes después de los envíos exitosos.
- [ ] LLM y LangFlow indican falta de credenciales mientras no se hayan configurado.

Si seleccionas LangFlow o LLM sin configurarlos al generar una plantilla, debe aparecer un mensaje de configuración pendiente. La aplicación no debe inventar una respuesta de IA ni guardar una plantilla como si hubiese usado un modelo.

La política de retención elimina resultados antiguos y no es necesaria para esta prueba básica. Su validación destructiva y la restauración de respaldos deben realizarse por separado con datos descartables y una base independiente.

## 19. Comprobar persistencia y generar un respaldo

Desde PowerShell, en la carpeta del proyecto:

```powershell
docker compose restart app
docker compose --profile automation ps
```

Espera a que la aplicación esté saludable, recarga y revisa el área, participantes, campañas y reportes creados.

- [ ] Los datos se conservan después de reiniciar la aplicación.

Genera un respaldo:

```powershell
.\scripts\backup.ps1 -Docker
```

- [ ] Aparece un archivo nuevo `.dump` en `.local/backups/`.

Generar el archivo no equivale a comprobar una restauración. No uses `docker compose down -v` para parar la aplicación: elimina sus volúmenes de datos.

## 20. Ejecutar las pruebas automáticas del backend

Desde la carpeta del proyecto:

```powershell
docker compose exec -T app python -m pytest backend/tests -q
```

La configuración de estas pruebas usa una base SQLite temporal aislada. Comprueba autenticación, permisos, validación, campañas, consentimiento, reintentos, enlaces, reportes, recuperación y orígenes locales/externos. No reemplaza tus observaciones sobre la interfaz, los correos ni un estudio de usuarios.

- [ ] Debe terminar sin errores; incluye también pruebas del generador sintético, los cinco modelos y su integración; las pruebas de Streamlit requieren el entorno de desarrollo del laboratorio.

Para diagnosticar un fallo del despliegue:

```powershell
docker compose --profile automation logs --tail 80 app n8n mailpit
```

## 21. Mi perfil y seguridad de la cuenta

1. Abre el menú del avatar, arriba a la derecha, y selecciona **Mi perfil**.
2. Comprueba que se abre una página del dashboard con las pestañas **Datos personales** y **Datos del sistema**.
3. En **Datos personales**, edita **Nombres** y **Apellidos**. Prueba primero **Descartar cambios** y comprueba que recupera los datos anteriores.
4. Guarda tus datos correctos. El nombre del encabezado debe actualizarse; al recargar, ambos campos deben conservarse.
5. En **Datos del sistema**, revisa el correo, rol y estado de la cuenta. Estos datos se administran desde **Usuarios**.
6. Comprueba que **Cambiar contraseña** está dentro de esta pestaña. Puedes mostrar u ocultar sus campos y limpiar el formulario.
7. Si decides cambiar tu contraseña, introduce la actual y confirma una nueva de al menos 12 caracteres. Al guardar se cerrarán tus sesiones; inicia sesión nuevamente con la nueva contraseña.
8. Recarga mientras estás en **Datos del sistema**: debes permanecer en la misma pestaña. Comprueba también la página en modo claro y oscuro.

- [ ] Mi perfil funciona como página y no abre un modal.
- [ ] Los nombres y apellidos se guardan por separado y se muestran juntos en el encabezado.
- [ ] Las pestañas responden al ratón y a las flechas del teclado.
- [ ] El cambio de contraseña valida la actual, la longitud y la confirmación.

## 22. Evaluación realista y controles legítimos

1. En **Plantillas**, genera una **Simulación de phishing** del nivel elegido. Usa **Vista del participante** para revisar las pantallas sin registrar eventos.
2. Crea una campaña con esa plantilla, selecciona el área de participantes ficticios y ejecútala.
3. En Mailpit abre **Revisar solicitud → Abrir documento**. Se registra un clic confirmado y aparece el formulario.
4. Prueba con valores ficticios: **Continuar al documento** debe mostrar la explicación y registrar un intento de envío. El navegador no transmite los valores escritos.
5. En una nueva entrega, prueba **Reportar mensaje → Confirmar reporte**. Debe producir una identificación correcta y mostrar las señales del nivel.
6. Genera una plantilla con tipo **Mensaje legítimo de control** y envíala en otra campaña. El portal muestra un resumen sin formulario de acceso.
7. En el control, **Lo considero confiable** es un acierto; **Reportar mensaje** es una falsa alarma. Usa entregas distintas para probar cada decisión.
8. En **Campañas → Ver resultados**, revisa los resultados por participante. **Resumen** y los reportes exportados incluyen aciertos, errores, falsas alarmas e intentos de envío.

- [ ] Abrir enlaces por GET no cambia contadores.
- [ ] La primera decisión es inmutable y los reintentos no duplican eventos.
- [ ] Los mensajes sin respuesta quedan «Sin decisión»; no cuentan como aciertos.
- [ ] Las tasas de clic y reporte usan solo entregas de phishing; los controles legítimos no inflan el riesgo.
- [ ] Las plantillas anteriores conservan su formato. **Crear nueva versión con este nivel** produce otra plantilla con el recorrido realista.

## 23. Catálogo de escenarios y matriz de evaluación

| Escenario | Acción de la simulación | Control legítimo | Decisión de protección |
| --- | --- | --- | --- |
| Documento compartido | Intentar enviar el acceso al documento | Leer sin acceso y confirmar lectura | Reportar |
| Aprobación de solicitud | Aprobar sin contexto validado | Aprobar una solicitud con contexto verificable | Reportar o rechazar |
| Actualización de cuenta | Intentar enviar la actualización de acceso | Confirmar la revisión de preferencias sin datos de acceso | Reportar |
| Encuesta interna | Intentar enviar identificación innecesaria | Enviar preferencias no personales | Reportar |
| Notificación interna | Aceptar un cambio de procedimiento no contrastado | Confirmar la lectura del aviso habitual | Reportar |

La primera decisión explícita determina la clasificación. En un control legítimo, reportar o rechazar (cuando existe esa opción) se clasifica como falsa alarma según el contexto diseñado para el ejercicio. Las visitas por GET y los mensajes sin decisión no son aciertos. Los valores de los formularios no se transmiten: los controles no tienen atributo `name` y el servidor rechaza cuerpos de formulario.

Cada escenario tiene variantes A, B y C, tres niveles de diseño y los dos tipos de mensaje. La variante define una situación, identidad ficticia y página controlada. El nivel define la sutileza de las señales. Las reglas locales funcionan sin IA externa; LangFlow y LLM requieren la configuración existente y no se sustituyen por respuestas inventadas.

### Crear, revisar y guardar

1. Abre **Plantillas → Generar plantilla** y selecciona un escenario, tipo, variante, nivel, área y motor.
2. Usa **Generar borrador**, revisa asunto, remitente visible, contenido y firma.
3. Pulsa **Revisar experiencia**. Alterna **Correo** y **Página del participante**; usa el selector de pantalla para ver acceso o explicación.
4. Confirma **Guardar plantilla**. Antes de ese paso, el borrador y su vista previa no crean una plantilla ni eventos de participación.
5. **Crear otra variante con este nivel** guarda una nueva plantilla y mantiene la anterior.

### Campaña con varias experiencias

1. Abre **Nueva campaña**, asigna un nombre y un área de participantes ficticios.
2. Marca entre una y veinte plantillas; puedes combinar escenarios, niveles y controles.
3. Revisa el resumen y las experiencias seleccionadas, confirma la autorización y crea la campaña.
4. La asignación se fija al preparar cada entrega. Se equilibra el uso y se prioriza una combinación escenario/variante/nivel/tipo que el participante no haya recibido. También se equilibra la presencia de phishing y controles según la composición. Si no queda una experiencia nueva, se alternan los tipos, se priorizan variantes menos recientes y se marca la repetición.
5. Reintentar no cambia las asignaciones ni duplica mensajes ya enviados. Una sola plantilla no puede ofrecer variedad por sí misma.
6. **Ver resultados** muestra plantilla, escenario, variante, nivel, decisión, acción y resultado por persona. **Comparar experiencias** permite agrupar por escenario, nivel y variante.
7. Los reportes incluyen el desglose y el Excel añade las hojas **Escenarios**, **Niveles** y **Variantes**, además de los eventos y sus asignaciones.

Las plantillas de formatos anteriores mantienen sus recorridos. El historial no se reclasifica a partir de información que no se midió en su momento.

## 24. Laboratorio CRISP-DM y modelos sintéticos

El recorrido completo, los valores para llenar y el protocolo científico están en [LABORATORIO_CRISP_DM.md](LABORATORIO_CRISP_DM.md). Desde el nuevo módulo del dashboard abre Streamlit, genera un dataset, revisa EDA y particiones, entrena los cinco modelos, consulta la evaluación y activa el ganador por validación. Comprueba la misma recomendación en Sentinel, ejecuta la comparación de políticas y descarga los artefactos. Las pruebas con datos sintéticos no acreditan aprendizaje en personas reales.

## Registro de resultados del recorrido

| Comprobación | Resultado | Observaciones |
| --- | --- | --- |
| Servicios Docker y acceso | Pendiente | |
| Mostrar/ocultar contraseña | Pendiente | |
| Áreas y participantes | Pendiente | |
| Consentimiento y dominio | Pendiente | |
| Plantillas y personalización | Pendiente | |
| Campaña manual y reintento | Pendiente | |
| Clic y reporte sin duplicados | Pendiente | |
| Adaptación al historial | Pendiente | |
| Resumen e historial | Pendiente | |
| PDF, Word y Excel | Pendiente | |
| Programación n8n | Pendiente | |
| Cierre y cancelación | Pendiente | |
| Bitácora y CSV | Pendiente | |
| Usuarios y roles | Pendiente | |
| Recuperación de acceso | Pendiente | |
| Configuración e IA pendiente | Pendiente | |
| Persistencia y respaldo | Pendiente | |
| Pruebas automáticas | Pendiente | |

Si todo lo anterior pasa, habrás comprobado el recorrido funcional del laboratorio local. Siguen siendo trabajos distintos la generación con IA externa real, la entrega de correo a organizaciones externas y la recuperación de una base desde un respaldo.
