# Simulaciones de phishing adaptativas asistidas por inteligencia artificial para la concientización organizacional

## Diseño de una plataforma y evaluación reproducible con datos sintéticos

### Resumen

**Contexto:** La formación mediante phishing simulado presenta resultados heterogéneos, y una disminución de clics no demuestra por sí misma una mejora en la detección. **Objetivo:** Diseñar y examinar una plataforma de simulaciones adaptativas con conectores de inteligencia artificial, y evaluar un protocolo de medición mediante un escenario explícitamente sintético. **Método:** Se combinaron investigación de diseño, inspección de 46 archivos del artefacto Sentinel y análisis de un conjunto generado con semilla fija: 600 perfiles ficticios, dos condiciones, cinco áreas y siete momentos, equivalentes a 8 400 registros de mensajes de phishing y legítimos. Se estimaron reportes sin clic, falsas alarmas, exactitud balanceada y discriminabilidad; se aplicaron bootstrap por perfil, regresión logística con covarianza agrupada y 3 000 réplicas Monte Carlo distribuidas en seis escenarios. **Resultados:** En el escenario base, al sexto mes simulado, el reporte sin clic alcanzó 62,0% en la condición adaptativa y 36,7% en la estática: diferencia de 25,3 puntos porcentuales, intervalo bootstrap del 95% de 17,7 a 32,7; razón de riesgos de 1,69. Las falsas alarmas fueron 3,7% y 5,7%, respectivamente, sin diferencia concluyente. Los registros técnicos documentan 16 pruebas satisfactorias y dos campañas locales de diez mensajes cada una. **Conclusión:** El artefacto permite instrumentar simulaciones autorizadas y el protocolo distingue protección, reporte y falsas alarmas. Los contrastes sintéticos reflejan ventajas programadas en el generador y no prueban eficacia educativa ni superioridad de un modelo de inteligencia artificial; esta última requiere una evaluación prospectiva independiente.

**Palabras clave:** seguridad utilizable; aprendizaje personalizado; reporte de incidentes; discriminación de señales; investigación de diseño; evaluación longitudinal.

### Abstract

**Background:** Simulated phishing training yields heterogeneous findings, and fewer clicks alone do not establish improved detection. **Objective:** To design and examine an adaptive simulation platform with artificial intelligence connectors and evaluate a measurement protocol using an explicitly synthetic scenario. **Methods:** Design science and inspection of 46 Sentinel artifact files were combined with a fixed-seed dataset comprising 600 fictional profiles, two conditions, five departments, and seven assessment points, yielding 8,400 phishing and benign message records. Outcomes included reporting without clicking, false alarms, balanced accuracy, and discriminability. Analyses used participant-level stratified bootstrap, logistic regression with cluster-robust covariance, and 3,000 Monte Carlo replications across six scenarios. **Results:** At simulated month six, reporting without clicking reached 62.0% under the adaptive condition versus 36.7% under the static condition: a 25.3-percentage-point difference, with a 95% bootstrap interval of 17.7–32.7, and a risk ratio of 1.69. False-alarm rates were 3.7% and 5.7%, respectively, without a conclusive difference. Technical records documented 16 successful tests and two local campaigns of ten messages each. **Conclusions:** The artifact supports authorized simulation instrumentation, while the protocol separates protective behavior, reporting, and false alarms. Synthetic contrasts express learning advantages specified in the generator; they do not establish educational efficacy or superiority of an artificial intelligence model. An independent prospective evaluation remains necessary.

**Keywords:** usable security; personalized learning; incident reporting; signal discrimination; design science research; longitudinal evaluation.

## 1 Introducción

El phishing es un problema sociotécnico: los mecanismos de filtrado y autenticación conviven con decisiones humanas sobre mensajes que pueden parecer legítimos. La investigación temprana mostró que las señales visuales de confianza no siempre se interpretan correctamente y que incluso usuarios experimentados pueden equivocarse frente a interfaces engañosas (Dhamija et al., 2006). Por ello, una intervención de concientización debe examinar conductas observables en contextos definidos, sin reducir la seguridad a una característica individual ni trasladar toda la responsabilidad al destinatario.

Las simulaciones organizacionales permiten ensayar el reconocimiento y el reporte en condiciones controladas. Sin embargo, la intuición de que una exposición reiterada genera aprendizaje no sustituye la evaluación. Los primeros trabajos de formación contextual incorporaron retroalimentación durante la actividad laboral (Kumaraguru et al., 2009), mientras estudios de mayor escala han cuestionado que las modalidades habituales produzcan mejoras sostenidas. En particular, Ho et al. (2025) encontraron beneficios prácticos limitados en una evaluación aleatorizada de formación anual y entrenamiento integrado. Esa evidencia exige contrastar intervenciones frente a comparadores y no interpretar automáticamente una tendencia descendente como éxito pedagógico.

