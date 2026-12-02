"""Deterministic, evidence-linked interpretations; no generated study results."""
import math

VERSION = '1.0'


def note(title, observation, interpretation, limitation, **evidence):
    return dict(title=title, observation=observation, interpretation=interpretation, limitation=limitation, evidence=evidence)


def dataset_notes(eda):
    rounds = eda.get('rounds', [])
    groups = eda.get('groups', [])
    errors = sum(int(value) for key, value in eda['target_counts'].items() if key == '1')
    rate = errors / max(1, eda['rows'])
    correlations = [r for r in eda.get('target_correlations', []) if r.get('p_value') is not None]
    strongest = max(correlations, key=lambda r: abs(r['rho'])) if correlations else None
    association = max(eda.get('associations', []), key=lambda r: r['cramers_v'], default=None)
    notes = {
        'summary': note('Descripción y calidad del dataset', f"Se analizan {eda['rows']:,} interacciones de {eda['participants']} perfiles; {rate:.1%} son decisiones incorrectas. Se registran {eda['missing']} faltantes y {eda['duplicates']} duplicados de perfil y ronda.", 'La tabla describe la unidad de análisis y el equilibrio del objetivo. Varias filas de un mismo perfil comparten historial y no son sujetos independientes.', 'La ausencia de faltantes no valida el realismo de los supuestos sintéticos.', rows=int(eda['rows']), participants=int(eda['participants']), error_rate=rate),
        'records': note('Registros y diccionario', 'Cada fila representa una práctica con historial previo, escenario, variante, nivel, tipo y decisión.', 'El objetivo error vale 1 para una decisión incorrecta y 0 para una correcta. El identificador agrupa prácticas de la misma persona.', 'La decisión y el error actuales nunca deben utilizarse como predictores. Los registros visibles son una vista parcial; el CSV conserva el dataset completo.'),
        'provenance': note('Origen y reproducibilidad', 'El dataset procede del generador sintético y conserva configuración, semilla y checksum.', 'La semilla y la versión permiten reconstruir las condiciones; el checksum permite detectar cambios del archivo.', 'Un checksum verifica integridad, no validez educativa ni semejanza con una organización real.'),
    }
    if groups:
        worst = max(groups, key=lambda r: r['error_rate'])
        notes['distributions'] = note('Errores por escenario y nivel', f"En el desglose por tipo, la mayor proporción descriptiva corresponde a {worst['scenario']}, nivel {worst['difficulty']}, tipo {'legítimo' if worst['is_legitimate'] else 'phishing'}: {worst['error_rate']:.1%} en {worst['rows']} decisiones.", 'La tabla separa phishing y controles. La gráfica por nivel agrega ambos tipos, ponderando por su número de decisiones, y permite localizar diferencias bajo el mecanismo generado.', 'Los tamaños de grupo y el historial influyen en las proporciones; una diferencia descriptiva no demuestra causalidad.', maximum=worst)
    if rounds:
        notes['evolution'] = note('Evolución por ronda', f"El error observado cambia de {rounds[0]['error_rate']:.1%} en la primera ronda a {rounds[-1]['error_rate']:.1%} en la última.", 'La curva resume la evolución de las respuestas generadas a lo largo de las prácticas.', 'El generador incluye una ley de aprendizaje supuesta. Una caída de esta curva no constituye evidencia de aprendizaje humano.', first=rounds[0], last=rounds[-1])
    notes['correlation'] = note('Correlación y asociación', f"La asociación numérica de mayor magnitud con error es {strongest['variable']} (Spearman {strongest['rho']:+.3f})." if strongest else 'No hay una correlación numérica estimable con variación suficiente.', 'El signo indica la dirección de la asociación monotónica; la magnitud ayuda a reconocer variables relacionadas y posibles redundancias.', 'El EDA completo es descriptivo. Sus p-valores no corrigen dependencia longitudinal y no sirven para seleccionar variables utilizando la prueba.', strongest=strongest)
    notes['association'] = note('Asociación categórica', f"La mayor V de Cramér corresponde a {association['variable']}: {association['cramers_v']:.3f}." if association else 'No se dispone de asociaciones categóricas.', 'V resume la intensidad de asociación entre una categoría y el objetivo; no expresa una dirección positiva o negativa.', 'Las asociaciones y sus p-valores son exploratorios y no demuestran efectos causales.', strongest=association)
    notes['statistics'] = note('Estadísticos descriptivos', f"La tabla resume {len(eda.get('statistics', []))} estadísticos de variables numéricas y objetivo, incluyendo conteo, media, dispersión y cuantiles.", 'Las medias resumen el centro; desviación y cuantiles permiten examinar variación y extremos. Las variables de historial cambian con la ronda.', 'No se presupone normalidad ni independencia entre filas. Estas descripciones no sustituyen la validación por participante o por tiempo.')
    return notes


