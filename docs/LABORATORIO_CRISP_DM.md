# Laboratorio CRISP-DM de Sentinel

El laboratorio es un estudio computacional de decisiones **sintéticas**. No contiene participantes reales ni demuestra una mejora de detección en personas. Las métricas se calculan ejecutando los experimentos; no se asignan resultados deseados.

## Acceso y despliegue

```powershell
docker compose up -d --build --wait app lab
```

- Sentinel: http://localhost:8000/#lab
- Streamlit: http://localhost:8501
- API: `/api/lab/*`, documentada en `/docs`.

Se requiere una sesión de Sentinel con `settings:manage`. El navegador puede compartir la sesión al abrir Streamlit en el mismo host; alternativamente se inicia sesión con una cuenta existente. No se crean credenciales adicionales. Streamlit conserva su cliente HTTP por sesión, no en una caché global. Todas las operaciones y descargas siguen autorizándose en FastAPI.

`lab` solo llama a FastAPI; no lee directamente PostgreSQL, datasets ni modelos. FastAPI ejecuta un trabajo a la vez y permite tres en curso/cola; comunica progreso, cancelación y errores. Un trabajo interrumpido por reinicio se marca como tal, sin publicar resultados incompletos como terminados.

Los artefactos se conservan en el volumen Docker `lab_data`, montado en `/app/.local/lab`. Reiniciar o reconstruir conserva datos y modelo activo. El volumen PostgreSQL existente conserva sus campañas. Los puertos continúan limitados a loopback. El laboratorio no modifica SMTP ni envía correos.

## Recorrido de prueba

1. Abre **Laboratorio CRISP-DM → Abrir laboratorio** desde Sentinel.
2. En **Datos y exploración**, crea `Estudio sintético 01`, 160 participantes, 10 prácticas, semilla 2026, mecanismo heterogéneo, controles 0.30, ruido 0.08 y aprendizaje 0.12.
3. Revisa distribuciones, correlaciones, asociaciones, diccionario, registros y checksum. Descarga el CSV si lo necesitas.
4. En **Preparación**, comprueba participantes nuevos o prácticas futuras. Los identificadores, la decisión actual y el objetivo se excluyen de predictores.
5. En **Modelado**, selecciona **Verificación rápida** para comprobar el circuito: Brier, participantes nuevos, 1 réplica, 2 ensayos por modelo, 60 segundos por estudio y diagnósticos activados. Para comparar modelos, usa **Experimento estándar**: 3 réplicas, 12 ensayos, 300 segundos por estudio y 200 remuestreos. Ningún presupuesto garantiza un óptimo ni resultados publicables.
6. Espera a que termine; puedes navegar mientras FastAPI trabaja. Consulta las cinco comparaciones, matrices, ROC, calibración, parámetros y limitaciones en **Evaluación**. En **Diagnósticos de entrenamiento**, revisa Optimización, Aprendizaje, Robustez y Errores por segmento. Comprueba también si el seleccionado mejora la referencia de riesgo constante.
7. En **Despliegue**, activa el ganador por validación. Solicita una recomendación para `S00001` y comprueba que muestra escenario, variante, nivel, tipo y probabilidad de error.
8. Vuelve al dashboard Sentinel y solicita la misma recomendación en **Laboratorio CRISP-DM**. Proviene de la misma API y del mismo modelo.
9. En Streamlit, **Comparar políticas**, usa 24 participantes nuevos, 6 rondas, semilla 8128, mecanismo heterogéneo, aprendizaje 0.12 y ruido 0.08. Examina resultados favorables o desfavorables, sin seleccionar solo los positivos.
10. Prepara y descarga el paquete científico: seis tablas CSV y seis figuras PNG, además de datos, código, predicciones, búsquedas, particiones y entorno. La comparación de políticas tiene una descarga independiente por participante.
11. Reinicia `app` y `lab` y verifica persistencia. Activa otra ejecución completada para comprobar reversión; desactiva para volver a no tener recomendaciones de modelo.

El interruptor **Modo oscuro** se aplica por sesión a controles, menús, mensajes, gráficos y tablas. Las tablas de consulta tienen encabezado fijo y desplazamiento; en **Opciones de tabla** se puede buscar, ordenar y descargar el CSV filtrado. Se conserva el formato numérico de la comparación y se escapa el texto recibido de los datos.

## Definición del experimento

**Objetivo:** predecir error en una decisión explícita sobre una experiencia. `error=1` corresponde a phishing no identificado o falsa alarma; `error=0`, a decisión correcta. El generador no produce no-respuestas: su tratamiento no puede inferirse de este dataset.