La inteligencia artificial generativa amplía el espacio de personalización, pero también modifica la amenaza. Czybik et al. (2026) mostraron que la personalización automatizada puede incrementar la susceptibilidad frente a mensajes dirigidos. El resultado justifica estudiar defensas sensibles al contexto; no demuestra que utilizar la misma tecnología para entrenar personas sea eficaz. Capacidad de generar un mensaje, realismo percibido y aprendizaje transferible son constructos distintos. Su evaluación requiere métricas y diseños igualmente distintos.

La dificultad introduce un problema adicional. Un mensaje alineado con las tareas del destinatario puede provocar más interacciones aunque el nivel de conocimiento no haya disminuido. La Phish Scale propone contextualizar las tasas mediante señales del mensaje y pertinencia de su premisa (Steves et al., 2020). Si un sistema modifica simultáneamente el contenido, las pistas educativas y la dificultad, el descenso de clics puede reflejar una prueba más fácil. Tampoco la ausencia de clic permite distinguir reconocimiento, falta de atención, bloqueo técnico o ausencia de entrega.

Aunque se han estudiado la formación integrada y la personalización de mensajes, permanece abierta la evaluación trazable de una plataforma adaptativa cuando la implementación disponible y las afirmaciones sobre aprendizaje pertenecen a niveles de evidencia diferentes. Esta limitación importa porque un dashboard funcional puede generar una apariencia de eficacia sin contar con un experimento en usuarios. El presente trabajo aborda esa brecha mediante un artefacto local auditable y un protocolo reproducible que separa comprobación técnica, supuestos de simulación y futuras inferencias empíricas.

El objetivo general es diseñar y caracterizar una plataforma de simulaciones adaptativas asistidas por IA para la concientización organizacional, y estudiar cómo medir su beneficio hipotético sin confundir clic, reporte y falsas alarmas. Se plantean tres preguntas. PI1: ¿qué capacidades están implementadas y verificadas en el despliegue examinado? PI2: ¿qué diferencias de comportamiento produce un escenario de aprendizaje explícitamente supuesto frente a una condición estática? PI3: ¿cómo cambian las conclusiones analíticas al eliminar la ventaja programada o introducir pérdidas de seguimiento?

Las contribuciones son: una delimitación verificable entre adaptación por reglas e integración generativa; una operacionalización conjunta de reporte sin clic y discriminación entre mensajes maliciosos y legítimos; y un paquete de simulación con semilla fija, datos, estimadores y análisis de sensibilidad. La contribución es de diseño e instrumentación metodológica. No se presenta un ensayo con empleados, una demostración causal de aprendizaje ni una comparación ejecutada entre modelos generativos comerciales.

## 2 Antecedentes y marco analítico

### 2.1 De la exposición al aprendizaje verificable

La formación integrada ofrece una oportunidad de retroalimentación cercana a la decisión que la motiva. Kumaraguru et al. (2009) proporcionaron evidencia temprana sobre ese enfoque en un entorno real. Su valor metodológico consiste en vincular intervención y conducta; su alcance no permite trasladar el efecto a cualquier organización, contenido o duración. En contraste, el estudio longitudinal de Lain et al. (2022) encontró que la exposición y la formación habitual no garantizaban una reducción de susceptibilidad, y destacó el valor operativo del reporte colectivo. Ambas perspectivas aconsejan examinar mecanismos y contexto en lugar de asumir un efecto universal del entrenamiento.

La evidencia reciente mantiene esa cautela. La evaluación de Ho et al. (2025), realizada en una organización sanitaria con más de 19 500 trabajadores durante ocho meses, distinguió la formación anual de la intervención posterior a simulaciones. Rozema y Davis (2026) reprodujeron la evaluación de modalidades de entrenamiento y contextualizaron sus resultados mediante dificultad estandarizada. Sus hallazgos no justifican abandonar toda formación, pero sí cuestionan que la asistencia o la repetición de campañas constituyan indicadores suficientes de aprendizaje. La Tabla 1 resume las diferencias que resultan pertinentes para este estudio.

[TABLA:1]

### 2.2 Personalización y dificultad como factores separables

Una plantilla puede personalizarse por área sin adaptar su dificultad al historial; de manera inversa, puede variar su dificultad sin incorporar un modelo generativo. La Phish Scale y su guía de aplicación ofrecen un lenguaje más específico para caracterizar pistas y alineación contextual (Steves et al., 2020; Dawkins & Jacobs, 2023). En consecuencia, los niveles ordinales uno a tres del artefacto examinado deben interpretarse como etiquetas de implementación, no como una calibración ya validada de esa escala.

El estudio de Czybik et al. (2026) añade evidencia sobre el riesgo de mensajes personalizados con modelos de lenguaje, pero evalúa persuasión ofensiva, no mejora educativa. Usarlo como prueba de eficacia de la capacitación sería una inversión injustificada del sentido de su resultado. Para una defensa adaptativa, la pregunta relevante es si la intervención aumenta el reporte pertinente sin elevar de manera inaceptable la clasificación de mensajes legítimos como sospechosos. Esa distinción orienta el desenlace primario y el conjunto de métricas del presente trabajo.

### 2.3 Investigación de diseño y transparencia del escenario

