# Manuscrito y material reproducible

## Cierre del motor · 20 de noviembre de 2026

La versión del cuerpo del artículo adaptada a ReCIBE está en `recibe/entrega/Articulo_Sentinel_ReCIBE.docx`. Incorpora el experimento final, seis tablas, seis figuras y una discusión ampliada. Los archivos de `recibe/entrega/` identifican controles y declaraciones pendientes de los autores. La declaración de IA y los datos de autoría se reservan para que los completen. El borrador anterior de esta carpeta sigue siendo histórico.

La evidencia vigente del motor está en `evidencia_final/Evidencia_cientifica_Sentinel.zip`, con un informe legible en `../output/pdf/Informe_interpretado_Sentinel.pdf` desde esta carpeta (ruta desde la raíz: `output/pdf/Informe_interpretado_Sentinel.pdf`). El protocolo previo a los trabajos está en `evidencia_final/protocolo_predefinido.json`. Entrenamiento: `18e9e02b-2360-4753-8ea1-052e40b63cb5`; evaluación: `551d25ed-4596-4cd8-b8c4-e263833ef171`.

Esta evidencia nueva procede del entrenamiento de cinco modelos con tres réplicas y hasta doce ensayos por modelo y réplica. La selección por Brier de validación eligió regresión logística. La comparación de cinco estrategias usa 300 perfiles sintéticos, evaluados bajo tres mecanismos (900 combinaciones relacionadas por estrategia), doce prácticas y un postest común de veinte ejercicios. Los intervalos de las diferencias frente a las cuatro referencias incluyen cero: no se establece superioridad educativa del motor.

**El manuscrito y las seis tablas/figuras antiguos descritos a continuación se conservan como borrador histórico. Todavía no incorporan este cierre del motor y no deben enviarse como si representaran sus resultados.** Sus 600 perfiles, 8400 registros y ventaja programada pertenecen a un estudio anterior. La siguiente revisión del artículo debe reemplazar esos resultados con la evidencia vigente, seleccionar seis tablas y seis figuras del paquete nuevo y declarar sus límites.

El paquete nuevo incluye 41 tablas CSV, 29 figuras en PNG/PDF, interpretaciones calculadas, informe HTML/PDF, código archivado, configuración, predicciones, recorridos, postests, auditoría y manifiesto de integridad. No incorpora secretos ni datos de personas reales.

Este material acompaña el artículo **Simulaciones de phishing adaptativas asistidas por inteligencia artificial para la concientización organizacional**, con el subtítulo **Diseño de una plataforma y evaluación reproducible con datos sintéticos**.

El manuscrito está en español, incluye resumen en inglés y adopta referencias APA 7. Contiene exactamente seis tablas y seis figuras. No se eligió una revista concreta ni se afirma aceptación, cuartil o indexación editorial del manuscrito. La adaptación al formato de una revista y la página de autoría, afiliaciones, financiación y conflictos corresponden a los autores antes de un envío.

## Naturaleza de los resultados

**Los resultados conductuales son sintéticos.** Los 600 perfiles no son personas reclutadas. La ventaja adaptativa se introduce mediante parámetros explícitos, no proviene de un ensayo real ni de un modelo generativo ejecutado. Las comprobaciones de software pertenecen al despliegue local documentado; no son resultados de aprendizaje humano.

La aplicación inspeccionada dispone de adaptación por reglas y conectores LangFlow/LangChain. El LLM externo no se ejecutó con credenciales reales. No se atribuye a la IA una eficacia demostrada. Las 50 identidades de ejemplo de la aplicación y sus tendencias programadas no se utilizaron como cohorte de investigación.

## Contenido

- `manuscrito.md`: texto editable de la investigación, con marcadores para insertar tablas y figuras.
- `datos/datos_sinteticos.csv`: 8 400 registros, 600 perfiles y siete momentos. Cada perfil tiene un mensaje de cada clase por momento.
- `datos/resultados.json`: parámetros, métricas, intervalos, modelo agrupado y sensibilidad Monte Carlo.
- `datos/tablas.json`: los valores y notas de las seis tablas.
- `datos/manifiesto_codigo.json`: 46 archivos del artefacto inspeccionado con ruta relativa y SHA-256.
- `figuras/`: seis figuras en PDF vectorial y PNG de 300 dpi de origen.
- `fuentes/`: metadatos Crossref, referencias APA y archivo RIS importable en un gestor bibliográfico.
- `reproducibilidad/`: scripts para regenerar datos, análisis, figuras, Word y comprobaciones estructurales.
- `artefacto_sentinel/`: copia delimitada de los archivos de implementación auditados. No incluye bases activas, `.env`, contraseñas, tokens, dependencias instaladas ni buzones de correo.

## Reproducción

Usa Python 3.12 y las versiones registradas en `requisitos_articulo.txt`. Instálalas en un entorno de investigación independiente del entorno de la aplicación. Los análisis utilizan NumPy/Pandas, biblioteca estándar y álgebra explícita; no dependen de SciPy ni de un proveedor de IA.