def partition_note(preview):
    parts = preview['parts']
    total = sum(row['rows'] for row in parts)
    sizes = ', '.join(f"{row['split']}: {row['rows']} filas ({row['rows'] / max(1,total):.1%})" for row in parts)
    return note('Separación y preparación', sizes + '.', 'Entrenamiento ajusta parámetros y preprocesamiento; validación selecciona el ganador; prueba describe su comportamiento después de congelar la selección. Los folds internos permanecen dentro de entrenamiento.', 'Las rondas temporales y los grupos completos pueden impedir porcentajes exactos. La selección utiliza variables disponibles antes de cada decisión.', parts=parts, features=preview.get('features', []), excluded=preview.get('excluded', []))


def feature_note(preview):
    return note('Predictores y exclusiones', f"Se utilizan {len(preview.get('features', []))} predictores. Se excluyen: {', '.join(preview.get('excluded', []))}.", 'El historial representa información anterior a la respuesta actual. El escalado y la codificación se ajustan dentro de entrenamiento, también en cada fold.', 'Una variable predictiva no es necesariamente causal. La habilidad latente del generador no está disponible para el modelo.', features=preview.get('features', []), excluded=preview.get('excluded', []))


def statistics_note(stats, scope):
    rows = stats.get('comparisons', [])
    corrected = sum(row.get('p_holm', 1) < 0.05 for row in rows)
    return note('Comparaciones e intervalos ' + scope, f"Se muestran {len(rows)} comparaciones pareadas con {stats.get('samples',0)} remuestreos y {stats.get('groups',0)} grupos; {corrected} presentan p ajustado Holm menor que 0.05.", 'Los intervalos expresan incertidumbre sobre diferencias de puntuación entre modelos. Con Brier se compara -Brier: una diferencia positiva favorece al primer modelo.', stats.get('scope', '') + ' Los intervalos individuales no son simultáneos. Resultados no concluyentes no demuestran equivalencia.', comparisons=len(rows), corrected_below_005=corrected)