La investigación de diseño permite relacionar un problema organizacional con un artefacto y una evaluación delimitada, en lugar de equiparar construcción y validación (Peffers et al., 2007). Aquí la evaluación técnica examina si el sistema registra y procesa acciones; la simulación explora el comportamiento de un protocolo analítico bajo supuestos conocidos. Se adopta la estructura ADEMP —objetivos, mecanismos de generación, estimandos, métodos y medidas de desempeño— para especificar la simulación y su incertidumbre Monte Carlo (Morris et al., 2019).

Esta elección evita presentar números supuestos como observaciones de una organización. Las dos condiciones sintéticas representan un contraste de aprendizaje hipotético; no corresponden a dos productos desplegados ni a resultados de llamadas a un LLM. Un escenario favorable es útil para comprobar que el análisis recupera una ventaja introducida deliberadamente. El escenario nulo y las pérdidas de seguimiento son necesarios para examinar cuándo esa misma estrategia podría inducir interpretaciones erróneas.

## 3 Materiales y métodos

### 3.1 Diseño y fuentes de evidencia

El estudio combina inspección de un artefacto de software, revisión bibliográfica focalizada y simulación cuantitativa. La unidad de inspección fue el repositorio local de Sentinel, versión declarada 1.0.0. Se examinaron backend, modelos y validadores, frontend, pruebas, migraciones, configuración de despliegue, scripts y flujos. Un manifiesto registra ruta relativa, tamaño y SHA-256 de 46 archivos de implementación y documentación. No se extrajeron credenciales, archivos de entorno, bases personales ni datos de destinatarios reales.

Se distinguieron tres fuentes: código y configuración inspeccionados; evidencias técnicas registradas durante el despliegue local del 5 de noviembre de 2026; y un conjunto sintético independiente generado para este manuscrito. Las 50 identidades ficticias y las seis campañas de ejemplo incorporadas por el inicializador de la aplicación no se usaron para estimar aprendizaje. Sus tendencias estaban programadas y no constituyen una cohorte observacional. De igual forma, los eventos educativos de las campañas de verificación comprueban el recorrido funcional, no una capacidad humana de detección.

La revisión focalizada priorizó fuentes primarias de ACM, IEEE, USENIX, NIST y editoriales metodológicas, con fecha de consulta de 5 de noviembre de 2026. Se buscaron combinaciones de phishing, adaptive o personalized, large language models, awareness, training, reporting y difficulty; se verificaron DOI y metadatos con Crossref o las actas y páginas institucionales correspondientes. Se incluyeron estudios que evaluaran conducta, dificultad, personalización o métodos empleados. Se excluyeron afirmaciones comerciales y noticias como evidencia de eficacia. No se dispuso de acceso directo a Scopus o Web of Science y no se declara una revisión sistemática exhaustiva. Las ecuaciones propuestas para replicar la búsqueda en esas bases y el registro de fuentes se entregan como material complementario.

### 3.2 Artefacto y despliegue examinado

El frontend utiliza React, TypeScript y Vite, con Tailwind para estilos y Recharts para visualización. FastAPI concentra validación, permisos y reglas operativas; SQLAlchemy representa las entidades y Alembic aplica migraciones. PostgreSQL almacena usuarios, roles, permisos, áreas, participantes, plantillas, campañas, resultados, sesiones, recuperación de acceso, mensajes pendientes, auditoría y reportes. La Figura 1 distingue componentes comprobados de la integración generativa pendiente. La Tabla 2 presenta su alcance sin equiparar pruebas funcionales con eficacia educativa.

[FIGURA:1]

[TABLA:2]

El despliegue verificado se ejecutó nativamente en Windows: PostgreSQL 18 en una instancia independiente de loopback, FastAPI sirviendo el frontend construido, Mailpit como receptor SMTP y n8n 2.46.6. Las dependencias declaradas incluyen Python 3.12, FastAPI 0.162.0, SQLAlchemy 2.1.8 y Alembic 1.20.1. Docker Compose describe una alternativa con PostgreSQL 16 y servicios opcionales de automatización e IA; su configuración fue validada, pero los contenedores no arrancaron en el entorno documentado. Por tanto, no se afirma equivalencia operativa comprobada entre ambos despliegues.

La campaña exige autorización explícita y selecciona participantes activos, con consentimiento y dominio permitido. Los resultados son únicos por campaña y participante. Una cola persistente de salida conserva los mensajes pendientes, y la autorización se vuelve a comprobar antes del reintento. Los bloqueos de fila limitan el despacho concurrente de una misma entrada. La idempotencia observada cubre reintentos normales; no constituye una garantía de entrega exactamente una vez si SMTP acepta un mensaje y el proceso falla antes de confirmar la transacción en PostgreSQL.

### 3.3 Adaptación implementada e integración de IA

La función de generación local consulta resultados históricos por área y calcula clics y reportes agregados. El operador solicita un nivel entre uno y tres. La regla activa una pista educativa explícita si la tasa histórica de clics supera 25% o el nivel solicitado es uno. El nombre y el área se incorporan durante el envío. No existe en esta versión un modelo de aprendizaje por refuerzo, ajuste automático individual de dificultad ni clasificador predictivo entrenado con respuestas personales. Aunque el perfil se almacena, no se utiliza como variable de un modelo aprendido de adaptación.

