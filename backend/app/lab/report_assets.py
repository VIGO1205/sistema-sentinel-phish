"""Tables and publication-exportable figures for the selected experiment."""
import io
import json
import numbers
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter
from .data import describe
from .interpretations import dataset_notes, partition_note, feature_note, training_notes, policy_notes, note
from .synthetic import NUMERIC, DICTIONARY
from .training import partition

SCENARIOS = {'document': 'Documento', 'approval': 'Aprobación', 'account': 'Cuenta', 'survey': 'Encuesta', 'notice': 'Aviso'}
SHORT = {'logistic': 'LR', 'forest': 'RF', 'svm': 'SVM', 'voting': 'Voting', 'stacking': 'Stacking'}
POLICIES = {'random': 'Aleatoria', 'rules': 'Reglas', 'coverage': 'Cobertura sin IA', 'adaptive': 'Motor adaptativo', 'adaptive_legacy': 'Motor anterior'}
VARIABLES = {'prior_count': 'Prácticas previas', 'prior_error_rate': 'Error previo', 'prior_false_alarm_rate': 'Falsas alarmas previas', 'scenario_count': 'Prácticas del tema', 'scenario_error_rate': 'Error del tema', 'recent_error_rate': 'Error reciente', 'difficulty': 'Nivel', 'is_legitimate': 'Control legítimo', 'repeat_count': 'Repeticiones', 'error': 'Decisión incorrecta'}