**Unidad:** una práctica de una persona sintética. Las filas de la misma persona no son independientes.

**Predictores:** cantidad y proporciones suavizadas de errores anteriores, falsas alarmas previas, historial del escenario, errores de las tres decisiones anteriores, nivel, escenario, variante, tipo y repeticiones de la combinación. Cada fila se construye antes de actualizar el historial con su propia etiqueta. Los priors Beta(1,1) son supuestos explícitos.

### Mecanismos generadores

`backend/app/lab/synthetic.py` versión 1.0.0 contiene la especificación ejecutable. Cada persona tiene habilidad normal, afinidades por escenario y cautela latentes. La probabilidad de error combina nivel, escenario, variante, habilidad, cautela y aprendizaje en una función logística. Ruido configurable mezcla esa probabilidad con 0.5. La etiqueta se muestrea con Bernoulli; no se calcula mediante ninguno de los cinco modelos.

- **Heterogéneo:** diferencias de habilidad y de escenario.
- **No lineal:** agrega términos sinusoidales e interacciones de nivel/escenario y cautela/tipo.
- **Cambio de distribución:** añade un cambio desde la ronda 6 en determinados escenarios.

Las distribuciones y coeficientes son **supuestos experimentales**, no estimaciones de comportamiento humano. La habilidad latente no se incluye en las características exportadas. El aprendizaje por retroalimentación está supuesto y puede fijarse en cero. Debe evaluarse sensibilidad al mecanismo, ruido, aprendizaje, tamaño y proporción de controles. Un generador puede favorecer a determinadas familias de modelos; un único mecanismo no establece superioridad general.

### Particiones y preparación

- **Participantes nuevos:** 70/15/15 aproximado, grupos de personas disjuntos entre entrenamiento, validación y prueba; validación interna con GroupKFold de tres particiones.
- **Prácticas futuras:** primeras rondas para entrenamiento, siguientes para validación y últimas para prueba; validación interna expansiva. No se mezclan fechas futuras con el pasado. Con pocos periodos los porcentajes exactos varían.
- One-Hot y StandardScaler se ajustan dentro de entrenamiento en cada ajuste. No hay selección de variables basada en prueba.
- SVM se ajusta en una parte de entrenamiento y se calibra por sigmoide en grupos separados o rondas posteriores también de entrenamiento. No usa la validación externa para calibrar.

El EDA global es descriptivo y las características están fijadas a priori. Sus p-valores no corrigen la dependencia longitudinal: no son pruebas confirmatorias de asociaciones ni justifican selección de variables. Se muestran Spearman para numéricas y chi-cuadrado/V de Cramér para categóricas; asociación no implica causalidad.

### Cinco modelos y selección

1. Regresión logística: `C` logarítmico entre 0.001 y 100.
2. Random Forest: 50–200 árboles; profundidad 3, 6, 10 o sin límite; mínimo de hoja 2–12; proporción de variables 0.5, 0.8 o 1.0.
3. SVM RBF calibrada: `C` logarítmico entre 0.05 y 30; `gamma` scale, 0.01, 0.05 o 0.1.
4. Voting heterogéneo: búsqueda conjunta de las tres bases y pesos enteros 1–4; se evalúa el ensamble completo en cada fold.
5. Stacking RF+SVM con LR: búsqueda conjunta de bases y regularización del combinador. En cada fold externo de entrenamiento, las bases generan OOF únicamente dentro de la parte de ajuste. Los hiperparámetros quedan fijos durante cada ensayo: las etiquetas del fold que evalúa el ensamble no ajustan sus componentes.

Cada modelo tiene un estudio independiente de Optuna con TPESampler y semilla. Se encola una configuración inicial razonable. MedianPruner puede podar entre folds después de cinco ensayos iniciales y un paso de calentamiento. No se aplica early stopping por épocas a estos estimadores. El presupuesto permite 1–60 ensayos por modelo/réplica; el tiempo máximo de 30–1800 segundos se comprueba entre ensayos, sin interrumpir un fit activo. LR y SVM tienen límites explícitos de iteraciones; un ajuste sin convergencia se rechaza. Un estudio sin ningún ensayo válido hace fallar el trabajo y no publica métricas finales.

Se conservan todos los ensayos, estados, parámetros, puntuaciones por fold, duración y base SQLite de Optuna. El progreso y los últimos ensayos se consultan desde Streamlit. Las ejecuciones idénticas en curso se rechazan para evitar duplicados. Los tiempos incluyen ajuste, búsqueda y OOF propios de cada candidato, sin reutilizar bases de otros candidatos.