Las rutas generativas alternativas invocan LangFlow o un modelo configurable mediante LangChain. Reciben contexto agregado por área y nivel, solicitan texto plano con asunto y cuerpo, y aplican validación de estructura, longitud, enlaces y ciertas solicitudes de información sensible. La configuración del conector directo fija temperatura 0,3. La versión y el proveedor efectivo del modelo, su comportamiento y su variabilidad no se midieron porque no se configuraron credenciales externas. La prueba de LangFlow empleó una respuesta simulada del servicio. Estas capacidades se describen como integración implementada, no como generación externa ejecutada ni validación semántica completa.

### 3.4 Instrumentación y definiciones de conducta

El sistema conserva fechas de aceptación SMTP, clic confirmado y reporte mediante tokens individuales cuyo hash se guarda en resultados. La visita GET a una página educativa no altera el conteo: la confirmación se registra mediante POST. Esta decisión reduce contaminación por escáneres automáticos, pero también cambia el constructo observado. El clic registrado corresponde a una interacción educativa confirmada después de que la página explica la simulación; no equivale al primer clic espontáneo en un correo engañoso. Además, aceptación SMTP no garantiza recepción efectiva en una bandeja de entrada. Ambos límites deben resolverse antes de un estudio naturalista.

Para el experimento computacional se generaron variables conductuales abstractas, sin enviar mensajes. C_it indica clic en un mensaje de phishing, R_it indica reporte, y A_it = R_it(1 − C_it) representa reporte sin clic. En los datos sintéticos, estas variables representan respuestas durante la exposición, independientemente de la página educativa del prototipo. El desenlace primario fue P(A_i6 = 1). La ausencia de clic no se denominó detección. Un usuario puede reportar después de hacer clic; esa acción contribuye a la sensibilidad de reporte, pero no al desenlace protector A.

Cada momento incluyó además una prueba de mensaje legítimo. Su reporte se definió como falsa alarma. La sensibilidad fue la proporción de mensajes de phishing reportados, y la especificidad, la proporción de legítimos no reportados. La exactitud balanceada se calculó como (sensibilidad + especificidad)/2. La discriminabilidad d′ se obtuvo mediante la diferencia entre cuantiles normales de la tasa de aciertos y de falsas alarmas, con corrección de 0,5 en cada conteo y una unidad en el denominador para evitar valores extremos (Hautus, 1995). No se interpretó como una característica estable de personas reales.

### 3.5 Cohorte sintética y mecanismo generador

Se generaron 600 perfiles, 300 por condición y 60 por área y condición, sin variables identificativas de personas. Cada perfil tuvo siete momentos: basal y meses abstractos uno a seis. En cada momento se creó un registro de phishing y uno legítimo: 4 200 de cada clase, 8 400 en total. La semilla fue 20261105. El diseño corresponde a un benchmark longitudinal equilibrado, no a una estimación de la prevalencia real del phishing. La Figura 2 muestra el flujo y la Tabla 3 reúne sus parámetros principales.

[FIGURA:2]

[TABLA:3]

Para el perfil i se supuso una vulnerabilidad latente u_i ~ N(0; 0,75²), independiente entre perfiles. Los efectos fijos de área fueron 0,18; −0,20; 0,08; 0,12 y −0,06 en el orden Finanzas, Tecnología, Recursos humanos, Operaciones y Comercial. La condición g_i tomó valor cero para estática y uno para adaptativa. Las probabilidades se generaron mediante los siguientes predictores, utilizando logit(p) = ln[p/(1 − p)]:

logit P(C_it = 1) = logit(0,32) + 0,8u_i + δ_d + q_t − t(0,065 + γg_i).

logit P(R_it = 1 | C_it) = logit(0,40) − 0,5u_i − 0,4δ_d − 0,55C_it + t(0,055 + 1,125γg_i).

logit P(F_it = 1) = logit(0,055) + 0,15u_i + 0,1δ_d.

F_it representa la falsa alarma en un mensaje legítimo. La secuencia de desafío q_t fue [0; 0,08; −0,05; 0,10; −0,02; 0,06; 0], idéntica para ambas condiciones. El escenario principal fijó γ = 0,16; esa ventaja adicional fue un supuesto, no un valor estimado del software, de la literatura ni de personas. Las realizaciones de clic y reporte se obtuvieron mediante ensayos Bernoulli. La vulnerabilidad compartida produjo dependencia intraindividual; el término condicionado al clic permitió que reporte y clic coexistieran.

Las tasas iniciales de 0,32 y 0,40 son parámetros de referencia para u_i = δ_d = 0, no porcentajes observados obligatorios. Los efectos de área, el desafío y el muestreo modifican las tasas marginales. Tampoco γ identifica un efecto atribuible a IA: reúne hipotéticamente contenidos, práctica y retroalimentación sin descomponer sus mecanismos. No se ajustaron semillas ni parámetros después de revisar los resultados para obtener una significación favorable.