def build_assets(training, evaluation, data, dataset, traces=None, post_tests=None, profile_coverage=None):
    eda = describe(data)
    dn, tn, pn = dataset_notes(eda), training_notes(training), policy_notes(evaluation)
    parts = partition(data, training['config']['split'], dataset['config']['seed'])
    preview = dict(parts=[dict(split=label, rows=len(ix), participants=int(data.iloc[ix].participant_id.nunique()), first_round=int(data.iloc[ix]['round'].min()), last_round=int(data.iloc[ix]['round'].max())) for label, ix in zip(('train', 'validation', 'test'), parts)], features=dataset['features'], excluded=['participant_id', 'round', 'decision', 'error', 'source'])
    prep = partition_note(preview)
    assets, files = [], {}

    def table(identifier, title, frame, interpretation):
        frame = pd.DataFrame(frame)
        name = 'tablas/' + identifier + '.csv'
        files[name] = frame.to_csv(index=False).encode('utf-8-sig')
        # A small readable preview complements the complete machine-readable CSV.
        shown = frame.iloc[:6, :5].copy()
        def display(value):
            if pd.isna(value):
                return '—'
            if isinstance(value, (bool,np.bool_)):
                return 'Sí' if value else 'No'
            if isinstance(value, numbers.Integral):
                return str(value)
            if isinstance(value, numbers.Real):
                return f'{value:.4f}'
            text = str(value)
            return text[:95] + '…' if len(text) > 95 else text
        preview_rows = [[display(value) for value in row] for row in shown.itertuples(index=False, name=None)]
        assets.append(dict(id=identifier, kind='table', title=title, path=name, rows=len(frame), columns=len(frame.columns), preview_columns=list(shown.columns), preview_rows=preview_rows, interpretation=interpretation))

    def figure(identifier, title, draw, interpretation, xlabel='', ylabel='', size=(8.5, 4.8)):
        fig = Figure(figsize=size, layout='constrained', facecolor='white')
        ax = fig.subplots()
        draw(ax)
        ax.set_title(title, fontsize=11, loc='left', pad=14)
        ax.set_xlabel(xlabel, fontsize=10)
        ax.set_ylabel(ylabel, fontsize=10)
        ax.tick_params(labelsize=9)
        ax.spines[['top', 'right']].set_visible(False)
        names = {}
        for extension in ('png', 'pdf'):
            buffer = io.BytesIO()
            fig.savefig(buffer, format=extension, dpi=300)
            name = f'figuras/{identifier}.{extension}'
            files[name] = buffer.getvalue()
            names[extension] = name
        assets.append(dict(id=identifier, kind='figure', title=title, path=names['png'], vector_path=names['pdf'], interpretation=interpretation))

    table('T01-diccionario', 'Diccionario y unidad de análisis', [dict(variable=k, descripcion=v) for k, v in DICTIONARY.items()], dn['records'])
    table('T02-dataset', 'Dataset por escenario, nivel y tipo', eda['groups'], dn['summary'])
    table('T03-estadisticos', 'Estadísticos descriptivos de las variables', eda['statistics'], dn['statistics'])
    table('T04-correlaciones', 'Correlaciones numéricas con el objetivo', eda['target_correlations'], dn['correlation'])
    table('T05-asociaciones', 'Asociaciones categóricas con el objetivo', eda['associations'], dn['association'])
    table('T06-rondas', 'Evolución de decisiones por ronda', eda['rounds'], dn['evolution'])
    table('T07-particiones', 'Particiones externas de la réplica 0', preview['parts'], prep)
    table('T08-variables', 'Predictores disponibles antes de decidir', [dict(variable=name, descripcion=DICTIONARY[name]) for name in preview['features']], feature_note(preview))
    model_rows = [dict(modelo=row['label'], familia=row['family'], seleccionado=row['model'] == training['champion'], **{f'validacion_{k}':v for k,v in row['validation'].items()}, **{f'prueba_{k}':v for k,v in row['test'].items()}) for row in training['summary']]
    model_rows = pd.DataFrame(model_rows)
    first = ['modelo','validacion_brier','prueba_brier','prueba_f1_macro','prueba_roc_auc']
    model_rows = model_rows[first+[name for name in model_rows if name not in first]]
    table('T09-modelos', 'Comparación de cinco modelos', model_rows, tn['comparison'])
    table('T10-hiperparametros', 'Configuraciones seleccionadas por réplica', [dict(replica=r['repetition'], modelo=r['model'], segundos=r['fit_seconds'], parametros=json.dumps(r['parameters'], ensure_ascii=False)) for r in training['repetitions']], tn['parameters'])
    table('T11-estadistica-validacion', 'Comparaciones pareadas en validación', training['statistics']['comparisons'], tn['statistics'])
    table('T12-estadistica-prueba', 'Comparaciones pareadas en prueba', training.get('test_statistics', {}).get('comparisons', []), tn.get('test_statistics', tn['statistics']))
    table('T13-importancia', 'Importancia por permutación en validación', training['importance'], tn['importance'])
    table('T14-segmentos', 'Prueba por escenario, nivel y tipo', training.get('segments', []), tn['segments'])
    if training.get('reference'):
        table('T15-referencia', 'Modelo seleccionado y riesgo constante', [{'metodo':row['label'], 'brier':row['test']['brier'], 'f1_macro':row['test']['f1_macro'], 'recall':row['test']['recall'], 'roc_auc':row['test']['roc_auc'], **row['test']} for row in [next(r for r in training['summary'] if r['model'] == training['champion']), training['reference']]], tn['reference'])
    table('T16-replicas', 'Semillas y hashes de las réplicas', training['replicas'], tn['traceability'])
    if training.get('model_sheets'):
        table('T17-fichas', 'Fichas y criterios de parada de los modelos', training['model_sheets'], note('Fichas de candidatos', f"Se documentan {len(training['model_sheets'])} candidatos con propósito, espacio de búsqueda y criterios de parada.", 'Las fichas describen las opciones permitidas antes de ajustar los parámetros y ayudan a comparar procedimientos.', 'Un espacio de búsqueda justificado y una parada controlada no garantizan superioridad del candidato.'))

    grouped = pd.DataFrame(eda['groups'])
    def distribution(ax):
        values = data.groupby(['scenario', 'difficulty']).error.mean().unstack()
        values.index = values.index.map(SCENARIOS)
        values.plot.bar(ax=ax, color=['#267760','#7fa88b','#c1cda3'], rot=15)
        ax.legend(title='Nivel', frameon=False)
        ax.yaxis.set_major_formatter(PercentFormatter(1))
    figure('F01-escenarios', 'Errores por escenario y nivel', distribution, dn['distributions'], ylabel='Decisiones incorrectas')
    figure('F02-rondas', 'Error observado por ronda', lambda ax: ax.plot([r['round'] for r in eda['rounds']], [r['error_rate'] for r in eda['rounds']], 'o-', color='#267760'), dn['evolution'], 'Ronda', 'Proporción de error')
    def correlation(ax):
        corr = data[NUMERIC + ['error']].corr(method='spearman').fillna(0)
        image = ax.imshow(corr, vmin=-1, vmax=1, cmap='BrBG')
        ax.set_xticks(range(len(corr)), [VARIABLES.get(k,k) for k in corr.columns], rotation=55, ha='right')
        ax.set_yticks(range(len(corr)), [VARIABLES.get(k,k) for k in corr.columns])
        ax.figure.colorbar(image, ax=ax, label='Spearman', shrink=.8)
    figure('F03-correlacion', 'Correlación descriptiva de Spearman', correlation, dn['correlation'], size=(9,7))
    figure('F04-particiones', 'Separación externa de datos', lambda ax: ax.bar(['Entrenamiento','Validación','Prueba'], [len(ix) for ix in parts], color=['#267760','#7fa88b','#c1cda3']), prep, ylabel='Interacciones')
    figure('F05-validacion', 'Selección por puntuación de validación', lambda ax: ax.barh([SHORT[r['model']] for r in training['summary']], [r['validation_score'] for r in training['summary']], color=['#267760' if r['model'] == training['champion'] else '#a7bcb0' for r in training['summary']]), tn['comparison'], 'Puntuación; con Brier se utiliza -Brier')
    def roc(ax):
        for row in training['curves']:
            ax.plot([p['fpr'] for p in row['roc']], [p['tpr'] for p in row['roc']], label=SHORT[row['model']])
        ax.plot([0,1],[0,1],'--',color='#89958e')
        ax.legend(frameon=False, fontsize=9)
    figure('F06-roc', 'ROC de prueba de los cinco modelos; réplica 0', roc, tn['roc'], 'Falsos positivos', 'Sensibilidad')
    def calibration(ax):
        for row in training['curves']:
            ax.plot([p['predicted'] for p in row['calibration']], [p['observed'] for p in row['calibration']], 'o-', markersize=3, label=SHORT[row['model']])
        ax.plot([0,1],[0,1],'--',color='#89958e')
        ax.legend(frameon=False, fontsize=9)
    figure('F07-calibracion', 'Calibración en prueba; réplica 0', calibration, tn['calibration'], 'Riesgo medio estimado', 'Error observado')
    def confusion(ax):
        row = next(r for r in training['repetitions'] if r['model'] == training['champion'] and r['repetition'] == 0)
        matrix = np.asarray(row['test']['confusion_matrix'])
        ax.imshow(matrix, cmap='Greens')
        ax.set_xticks([0,1], ['Correcta','Incorrecta']); ax.set_yticks([0,1], ['Correcta','Incorrecta'])
        for (i,j), value in np.ndenumerate(matrix):
            ax.text(j,i,str(value),ha='center',va='center',fontsize=18,color='white' if value > matrix.max()/2 else '#243e32')
    figure('F08-confusion', 'Matriz de confusión del seleccionado; réplica 0', confusion, tn['confusion'], 'Decisión predicha', 'Decisión observada', size=(7,5.5))
    importance = sorted(training['importance'], key=lambda r:r['decrease'])
    figure('F09-importancia', 'Importancia por permutación; validación', lambda ax: ax.barh([VARIABLES.get(r['feature'],r['feature']) for r in importance], [r['decrease'] for r in importance], xerr=[r.get('std',0) for r in importance], color='#267760', capsize=3), tn['importance'], 'Disminución de puntuación', size=(9,6))
    for model in training['summary']:
        key = model['model']
        trials = [r for r in training.get('searches', []) if r['model'] == key]
        info = tn['optimization.' + key]
        table('T-optuna-' + key, 'Ensayos Optuna de ' + model['label'], [dict(replica=r['repetition'], ensayo=r['trial'], estado=r['state'], puntuacion=r['cv_score'], segundos=r['seconds'], parametros=json.dumps(r['parameters'], ensure_ascii=False)) for r in trials], info)
        def optimization(ax, trials=trials):
            for rep in sorted({r['repetition'] for r in trials}):
                points = [r for r in trials if r['repetition'] == rep and r['state'] == 'COMPLETE']
                ax.plot([r['trial']+1 for r in points], [r['cv_score'] for r in points], 'o-', markersize=3, label=f'Réplica {rep+1}')
            ax.legend(frameon=False, fontsize=9)
        figure('F-optuna-' + key, 'Búsqueda Optuna de ' + model['label'], optimization, info, 'Ensayo', 'Puntuación CV')
        points = [r for r in training.get('learning_curves', []) if r['model'] == key]
        if points:
            info = tn.get('learning.' + key, info)
            table('T-aprendizaje-' + key, 'Curva por tamaño de ' + model['label'], points, info)
            def learning(ax, points=points):
                valid = sorted([r for r in points if r['status'] == 'completed'], key=lambda r:r['rows'])
                for field,label in [('train_brier','Entrenamiento'),('validation_brier','Validación')]:
                    ax.plot([r['rows'] for r in valid], [r[field] for r in valid], 'o-', label=label)
                ax.legend(frameon=False)
            figure('F-aprendizaje-' + key, 'Tamaño de entrenamiento de ' + model['label'], learning, info, 'Filas de entrenamiento', 'Brier; menor es mejor')
        stress = [r for r in training.get('robustness', []) if r['model'] == key]
        if stress:
            info = tn['robustness.' + key]
            table('T-robustez-' + key, 'Sensibilidad de ' + model['label'], stress, info)
            figure('F-robustez-' + key, 'Sensibilidad de ' + model['label'], lambda ax, rows=stress: ax.barh([r['mechanism'] + f" / ruido {r['noise']:.0%}" for r in rows], [r['brier'] for r in rows], color='#267760'), info, 'Brier; menor es mejor')

    table('T-politicas', 'Aciertos y ganancias por estrategia', evaluation['policies'], pn['results'])
    table('T-diferencias', 'Diferencias pareadas del motor frente a referencias', evaluation['comparisons'], pn['comparisons'])
    table('T-cobertura', 'Cobertura de escenarios por estrategia', evaluation.get('coverage', []), pn.get('coverage', pn['results']))
    table('T-condiciones', 'Resultados por semilla y mecanismo', evaluation.get('condition_summary', []), pn['conditions'])
    table('T-composicion', 'Composición de las prácticas elegidas', evaluation.get('composition', []), pn.get('coverage', pn['results']))
    table('T-politicas-rondas', 'Errores de práctica por ronda y estrategia', evaluation['rounds'], pn['results'])
    if traces is not None:
        ordered = ['participant_id','policy','round','scenario','difficulty','variant','is_legitimate','error','estimated_risk']
        remaining = [name for name in traces.columns if name not in ordered]
        trace = traces.sort_values(['repetition','mechanism','participant_id','policy','round'])
        table('T-recorridos', 'Recorrido completo y motivos de las decisiones', trace[ordered+remaining], pn['trace'])
    if post_tests is not None:
        ordered = ['participant_id','policy','pre_accuracy','post_accuracy','gain']
        table('T-postests', 'Resultados individuales antes y después', post_tests[ordered+[name for name in post_tests.columns if name not in ordered]], pn['results'])
    if profile_coverage is not None:
        ordered = ['participant_id','policy','scenarios_seen','full_coverage','practices']
        table('T-cobertura-individual', 'Cobertura individual por perfil y condición', profile_coverage[ordered+[name for name in profile_coverage.columns if name not in ordered]], pn.get('coverage',pn['results']))
    def policy_results(ax):
        rows = evaluation['policies']; x = np.arange(len(rows))
        ax.bar(x-.18,[r['pre_accuracy'] for r in rows],.36,label='Antes',color='#a7bcb0')
        ax.bar(x+.18,[r['post_accuracy'] for r in rows],.36,label='Después',color='#267760')
        ax.set_xticks(x,[POLICIES[r['policy']] for r in rows],rotation=15,ha='right')
        ax.yaxis.set_major_formatter(PercentFormatter(1)); ax.legend(frameon=False)
    figure('F-politicas', 'Aciertos antes y después por estrategia', policy_results, pn['results'], ylabel='Aciertos')
    def practice(ax):
        for policy in [r['policy'] for r in evaluation['policies']]:
            rows = [r for r in evaluation['rounds'] if r['policy'] == policy]
            ax.plot([r['round'] for r in rows], [r['error'] for r in rows], 'o-', markersize=3, label=POLICIES[policy])
        ax.legend(frameon=False,fontsize=8); ax.yaxis.set_major_formatter(PercentFormatter(1))
    figure('F-politicas-rondas', 'Errores durante las prácticas', practice, pn['results'], 'Ronda', 'Decisiones incorrectas')
    def differences(ax):
        rows = evaluation['comparisons']
        for i,row in enumerate(rows):
            ax.plot([row['ci_low']*100,row['ci_high']*100],[i,i],color='#267760',linewidth=2)
            ax.plot(row['difference']*100,i,'o',color='#267760')
        ax.axvline(0,color='#89958e',linestyle='--')
        ax.set_yticks(range(len(rows)),[POLICIES[r['baseline']] for r in rows])
    figure('F-diferencias', 'Diferencias del postest e IC pareados del 95%', differences, pn['comparisons'], 'Motor menos referencia; puntos porcentuales')
    if evaluation.get('coverage'):
        figure('F-cobertura', 'Escenarios recorridos por evaluación', lambda ax: ax.barh([POLICIES[r['policy']] for r in evaluation['coverage']], [r['mean_scenarios'] for r in evaluation['coverage']], color='#267760'), pn['coverage'], 'Media de escenarios; máximo cinco')
        def composition(ax):
            frame = pd.DataFrame(evaluation['composition']).pivot(index='scenario',columns='policy',values='share').fillna(0)
            frame.index = frame.index.map(SCENARIOS); frame.columns = frame.columns.map(POLICIES)
            frame.plot.bar(ax=ax,rot=15); ax.legend(frameon=False,fontsize=8); ax.yaxis.set_major_formatter(PercentFormatter(1))
        figure('F-composicion', 'Distribución de prácticas por escenario', composition, pn['coverage'], ylabel='Proporción de prácticas')
    return assets, files, dict(dataset=dn, preparation=prep, training=tn, policies=pn)