El criterio principal se fija antes del entrenamiento: por defecto -Brier (equivale a minimizar Brier), o alternativamente F1 macro o exactitud balanceada. El umbral de clasificación es 0.5; no se optimiza con prueba. Se elige la mayor media de **validación** sobre réplicas sintéticas independientes (semilla base + 1009 × réplica). Empates se resuelven por orden fijo del catálogo. Se reporta prueba para los modelos congelados de forma descriptiva y no se vuelve a seleccionar por prueba. El artefacto activable es el modelo de la réplica 0 del ganador medio, ajustado solo en su entrenamiento; no un reentrenamiento que haya incorporado etiquetas de prueba.

Los intervalos y diferencias usan bootstrap pareado de grupos persona+réplica. Las comparaciones usan intercambios de las predicciones de grupos completos y ajuste Holm de las diez comparaciones. Se calculan por separado en validación (exploratorias) y en prueba después de congelar la selección. La prueba no vuelve a escoger al ganador. No son evidencia de eficacia humana y no se aplican automáticamente pruebas de pronósticos epidemiológicos a decisiones de participantes. La resolución mínima de p depende del número de permutaciones. Aumentar filas no equivale a aumentar sujetos o mecanismos independientes.

### Referencia, curvas y sensibilidad

La referencia aprende `P(error)` como la proporción de errores en entrenamiento y predice ese valor constante en validación y prueba. Se reporta fuera de los cinco candidatos: no participa en selección ni activación. La interfaz advierte si el ganador no mejora su Brier de validación.

Las curvas descriptivas de la réplica 0 utilizan 40%, 70% y 100% de los grupos de entrenamiento, o prefijos de rondas. Se mantienen las configuraciones seleccionadas y una validación compartida; por ello no son estimaciones independientes de generalización. Se informa si un prefijo temporal resulta insuficiente para Stacking. Se muestran Brier de entrenamiento y validación para reconocer brechas y posibles límites por tamaño de muestra.

La sensibilidad usa nuevos perfiles sintéticos (semilla base + 7907), los tres mecanismos y dos niveles de ruido: el configurado y +0.10, limitado a 0.30. Si ambos coinciden solo hay una condición de ruido. Las condiciones usan números aleatorios emparejados; no son réplicas independientes. Los cinco modelos ya ajustados se evalúan sin retocar parámetros ni cambiar el ganador. También se reportan segmentos de la prueba del ganador por escenario, nivel y tipo de mensaje. Segmentos pequeños requieren cautela. La importancia de variables usa cinco permutaciones por variable sobre validación, con media y desviación, y no implica causalidad.

**Riesgo del participante y error del modelo:** una recomendación de 42% significa probabilidad estimada de decisión incorrecta del participante, no que el modelo tenga 58% de exactitud. Brier evalúa calidad probabilística; F1, precisión, recall y matriz de confusión evalúan clasificación. El 35% objetivo de recomendación es una heurística configurable, no una tasa de fallo del modelo ni un óptimo educativo demostrado.

### Recomendaciones y comparación de políticas · Versión 2.0

FastAPI puntúa 90 combinaciones (5 escenarios × 3 variantes × 3 niveles × 2 tipos). Las recomendaciones son alternativas para **la siguiente práctica**, no una secuencia de cinco ejercicios. Se entregan motivo, fase de selección, nivel recomendado y versión de política.

La política de cobertura y refuerzo se fija antes de evaluar:

- Escenarios sin practicar tienen prioridad obligatoria; los primeros cinco ejercicios cubren los cinco temas.
- Tras cubrirlos, son elegibles escenarios con conteo menor o igual al mínimo + 1. Después de cada elección la diferencia máxima de exposición no supera dos ejercicios.
- La prioridad de escenario combina 70% de la tasa de error observada suavizada Beta(1,1) y 30% del riesgo medio predicho para el nivel y tipo recomendados. Estos pesos son hipótesis de diseño; no están optimizados para el postest.
- Cada escenario comienza en nivel 1. Dos respuestas correctas consecutivas en el mismo nivel permiten subir un nivel; una respuesta incorrecta reduce un nivel, con límites 1–3.
- Una cuota acumulada aproximada de 30% conserva controles legítimos. Se penalizan repeticiones exactas y variantes ya vistas. La proximidad al riesgo objetivo de 0.35 es secundaria a cobertura, progresión y cuota.
- Solo se consultan respuestas anteriores y probabilidades del modelo. Habilidad y afinidades latentes permanecen fuera de la política.