### 3.6 Estimandos e inferencia dentro del escenario

El contraste principal fue Δ_6 = P(A_i6 = 1 | g_i = 1) − P(A_i6 = 1 | g_i = 0). Se estimaron además la razón de riesgos de A al mes seis y una diferencia de cambios entre el basal y el momento final. Los intervalos percentiles del 95% utilizaron 2 000 remuestras de perfiles, estratificadas por área dentro de cada condición. Cada selección preservó conjuntamente el basal y el final del perfil. Por tanto, no se trataron los registros mensuales como observaciones independientes.

Como análisis complementario se ajustó una regresión logística marginal de A con condición, mes, interacción condición × mes y efectos fijos de área. La estimación empleó máxima verosimilitud binomial con correlación de trabajo independiente y matriz sándwich agrupada por los 600 perfiles, con corrección finita. Esta estrategia considera la dependencia longitudinal en la incertidumbre, en la tradición de modelos marginales para datos correlacionados (Liang & Zeger, 1986). La razón de momios de la interacción describe la pendiente del modelo de trabajo y no debe confundirse con γ ni con una razón de riesgos.

Se calcularon contrastes bilaterales exactos de Fisher para el desenlace primario final y para falsas alarmas. El primero se consideró principal; los restantes resultados y subgrupos fueron exploratorios, sin ajuste por multiplicidad y sin afirmaciones confirmatorias adicionales. Todos los intervalos y valores p caracterizan realizaciones bajo el generador sintético. Un valor p pequeño no convierte los supuestos de aprendizaje en evidencia observacional o causal sobre trabajadores.

### 3.7 Sensibilidad y error Monte Carlo

Se ejecutaron 500 réplicas por escenario, seis escenarios y 3 000 réplicas en total. Se compararon γ = 0; 0,08; 0,16 y 0,24 con seguimiento completo. Los otros dos escenarios conservaron γ = 0,16 e introdujeron pérdidas finales: MCAR, con retención uniforme de 80%; y MNAR, con probabilidad de retención logit⁻¹[logit(0,80) − 0,95u_i g_i], de modo que la salida dependía de vulnerabilidad no observada en la condición adaptativa. Los meses previos permanecieron completos.

Se resumieron diferencia final media, rango central del 95% entre réplicas, sesgo del análisis de casos observados frente a la cohorte completa de cada réplica y fracción de intervalos de Wald que excluyeron cero. El rango Monte Carlo no es un intervalo de confianza del efecto poblacional. Se informaron errores estándar Monte Carlo según la variación entre réplicas; para una fracción r, EE_MC = √[r(1 − r)/500] (Morris et al., 2019). La implementación rápida del endpoint se contrastó contra el generador longitudinal para los tres mecanismos de seguimiento.

### 3.8 Ética, privacidad y reproducibilidad

No se reclutaron personas ni se analizaron datos personales de una organización. Los identificadores son artificiales, el conjunto analítico es independiente de la base de la aplicación y las campañas de verificación se capturaron exclusivamente en un buzón local. No hubo obtención de contraseñas reales, códigos o información financiera. No se atribuye una aprobación de comité de ética que no se haya solicitado ni obtenido. Un estudio posterior con trabajadores requerirá revisión ética e institucional apropiada, autorización organizacional, información y consentimiento aplicables, minimización y protección frente a usos disciplinarios de resultados individuales.

Los controles de la aplicación comprenden roles y permisos, sesiones opacas, verificación de origen, autorización y consentimiento antes de envío y reintento, y una bitácora protegida contra modificaciones ordinarias mediante triggers. Esa protección no impide que un propietario de la base altere el esquema. Para IA externa se requiere además evaluar privacidad, calidad de contenido y supervisión humana, de acuerdo con la gestión de riesgos propuesta por el marco del NIST (Tabassi, 2023). La retención predeterminada de resultados es de 180 días y se aplica mediante una acción administrativa explícita; no se afirma certificación de una norma de seguridad.

El paquete complementario contiene datos CSV, parámetros, análisis NumPy/Pandas, resultados JSON, figuras vectoriales y PNG, metadatos bibliográficos y manifiesto de código. Las versiones efectivamente utilizadas se registran en el JSON de resultados. No incluye secretos, cuentas de administración ni copias de las bases activas. La ejecución del análisis no modifica la aplicación ni contacta destinatarios.

## 4 Resultados

### 4.1 Capacidades verificadas del artefacto

La inspección identificó un recorrido funcional completo desde la creación de una campaña hasta persistencia, despacho, interacción educativa, indicadores y exportación. Los registros históricos de verificación documentan 16 pruebas satisfactorias contra PostgreSQL en 33,63 segundos; este tiempo corresponde a la suite, no a latencia del servicio ni a una prueba de carga. Incluye controles de rol, consentimiento y dominio, recuperación de acceso, eventos idempotentes, revocación de consentimiento antes del reintento, reportes y protección de auditoría.

