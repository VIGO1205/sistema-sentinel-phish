from pathlib import Path
P=Path(__file__).resolve().parent/'manuscrito_fuente.txt'
t=P.read_text(encoding='utf-8')
addition='Aunque el cierre contó con parámetros guardados antes de su ejecución, el artefacto y el conjunto base habían sido empleados en verificaciones de desarrollo. El protocolo no constituye un prerregistro externo ni garantiza una prueba mantenida ciega durante toda la construcción del sistema. La separación de prueba descrita corresponde al flujo de ajuste y selección de la ejecución documentada. Una evaluación confirmatoria requeriría datos nuevos reservados frente al conjunto de decisiones de desarrollo, además de preservar las mismas reglas de selección.\n\n'
if addition not in t:t=t.replace('La incertidumbre reportada es condicional.',addition+'La incertidumbre reportada es condicional.')
P.write_text(t,encoding='utf-8')