Se comparan cuatro estrategias: asignación aleatoria, reglas anteriores, cobertura y refuerzo sin IA, y motor adaptativo. La referencia sin IA usa **las mismas reglas**, pero reemplaza los riesgos del modelo por 0.5 y nunca consulta el modelo. Permite examinar el valor adicional de sus probabilidades. Opcionalmente se agrega `adaptive_legacy`, la estrategia anterior basada en riesgo objetivo 35%, cuyo código de selección se conserva.

La ley de aprendizaje del generador no cambia. No se eligen respuestas ni ganancias para favorecer a ninguna estrategia. El modelo se mantiene congelado y se registra su checksum. El modelo seleccionado para esta evaluación es el de **Ejecución**, aunque el modelo activo del dashboard sea otro.

La evaluación simple usa una semilla y un mecanismo. La ampliada admite 1–5 réplicas y los tres mecanismos; la semilla de réplica es base + 1009 × réplica. Los mismos perfiles y números aleatorios se reutilizan entre estrategias y mecanismos. Cada brazo realiza el mismo postest de 20 ejercicios, equilibrado por escenario, nivel y tipo. Con menos de cinco rondas no se puede completar cobertura.

Las predicciones se agrupan por ronda y se procesan en lotes de hasta 4096 filas. Los historiales se congelan antes de predecir esa ronda, y las respuestas se aplican después. Una prueba de equivalencia conserva las decisiones y postests de la ejecución secuencial; el agrupamiento reduce consultas repetidas al modelo sin modificar la estrategia.

Se guardan resultados por perfil/condición, recorrido completo con motivos, cobertura y condiciones. El bootstrap pareado percentil del 95% usa 1000 remuestreos; antes se promedian las condiciones dentro del perfil persona+réplica para conservar dependencia entre mecanismos. Se calculan permutaciones pareadas de signos y ajuste Holm entre referencias. Los intervalos individuales no son simultáneos; son análisis exploratorios bajo el simulador, no evidencia educativa humana.

La interfaz ofrece Resultados, Cobertura de escenarios, Recorrido del participante y Condiciones y protocolo. Los aciertos se muestran en porcentajes y las diferencias en puntos porcentuales. El estado del trabajo se consulta por separado del selector para evitar mostrar un `running` antiguo junto a resultados terminados. Las horas se presentan en America/Lima.

#### Comprobación de políticas nuevas

1. En **Despliegue → Comparar políticas**, selecciona un entrenamiento completado.
2. Para comenzar, usa **Una condición**, 24 participantes, 6 rondas, semilla 8128 y los valores de aprendizaje 0.12/ruido 0.08.
3. Activa **Comparar también con la estrategia anterior** para contrastar ambas versiones dentro del mismo experimento.
4. En **Cobertura de escenarios**, motor nuevo y referencia sin IA deben mostrar cinco escenarios por participante y 100% de cobertura completa.
5. En **Recorrido**, elige un perfil y comprueba escenarios distintos en las primeras cinco rondas, niveles y motivos. Para ver progresión puedes usar 12 rondas.
6. Para sensibilidad, usa **Varias semillas y mecanismos**: 100 participantes por réplica, 3 réplicas, semilla 9001, los tres mecanismos y 6 rondas. Se evalúan 300 perfiles en 900 combinaciones perfil/mecanismo por estrategia; estas combinaciones no son 900 personas independientes.
7. Revisa todas las condiciones y diferencias frente a la referencia sin IA. Un resultado desfavorable también se conserva.
8. Descarga la comparación: incluye `interactions.csv`, `post-test.csv`, `coverage.csv`, `conditions.csv`, resultados, configuración y copia verificable del código.

Las simulaciones antiguas siguen consultables y descargables con sus resultados originales. La estrategia nueva no requiere reentrenar ni activar otro modelo para probarla.

Una verificación automática que conserva modelo activo y campañas:

```powershell
$env:SENTINEL_SMOKE_PASSWORD = '<contraseña local>'
.venv/Scripts/python.exe scripts/audit-policies.py --participants 12 --repetitions 3 --seed 9001
```

El script evalúa tres mecanismos y agrega la estrategia anterior, verifica cobertura, recorrido y checksum, y guarda resultados completos en `.local/policy-v2-qa`. No busca una semilla favorable ni modifica los parámetros tras observar los resultados.

## Reproducibilidad y límites

### Descarga científica unificada e interpretaciones