Desde la raíz del material extraído:

```powershell
python -m venv entorno_articulo
.\entorno_articulo\Scripts\python.exe -m pip install -r requisitos_articulo.txt
.\entorno_articulo\Scripts\python.exe reproducibilidad/analisis.py
.\entorno_articulo\Scripts\python.exe reproducibilidad/generar_figuras.py
.\entorno_articulo\Scripts\python.exe reproducibilidad/construir_manuscrito.py
```

Para rasterizar figuras se necesita Poppler. Agrega `pdftoppm` a PATH o define `PDFTOPPM` con su ruta. El generador utiliza Arial en Windows o macOS y puede utilizar DejaVu Sans en Linux. También acepta `FIGURE_FONT_REGULAR` y `FIGURE_FONT_BOLD`, con rutas a archivos TrueType. Las fuentes no se redistribuyen en el paquete.

El Word se crea en `entrega/`. Para obtener un PDF usa LibreOffice en modo headless, con un perfil temporal independiente:

```powershell
soffice --headless --convert-to pdf --outdir entrega entrega/Articulo_phishing_adaptativo.docx
python reproducibilidad/verificar_manuscrito.py
```

La reproducción exacta de saltos de página requiere las mismas fuentes y motor de composición; el análisis numérico no depende de ellos. La entrega original se revisó tras renderizar con LibreOffice 26.2.6 y Poppler. La revisión visual de todas las páginas complementa las comprobaciones automáticas y no queda sustituida por ellas.

La semilla principal es 20261105, la del bootstrap es 20261106 y las réplicas Monte Carlo usan 20262105 + índice de réplica. Las seis condiciones comparten flujos pseudoaleatorios para facilitar comparación. Hay 2 000 remuestras por estimador y 500 réplicas por escenario, 3 000 en total. El script comprueba consistencia entre su generador completo y el endpoint optimizado para seguimiento completo, MCAR y MNAR.

Se comprobó además la reproducción desde una extracción independiente del paquete: los resultados JSON, el CSV de 8 400 registros, las tablas, el manifiesto de 46 archivos, las seis figuras PNG y el contenido XML del Word coincidieron con la entrega original. La evidencia se registra en `datos/prueba_reproduccion.json`. `datos/conformidad_normas.json` documenta la correspondencia con las nueve directivas y la revisión visual de las 16 páginas. `MANIFIESTO_PAQUETE.json` permite verificar la integridad de los archivos distribuidos.

## Búsqueda y metadatos

Se consultaron fuentes primarias y Crossref el 5 de noviembre de 2026. `fuentes/registro_busqueda.json` identifica consultas y páginas relevantes. No se ejecutó una búsqueda directa autenticada en Scopus o Web of Science. Las ecuaciones siguientes son propuestas para replicación, **no registros de búsquedas realizadas**:

Scopus:

```text
TITLE-ABS-KEY(phishing AND (adapt* OR personali* OR "large language model*")
AND (training OR awareness OR reporting)) AND PUBYEAR > 2018 AND PUBYEAR < 2027
```

Web of Science:

```text
TS=(phishing AND (adapt* OR personali* OR "large language model*")
AND (training OR awareness OR reporting))
Timespan: 2019-2026. Tipos: artículos y actas; sin restricción inicial de idioma.
```

Se conservaron además trabajos seminales previos cuando sustentan las medidas o el diseño. La revisión es focalizada, no una revisión sistemática ni un metaanálisis. La diferencia entre persuasión ofensiva de mensajes personalizados y eficacia defensiva de la formación se mantiene en el texto.

## Correspondencia con las normas proporcionadas

1. Título: dominio organizacional y alcance de diseño con datos sintéticos, sin promesa de eficacia demostrada.
2. Resumen estructurado: 245 palabras en español; abstract de 226 palabras en inglés.
3. Descubribilidad: seis palabras clave en cada idioma.
4. Introducción y literatura: brecha, tres preguntas y contribuciones; comparación de seis estudios primarios en la Tabla 1.
5. Métodos: artefacto y despliegue, generador completo, variables, comparadores, estimandos, incertidumbre, ética y versiones.
6. Resultados: seis tablas y seis figuras numeradas, citadas, con notas; efectos, intervalos y un resultado no concluyente de falsas alarmas.
7. Discusión: contraste con estudios de campo, validez interna/externa/de constructo/estadística y limitaciones concretas.
8. Conclusiones: responden al alcance del diseño y no atribuyen causalidad a la IA.
9. Referencias: trece fuentes; doce DOI comprobados con Crossref y una referencia de actas verificada en USENIX; APA y RIS.

## Antes de un envío editorial

Los autores deben revisar y aprobar la totalidad del texto y del código, completar datos de autoría y declaraciones editoriales, elegir una revista concreta y adaptar su formato. Si se pretende presentar eficacia en usuarios, es indispensable ejecutar un estudio real autorizado y reemplazar los resultados sintéticos por observaciones, conservando su trazabilidad. Este paquete no incorpora ni sugiere una aprobación ética inexistente.