def training_notes(result):
    winner = next(row for row in result['summary'] if row['model'] == result['champion'])
    test, validation = winner['test'], winner['validation']
    repetitions = len(result.get('replicas', []))
    notes = {
        'comparison': note('Selección y comparación de modelos', f"Se seleccionó {winner['label']} por {result['config']['primary_metric']} en {repetitions} réplicas. Brier medio de validación {validation['brier']:.4f}; Brier medio de prueba {test['brier']:.4f}; F1 macro de prueba {test['f1_macro']:.4f}.", 'Brier evalúa probabilidades y es menor cuando mejoran; F1 macro resume clasificación con umbral 0.5. El modelo elegido depende de validación, no de escoger retrospectivamente el mejor en prueba.', 'El promedio corresponde a réplicas sintéticas, no a personas reales. La versión desplegable es la réplica 0 del ganador medio.', champion=result['champion'], replicas=repetitions, validation_brier=validation['brier'], test_brier=test['brier'], test_f1=test['f1_macro']),
        'parameters': note('Configuraciones y tiempos', f"Se conservan las configuraciones seleccionadas de {len(result['repetitions'])} ajustes finales, junto con sus búsquedas y tiempos.", 'Las fichas permiten identificar cómo se entrenó cada candidato y si el presupuesto fue suficiente para explorar las opciones previstas.', 'Un presupuesto de búsqueda no garantiza un óptimo global. Los tiempos incluyen búsqueda y ajustes propios del candidato y dependen del equipo.'),
        'traceability': note('Trazabilidad del experimento', f"El generador tiene versión {result['generator_version']} y se conservan {repetitions} semillas de réplica.", 'Los hashes, predicciones, particiones, entorno y código archivado permiten auditar de dónde procede cada cifra.', 'Reproducibilidad computacional no equivale a generalización a usuarios reales.'),
    }
    if result.get('reference'):
        reference = result['reference']['test']['brier']
        difference = reference - test['brier']
        notes['reference'] = note('Referencia de riesgo constante', f"En prueba, Brier del seleccionado {test['brier']:.4f}, frente a {reference:.4f} de la referencia; diferencia referencia menos modelo {difference:+.4f}.", 'Una diferencia positiva indica menor error probabilístico del modelo que el riesgo constante aprendido solo en entrenamiento.', 'La comparación descriptiva no establece por sí sola significación estadística. Esta referencia no participa como sexto candidato.', model_brier=test['brier'], reference_brier=reference, difference=difference)
    auc = test.get('roc_auc')
    notes['roc'] = note('Discriminación ROC', f"El AUC ROC medio de prueba del seleccionado es {auc:.4f}." if auc is not None else 'El AUC no está disponible por ausencia de ambas clases.', 'ROC describe la separación entre decisiones correctas e incorrectas al variar el umbral. Un AUC de 0.5 corresponde a la referencia sin discriminación.', 'Las curvas mostradas son de la réplica 0; el AUC citado promedia las réplicas. Discriminación no es calibración ni eficacia educativa.', mean_auc=auc)
    replica = next(row for row in result['repetitions'] if row['model'] == result['champion'] and row['repetition'] == 0)
    calibration = next((row['calibration'] for row in result.get('curves', []) if row['model'] == result['champion']), [])
    gap = max((abs(row['predicted'] - row['observed']) for row in calibration), default=None)
    notes['calibration'] = note('Calibración de probabilidades', f"Para {winner['label']}, réplica 0, la mayor diferencia absoluta entre riesgo medio estimado y error observado entre los bins mostrados es {gap:.1%}." if gap is not None else 'No hay bins de calibración disponibles.', 'La diagonal representa coincidencia entre probabilidades y frecuencias observadas; los puntos permiten revisar sobreestimación o subestimación por intervalos.', 'Los bins son descriptivos de la réplica 0 y dependen de su tamaño. Brier combina aspectos de calibración y discriminación.', maximum_bin_gap=gap)
    matrix = replica['test']['confusion_matrix']
    correct = matrix[0][0] + matrix[1][1]
    total = sum(sum(row) for row in matrix)
    notes['confusion'] = note('Matriz de confusión del modelo', f"En la réplica 0 el modelo clasifica correctamente {correct} de {total} decisiones; omite {matrix[1][0]} decisiones incorrectas y predice incorrectamente error en {matrix[0][1]} decisiones correctas.", 'La matriz compara la predicción del modelo con la decisión sintética observada. La clase positiva es una decisión incorrecta del participante.', 'Los errores de clasificación del modelo no son los mismos que los errores del participante ni que las falsas alarmas ante correos legítimos.', matrix=matrix, correct=correct, total=total)
    for key, scope in [('statistics', 'en validación'), ('test_statistics', 'en prueba')]:
        if result.get(key):
            notes[key] = statistics_note(result[key], scope)
    importance = max(result.get('importance', []), key=lambda row: row['decrease'], default=None)
    notes['importance'] = note('Importancia por permutación', f"La mayor disminución media de puntuación al permutar corresponde a {importance['feature']}: {importance['decrease']:+.4f}." if importance else 'No se dispone de importancia de variables.', 'Una disminución positiva indica que romper esa variable perjudicó la predicción en validación. Los valores negativos pueden reflejar variación o redundancia.', 'La importancia es descriptiva, depende de variables correlacionadas y no representa un efecto causal.', largest=importance)
    for model in result['summary']:
        identifier, label = model['model'], model['label']
        trials = [r for r in result.get('searches', []) if r['model'] == identifier]
        completed = [r for r in trials if r.get('state', 'COMPLETE') == 'COMPLETE' and r.get('cv_score') is not None]
        notes['optimization.' + identifier] = note('Optimización de ' + label, f"Se registran {len(trials)} ensayos: {len(completed)} completados y {sum(r.get('state') == 'PRUNED' for r in trials)} podados.", 'Cada puntuación procede de folds internos de entrenamiento. La poda reduce trabajo en propuestas poco prometedoras; el ganador final se decide después con validación externa.', 'Las curvas son historial de búsqueda, no aprendizaje por épocas. Si el límite temporal se alcanza pueden ejecutarse menos ensayos que el máximo.', trials=len(trials), completed=len(completed))
        points = sorted([r for r in result.get('learning_curves', []) if r['model'] == identifier and r['status'] == 'completed'], key=lambda r: r['rows'])
        if points:
            first, last = points[0], points[-1]
            notes['learning.' + identifier] = note('Curva de aprendizaje de ' + label, f"Entre {first['rows']} y {last['rows']} filas de entrenamiento, Brier de validación cambia de {first['validation_brier']:.4f} a {last['validation_brier']:.4f}. En el último punto la brecha validación menos entrenamiento es {last['validation_brier'] - last['train_brier']:+.4f}.", 'La curva permite examinar sensibilidad al tamaño de entrenamiento y diferencias entre ajuste y validación.', 'Se mantiene la configuración seleccionada y una validación compartida. No son estimaciones independientes; los prefijos temporales insuficientes pueden quedar sin curva.', first=first, last=last)
        stress = [r for r in result.get('robustness', []) if r['model'] == identifier]
        if stress:
            low, high = min(r['brier'] for r in stress), max(r['brier'] for r in stress)
            notes['robustness.' + identifier] = note('Sensibilidad de ' + label, f"En {len(stress)} condiciones nuevas, Brier oscila entre {low:.4f} y {high:.4f}.", 'El rango muestra cuánto cambia la calidad probabilística al modificar mecanismo y ruido sin reajustar el modelo de la réplica 0.', 'Las condiciones están emparejadas por semilla y no equivalen a réplicas independientes. Esta evaluación no vuelve a seleccionar el ganador.', conditions=len(stress), minimum_brier=low, maximum_brier=high)
    segments = result.get('segments', [])
    notes['segments'] = note('Errores por segmento', f"La tabla contiene {len(segments)} combinaciones observadas de escenario, nivel y tipo en la prueba de la réplica 0.", 'Comparar riesgo medio estimado, error observado y Brier ayuda a localizar segmentos con desajuste.', 'Los grupos pequeños tienen alta incertidumbre; no se deben ordenar como si sus diferencias fueran efectos demostrados.', groups=len(segments))
    return notes