La primera campaña local capturó diez mensajes en Mailpit y registró un clic y un reporte introducidos durante la comprobación del flujo. Su reintento completado no añadió mensajes. La segunda, programada y procesada mediante el flujo n8n ejecutado por CLI, produjo otras diez entregas locales. También se documentaron generación de PDF, DOCX y XLSX y comprobación de la salud de los servicios. Estos resultados responden a PI1 en términos de factibilidad de instrumentación. No describen tasas espontáneas de usuarios ni validan aprendizaje o generación externa.

### 4.2 Caracterización del conjunto sintético

El conjunto principal contiene 600 perfiles completos y 8 400 registros, sin pérdidas, duplicados de perfil–momento–clase ni inconsistencias entre clic, reporte y desenlace protector. En el basal, el reporte sin clic fue 26,3% en la condición estática y 23,7% en la adaptativa; las falsas alarmas fueron 5,0% en ambas. Esa diferencia basal se debe al muestreo del generador y motiva presentar también la diferencia de cambios, además del contraste final. No se efectuó selección de perfiles para equilibrar retrospectivamente los resultados.

La Figura 3 muestra trayectorias variables entre momentos, no una sucesión forzada de mejoras observadas. La ventaja de aprendizaje incorporada al generador produce una separación progresiva entre condiciones, acompañada de incertidumbre puntual. Las bandas no son intervalos simultáneos para toda la trayectoria y no describen un calendario real de intervención.

[FIGURA:3]

### 4.3 Desenlaces al sexto mes simulado

La Tabla 4 presenta los conteos y las métricas del basal y del último momento. En el escenario principal, la condición adaptativa finalizó con menor frecuencia de clic y mayor reporte, incluido el reporte sin clic. La exactitud balanceada de reporte fue 83,5% frente a 70,5%, y d′ fue 2,31 frente a 1,49. Estas métricas describen discriminación de reporte en una mezcla de clases artificialmente equilibrada; no estiman el valor predictivo del reporte en una bandeja con baja prevalencia real de phishing.

[TABLA:4]

La diferencia principal de reporte sin clic fue 25,3 puntos porcentuales (IC bootstrap del 95%: 17,7 a 32,7), con una razón de riesgos de 1,69 (1,43 a 2,03). La diferencia de cambios fue 28,0 puntos (18,7 a 37,3). El contraste exacto del desenlace principal dio p < 0,001 dentro de esta realización sintética. La Tabla 5 presenta estimandos diferentes para evitar confundir ventaja absoluta, cociente de riesgos y pendiente longitudinal.

[TABLA:5]

Las falsas alarmas finales fueron 11/300 en la condición adaptativa y 17/300 en la estática. La diferencia de −2,0 puntos tuvo un intervalo bootstrap de −5,3 a 1,3 y p = 0,333. Por tanto, el escenario no proporciona un contraste concluyente entre condiciones para ese desenlace; tampoco demuestra equivalencia. La Figura 4 hace visibles los falsos negativos y falsos positivos que una tasa aislada de clic no mostraría.

[FIGURA:4]

### 4.4 Patrón longitudinal y análisis por área

El modelo logístico con covarianza agrupada estimó una razón de momios para la interacción condición × mes de 1,25 (IC del 95%: 1,17 a 1,33; p < 0,001). La estimación es compatible con la separación introducida mediante el aprendizaje adicional supuesto y no identifica un mecanismo causal de IA. Los perfiles constituyeron los 600 grupos de dependencia; no se infló el tamaño muestral tratándolos como 4 200 individuos independientes.

Las diferencias finales por área estuvieron entre 21,7 y 30,0 puntos porcentuales. Los intervalos fueron amplios con 60 perfiles por condición y área y se superpusieron entre sí (Figura 5). El patrón es exploratorio: no se estimó ni se demostró una interacción tratamiento × área. Los nombres de las áreas representan estratos artificiales, por lo que no justifican clasificar departamentos reales como más o menos seguros.

[FIGURA:5]

### 4.5 Sensibilidad a los supuestos y al seguimiento

Al eliminar la ventaja adicional programada, la diferencia final media se aproximó a cero: 0,11 puntos. La fracción de intervalos que excluyeron cero fue 5,2%, con EE_MC de 0,99 puntos porcentuales. Ese resultado es compatible con el comportamiento nominal aproximado del procedimiento bajo el escenario nulo evaluado, no con una garantía general de calibración. Con mayor aprendizaje supuesto, la diferencia media creció; la Tabla 6 expone esa dependencia en lugar de presentar el escenario favorable como un descubrimiento.

[TABLA:6]

La retención media fue 80,0% en el escenario MCAR y 78,9% en MNAR. Para este último, analizar únicamente perfiles observados elevó en promedio 1,34 puntos la diferencia respecto de la cohorte completa de cada réplica. El resultado muestra un mecanismo de selección en la dirección programada; no cuantifica el sesgo que existiría en una organización. La Figura 6 distingue variación entre escenarios y error Monte Carlo de las medias. Las 500 réplicas por escenario limitan la precisión con que pueden estimarse eventos poco frecuentes.

[FIGURA:6]

## 5 Discusión