1. Abre **06 · Despliegue → Exportar evidencia** y selecciona el entrenamiento completado.
2. En **Descarga científica unificada**, elige una evaluación completada de ese mismo entrenamiento. Para el cierre del 20/11/2026, entrenamiento `18e9e02b` y evaluación `551d25ed`.
3. Pulsa **Preparar todo con interpretaciones** y espera la verificación y generación.
4. Pulsa **Descargar todo con interpretaciones**. Extrae el ZIP y abre `informe_interpretado.pdf` o `informe.html`.

El paquete combina entrenamiento y comparación de políticas, conserva las descargas originales y reúne CSV completos, figuras PNG de 300 ppp/PDF vectoriales, resultados, datos sintéticos, predicciones, recorridos, postests, código archivado y proyectos de reproducción con dependencias fijadas. `indice_salidas.json` relaciona cada tabla y figura con su interpretación; `auditoria.json` verifica coherencia y `manifiesto_sha256.json` permite verificar todos los archivos. El informe presenta vistas parciales de las tablas: los CSV conservan filas, columnas y precisión completas.

Las interpretaciones se calculan a partir de los resultados existentes, sin un proveedor de IA. Cada una explica observación, significado y límite. Se muestran en exploración, preparación, modelado, evaluación y políticas, tanto en pantalla como en el informe. No convierten un resultado desfavorable en una afirmación de mejora. La descarga rechaza parejas de entrenamiento/evaluación incompatibles o inconclusas.

El cierre usa tres réplicas, hasta doce ensayos por modelo/réplica, selección por Brier de validación y tres mecanismos en la evaluación de políticas. Ganó regresión logística; Brier medio de prueba 0.2392 frente a 0.2498 de la referencia constante. La ganancia adaptativa del postest fue 3.04 puntos porcentuales bajo el simulador, pero sus diferencias frente a las referencias no son concluyentes. Esto no demuestra aprendizaje humano. La activación del modelo del dashboard es una acción independiente de entrenar o exportar.

### Descarga original de entrenamiento

El código del motor se copia y verifica por SHA-256 al comenzar cada entrenamiento nuevo; una actualización posterior no cambia el código exportado para ese experimento. Los experimentos anteriores sin instantánea se identifican explícitamente al exportar.

El ZIP contiene las seis tablas, seis figuras calculadas, datasets por réplica, datos fuente, hashes, configuración, predicciones de validación/prueba, particiones, búsquedas y código del motor. No exporta secretos ni deserializa modelos recibidos del usuario. Los modelos internos solo se cargan con el checksum registrado.

```powershell
.venv/Scripts/python.exe scripts/reproduce-lab.py --bundle .local/experimento.zip --output .local/reproduccion-nueva
```

El ZIP del protocolo 2.0 agrega `protocol.json`, fichas de modelos, diagnósticos CSV, referencia, estadísticas de prueba, manifiestos CV por réplica y estudios Optuna. El reproductor repite las propuestas de ensayos archivadas, de modo que un límite de tiempo distinto entre equipos no altere el número de ensayos reproducidos. No reanuda trabajos interrumpidos: se crea una ejecución nueva; los estudios parciales quedan archivados. Las ejecuciones antiguas siguen consultables y activables, pero sus diagnósticos nuevos no se inventan.

La salida debe estar vacía. El script verifica versiones, código y checksum, vuelve a entrenar y compara datasets y selección. Los tiempos dependen del hardware. Es necesario conservar este checkout y sus dependencias fijadas.

Las pruebas se ejecutan con `.venv/Scripts/python.exe -m pytest backend/tests -q`. El entorno de desarrollo necesita también `lab_ui/requirements.lock.txt` para las pruebas AppTest de acceso y de las seis fases. En el contenedor de API, que no instala Streamlit, esas pruebas de interfaz se omiten explícitamente; las pruebas científicas y de API se ejecutan normalmente.

Para el artículo, declarar: origen enteramente sintético, supuestos del generador, mecanismos estudiados, reglas de selección, todos los resultados y amenazas a la validez. Las figuras no prueban aprendizaje humano. CRISP-DM organiza el ciclo y el estudio de simulación evalúa sus métodos; una interfaz con seis secciones no reemplaza la metodología experimental.

Referencias metodológicas: [CRISP-DM, IBM](https://www.ibm.com/docs/en/spss-modeler/saas?topic=dm-crisp-help-overview); [Morris et al., estudios de simulación](https://doi.org/10.1002/sim.8086); [scikit-learn, validación](https://scikit-learn.org/stable/modules/cross_validation.html).