def policy_notes(result):
    adaptive = next(row for row in result['policies'] if row['policy'] == 'adaptive')
    labels = result.get('policy_labels', {})
    comparisons = result.get('comparisons', [])
    findings = []
    for row in comparisons:
        label = labels.get(row['baseline'], row['baseline'])
        direction = 'favorece descriptivamente al motor' if row['difference'] > 0 else 'favorece descriptivamente a la referencia' if row['difference'] < 0 else 'es nula'
        interval = 'incluye cero' if row['ci_low'] <= 0 <= row['ci_high'] else 'excluye cero'
        findings.append(f"Frente a {label}: {row['difference'] * 100:+.2f} puntos; IC 95% [{row['ci_low'] * 100:+.2f}, {row['ci_high'] * 100:+.2f}], {interval}; la diferencia {direction}.")
    notes = {
        'results': note('Aciertos y evolución de las estrategias', f"El motor pasa de {adaptive['pre_accuracy']:.2%} de aciertos antes a {adaptive['post_accuracy']:.2%} después: {adaptive['gain'] * 100:+.2f} puntos porcentuales.", 'El postest tiene composición común entre estrategias. Los errores durante prácticas describen ejercicios elegidos y pueden variar sin que mejore el examen final.', 'Las ganancias dependen de la ley de aprendizaje supuesta. Una mejora dentro de un brazo no demuestra superioridad frente a las referencias ni eficacia en humanos.', before=adaptive['pre_accuracy'], after=adaptive['post_accuracy'], gain=adaptive['gain']),
        'comparisons': note('Diferencias pareadas del postest', ' '.join(findings), 'Una diferencia positiva favorece al motor y una negativa a la referencia. Los intervalos expresan incertidumbre; p ajustado Holm considera las comparaciones múltiples cuando está disponible.', 'Los intervalos son individuales, no simultáneos. Incluir cero no demuestra equivalencia. Estos resultados no deben usarse para retocar retrospectivamente la política.', comparisons=comparisons),
        'trace': note('Recorrido de decisiones', 'Cada fila conserva escenario, nivel, tipo, respuesta, historial disponible y motivo de selección de una práctica.', 'El recorrido permite verificar cobertura antes de refuerzo y la progresión basada en respuestas previas. Dos aciertos al mismo nivel permiten subir; un error reduce un nivel, con mínimo 1.', 'Es una auditoría de reglas ejecutadas. La política no accede a la habilidad latente del simulador ni demuestra aprendizaje humano.'),
    }
    coverage = result.get('coverage', [])
    row = next((r for r in coverage if r['policy'] == 'adaptive'), None)
    if row:
        notes['coverage'] = note('Cobertura de escenarios', f"El motor recorre {row['mean_scenarios']:.2f} escenarios por evaluación en promedio; {row['full_coverage_rate']:.1%} completa los cinco.", 'La cobertura verifica amplitud de exposición. En cinco o más rondas es una restricción explícita del diseño nuevo.', 'Cubrir todos los escenarios es cumplimiento de una regla, no demostración de mayor aprendizaje ni del valor adicional de la IA.', mean_scenarios=row['mean_scenarios'], complete_rate=row['full_coverage_rate'])
    notes['conditions'] = note('Condiciones y dependencia', f"Se analizan {result.get('profiles',result['config']['participants'])} perfiles sintéticos y {result.get('evaluations',result['config']['participants'])} evaluaciones por estrategia en {len(result.get('conditions', [])) or 1} condiciones.", 'Las semillas, mecanismos y dosis de práctica definen el experimento. En la versión ampliada se reutilizan los mismos perfiles entre mecanismos y se promedian condiciones dentro de persona antes del remuestreo.', 'Las evaluaciones de condiciones relacionadas no son personas independientes. Se conservan todas las condiciones, incluso las desfavorables.', profiles=result.get('profiles'), evaluations=result.get('evaluations'), conditions=result.get('conditions', []))
    return notes