### 5.1 Respuesta a las preguntas y significado de la contribución

La principal respuesta a PI1 es que Sentinel proporciona una infraestructura local verificable para ejecutar y auditar prácticas autorizadas, con adaptación determinista y conectores generativos preparados. La respuesta a PI2 es condicional: cuando se impone una ventaja adicional de aprendizaje en el generador, el protocolo recupera una diferencia apreciable de reporte protector y permite examinar falsas alarmas de manera separada. PI3 muestra que esa ventaja desaparece en promedio al retirarla del mecanismo generador y que la pérdida selectiva altera la estimación por casos observados. Ninguna de estas respuestas demuestra que un LLM haya mejorado a trabajadores reales.

La contribución metodológica reside en mantener separados tres niveles que suelen mezclarse: que el software registre correctamente, que una métrica represente el constructo de interés y que una intervención cause aprendizaje. Las pruebas verifican el primero. Los mensajes legítimos y el desenlace de reporte sin clic fortalecen la especificación del segundo. El tercero permanece abierto. La diferencia entre clic educativo confirmado y clic espontáneo es especialmente importante: resolver la contaminación por escáneres no vuelve automáticamente válida una medida de susceptibilidad humana.

### 5.2 Relación con la evidencia previa

El escenario favorable no contradice los beneficios limitados o nulos observados por Lain et al. (2022), Ho et al. (2025) y Rozema y Davis (2026). Esos estudios describen comportamientos de personas bajo intervenciones concretas; aquí las mejoras se introducen como parámetros. Utilizar sus resultados para seleccionar escenarios prudentes o nulos es razonable, pero calibrar una tasa basal con literatura no valida una pendiente de aprendizaje adaptativo. El escenario nulo evita que la evaluación se limite al caso que favorece la propuesta.

La dificultad contextual identificada por Steves et al. (2020) ofrece una explicación alternativa para diferencias de clics que no exige aprendizaje. Por ello, una futura comparación debe reservar mensajes ancla de dificultad comparable y distinguir materiales usados para enseñar de materiales usados para medir transferencia. Un sistema que incrementa pistas explícitas en áreas vulnerables puede ser útil pedagógicamente y simultáneamente producir una evaluación más fácil. Esa posibilidad debe medirse, no corregirse mediante una interpretación favorable del dashboard.

La personalización mediante LLM también requiere una delimitación conceptual. La evidencia de persuasión dirigida de Czybik et al. (2026) motiva estudiar escenarios realistas, pero no habilita a atribuir un beneficio defensivo al generador. Una evaluación pertinente compararía plantillas estáticas, adaptación por reglas y adaptación asistida por IA con contenido revisado, exposición comparable y registro del proveedor y versión. El presente artefacto permite preparar ese contraste; no lo ha ejecutado.

### 5.3 Implicaciones para diseño y operación

Para responsables de concientización, la prioridad no debería ser optimizar una cifra única de clics. El reporte sin clic, el reporte posterior a exposición y las falsas alarmas informan decisiones distintas: protección antes de la interacción, detección tardía y carga de revisión. Un despliegue posterior debería medir además tiempo hasta el primer reporte útil y costo operativo de triage. Esos desenlaces no se estimaron aquí y no pueden deducirse de los tiempos artificiales de las campañas de ejemplo.

La revisión de consentimiento antes del reintento ilustra que la seguridad del experimento es una propiedad del ciclo de vida y no solo del formulario de creación. También es necesario distinguir aceptación SMTP de entrega efectiva, mantener la separación entre perfiles administrativos y participantes, y preservar la trazabilidad de plantillas. Las revisiones humanas y las restricciones de contenido son complementarias: un filtro textual de expresiones no certifica que un mensaje generado sea ético, apropiado o libre de solicitudes indirectas de datos sensibles.

Desde la ingeniería, la implementación local demuestra integración, pero no escalabilidad. Una cola transaccional y bloqueos de filas reducen duplicaciones ordinarias sin resolver por sí solos todas las fallas distribuidas. Asimismo, un trigger de auditoría protege frente a operaciones normales, pero no equivale a almacenamiento inmutable contra un administrador de base de datos. Estas limitaciones delimitan la transferencia a producción y evitan usar una demostración académica como evidencia de disponibilidad empresarial o de cumplimiento certificado.

### 5.4 Validez y limitaciones

La principal amenaza a la validez interna es constitutiva: los resultados conductuales proceden de probabilidades elegidas por diseño. La separación entre condiciones es consecuencia de γ, y el software no aporta una estimación empírica de ese parámetro. El generador simplifica hábitos, memoria, fatiga, apoyo entre compañeros, filtrado de correo y cambios de amenazas. Una variable latente normal y cinco interceptos de área no representan la complejidad de una organización.

La validez de constructo está limitada por la diferencia entre el evento del prototipo y la conducta abstracta simulada. El reporte puede ocurrir con o sin clic, y un mensaje legítimo reportado no necesariamente refleja la misma intención que una alerta equivocada en producción. No se midieron comprensión, retención cognitiva, percepción de carga ni bienestar. El resultado de riesgo del dashboard es una regla sobre tres campañas recientes, no una escala psicométrica ni un predictor clínico o laboral.

La validez externa es reducida: los perfiles no representan una muestra probabilística, las áreas son artificiales y el benchmark fija una prevalencia del 50% de mensajes de phishing. No hubo evaluación de otros idiomas, niveles de alfabetización, accesibilidad ni sectores. La inspección de un solo repositorio y la revisión bibliográfica focalizada tampoco permiten afirmar cobertura exhaustiva de soluciones existentes o prioridad absoluta de la propuesta.

La validez de conclusión estadística depende de la especificación del generador, el tamaño de 600 perfiles y los estimadores elegidos. El bootstrap estratificado conserva perfiles, pero no reproduce interferencia entre compañeros ni incertidumbre de seleccionar organizaciones. Los intervalos por área y los análisis secundarios son exploratorios. La matriz agrupada corrige la dependencia intraindividual bajo sus supuestos y no elimina sesgo de selección. Las simulaciones MNAR muestran una posibilidad concreta, sin identificar el mecanismo de pérdidas de una cohorte real.

Finalmente, no se evaluaron modelos externos, precisión semántica, costos de generación, latencia, deriva del proveedor ni equivalencia con Docker. La suite técnica no sustituye pruebas de carga, evaluación de accesibilidad exhaustiva o auditoría independiente de seguridad. El alcance de publicación defendible es un estudio de diseño e instrumentación acompañado de análisis sintético, no una afirmación de eficacia educativa lista para generalizar.

### 5.5 Investigación prospectiva derivada de las limitaciones

El siguiente estudio debería registrar previamente un contraste de tres condiciones —estática, reglas adaptativas e IA supervisada— con mensajes de evaluación ancla no usados para entrenar, revisión de dificultad mediante Phish Scale y seguimiento de transferencia diferida. El desenlace primario debe mantenerse como reporte pertinente antes de exposición, complementado con falsas alarmas y tiempos de reporte. La medición inicial del clic deberá rediseñarse y validarse frente a escáneres, sin depender de una confirmación posterior que revela el carácter educativo del mensaje.

El tamaño de muestra debe calcularse a partir de un beneficio mínimo relevante y una variación observada en un piloto, no de la gran ventaja del escenario sintético. La asignación dentro de áreas exige medir contaminación entre compañeros; si se elige aleatorización por conglomerados, se necesitarán suficientes unidades organizacionales independientes. Deben preespecificarse pérdidas, análisis por intención de asignación, documentación de entrega, protección de privacidad y límites de uso de resultados individuales. Ese diseño permitiría atribuir efectos con mayor credibilidad y examinar si la generación externa aporta valor frente a reglas más simples.

## 6 Conclusiones

Se diseñó y caracterizó una plataforma local de simulaciones autorizadas con persistencia, auditoría, seguimiento educativo, generación por reglas y conectores de IA. La evidencia técnica documenta integración funcional, pero no generación externa ejecutada ni eficacia en empleados. Esta delimitación responde al objetivo de comprender el artefacto antes de formular afirmaciones sobre sus resultados.

El protocolo reproducible mostró cómo analizar un beneficio supuesto sin reducir detección a ausencia de clic. En el escenario base, el reporte sin clic fue 62,0% frente a 36,7%, con una diferencia de 25,3 puntos porcentuales e intervalo bootstrap de 17,7 a 32,7. El contraste de falsas alarmas no fue concluyente. La simulación nula produjo una diferencia media próxima a cero y la pérdida selectiva modificó la estimación, lo que subraya la dependencia de las conclusiones respecto de los supuestos y del seguimiento.

La aportación es una base trazable para evaluar futuras intervenciones, no una prueba de superioridad de IA. Su implicación práctica es adoptar métricas que distingan protección, reporte y carga de falsas alarmas, y su implicación científica es exigir calibración de dificultad, comparadores y evidencia prospectiva antes de atribuir mejoras de concientización a la adaptación generativa.

## Declaraciones

**Participación humana y ética.** Este estudio utilizó exclusivamente datos sintéticos y evidencias técnicas de un laboratorio local. No hubo reclutamiento ni tratamiento de datos personales de trabajadores. La eventual investigación con personas requiere un protocolo y las autorizaciones correspondientes; no se declara una aprobación ética inexistente.

**Disponibilidad de datos y código.** Los datos sintéticos, parámetros, scripts de análisis y de generación de figuras, resultados intermedios y manifiesto del código inspeccionado acompañan el manuscrito en el paquete de reproducibilidad. No se afirma depósito público ni se inventa un DOI para el artefacto.

**Asistencia de inteligencia artificial.** Se utilizó asistencia de IA generativa para organización bibliográfica, redacción y programación del material reproducible. Las referencias se verificaron contra metadatos y fuentes primarias, y los resultados numéricos proceden de la ejecución de los scripts entregados. La asistencia de IA no constituye autoría ni reemplaza la revisión y responsabilidad de los autores que presenten el trabajo.

## Referencias

[REFERENCIAS]
