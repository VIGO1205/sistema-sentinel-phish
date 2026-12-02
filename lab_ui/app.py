from html import escape
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from client import Client, ApiError
from style import apply
from login import render_login
from tables import data_table
from training_views import diagnostics
from policy_views import comparison_panel, local_time
from interpretations import show as interpret

PHASES = ['01 · Objetivo', '02 · Datos y exploración', '03 · Preparación', '04 · Modelado', '05 · Evaluación', '06 · Despliegue']
TITLES = ['Diseño del experimento', 'Datos y exploración', 'Preparación del dataset', 'Entrenamiento de modelos', 'Comparación y evidencia', 'Modelo activo y simulación']
DESCRIPTIONS = ['Define el alcance y conserva un protocolo reproducible antes de comparar modelos.', 'Genera comportamientos sintéticos y examina su distribución antes del entrenamiento.', 'Comprueba las variables y la separación de datos que utilizará cada modelo.', 'Tres modelos clásicos y dos híbridos, con ajuste dentro de entrenamiento.', 'Selección por validación, prueba reservada y comparaciones exploratorias.', 'Activa una versión evaluada y comprueba cómo recomienda experiencias Sentinel.']
MECHANISMS = {'heterogeneous': 'Heterogeneidad entre participantes', 'nonlinear': 'Interacciones no lineales', 'shift': 'Cambio de distribución desde la ronda 6'}

ICON = Path(__file__).parent / 'assets' / 'sentinel-mark.png'
st.set_page_config(page_title='Sentinel · Laboratorio CRISP-DM', page_icon=str(ICON) if ICON.exists() else '🌿', layout='wide', initial_sidebar_state='expanded')


def call(function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except ApiError as error:
        if error.status == 401:
            st.session_state.pop('api_client', None)
            st.session_state['ignore_cookie'] = True
            st.error('La sesión expiró. Recarga e inicia sesión nuevamente.')
        else:
            st.error(str(error))
        st.stop()


def jump(index):
    st.session_state['next_phase'] = PHASES[index]
    st.rerun()


def chart(figure, colors, height=350):
    figure.update_layout(template='plotly_dark' if colors['mode']=='dark' else 'plotly_white', paper_bgcolor=colors['bg'], plot_bgcolor=colors['bg'], font=dict(family='Arial, sans-serif', color=colors['secondary'], size=11), margin=dict(l=10, r=10, t=20, b=15), height=height, legend=dict(orientation='h', y=-0.22, title=None), hoverlabel=dict(bgcolor=colors['surface'], font_color=colors['text'], bordercolor=colors['border']), colorway=['#24775d', '#86a88c', '#a3b7a8', '#688d83', '#a8b37c'])
    figure.update_xaxes(gridcolor=colors['border'], zerolinecolor=colors['border'])
    figure.update_yaxes(gridcolor=colors['border'], zerolinecolor=colors['border'])
    st.plotly_chart(figure, width='stretch', theme=None, config={'displayModeBar': False})


@st.fragment(run_every='3s')
def watch_job(api, kind, identifier):
    meta = call(api.get, f'/lab/{kind}/{identifier}')
    st.progress(meta['progress'], text=meta['message'])
    st.caption(f'Estado: {meta["status"]} · {identifier[:8]} · Puedes cambiar de sección; el trabajo continúa en FastAPI.')
    if meta['status'] in ('completed', 'failed', 'cancelled', 'interrupted'):
        st.rerun()
    if kind == 'runs' and meta.get('protocol_version'):
        search = call(api.get, f'/lab/runs/{identifier}/search')
        if search['trials']:
            st.caption('Último estudio: ' + search['model'] + ' · ' + str(len(search['trials'])) + ' ensayos registrados')
            with st.expander('Ver últimos ensayos'):
                data_table(pd.DataFrame([{'Ensayo': row['trial'] + 1, 'Estado': row['state'], 'Puntuación CV': row['cv_score']} for row in search['trials']]), hide_index=True, width='stretch')
    if st.button('Cancelar trabajo', key='cancel-' + identifier):
        call(api.post, f'/lab/{kind}/{identifier}/cancel')
        st.info('Cancelación solicitada. Se aplicará al terminar la operación actual.')


def run_selector(overview, dataset):
    runs = [item for item in overview['runs'] if not dataset or item['dataset_id'] == dataset['id']]
    if not runs:
        st.info('Todavía no hay entrenamientos para este dataset. Inicia uno en Modelado.')
        return None
    options = [item['id'] for item in runs]
    if st.session_state.get('run_id') not in options:
        st.session_state['run_id'] = options[0]
    identifier = st.selectbox('Ejecución', options, format_func=lambda value: next(f'{r["name"]} · {r["created_at"][:16].replace("T", " ")} · {r["status"]}' for r in runs if r['id'] == value), key='run_id')
    return next(item for item in runs if item['id'] == identifier)


def require_dataset(dataset):
    if not dataset:
        st.info('Primero genera un dataset en Datos y exploración.')
        if st.button('Preparar los datos'):
            jump(1)
        st.stop()


def objective_page(overview):
    st.markdown('<div class="lab-rule">Pregunta de investigación: ¿cómo se comportan tres modelos clásicos y dos ensambles al predecir decisiones incorrectas en distintas condiciones sintéticas de capacitación?</div>', unsafe_allow_html=True)
    with st.container(key='phase-one-kpis', gap=None):
        cols = st.columns(3, gap=None)
        cols[0].metric('Modelos candidatos', '5', help='Regresión logística, Random Forest, SVM, Voting y Stacking.')
        cols[1].metric('Datasets versionados', len(overview['datasets']))
        cols[2].metric('Ejecuciones completadas', sum(r['status'] == 'completed' for r in overview['runs']))
    left, right = st.columns([1.5, 1], gap='large')
    with left:
        st.subheader('Qué se estima')
        st.write('La probabilidad de una decisión incorrecta antes de presentar una experiencia. El historial previo y el diseño del ejercicio son las entradas; el resultado actual es el objetivo.')
        data_table(pd.DataFrame([{'Resultado sintético': 'Identificación correcta', 'Objetivo error': 0}, {'Resultado sintético': 'Phishing no identificado', 'Objetivo error': 1}, {'Resultado sintético': 'Falsa alarma ante un control legítimo', 'Objetivo error': 1}]), hide_index=True, width='stretch')
        st.caption('No se interpretan los mensajes sin decisión como errores. Este generador produce decisiones explícitas en todas sus filas.')
    with right:
        st.subheader('Protocolo del laboratorio')
        st.markdown('1. Conservar dataset, mecanismo y semilla.\n2. Ajustar hiperparámetros dentro de entrenamiento.\n3. Elegir por validación.\n4. Reportar prueba sin volver a seleccionar.\n5. Comparar políticas con un postest común.')
    st.divider()
    st.subheader('Alcance de las conclusiones')
    st.write('Los resultados describen el comportamiento de los métodos bajo supuestos explícitos. No demuestran que las personas aprendan más ni que el ganador generalice a una organización real.')
    if st.button('Comenzar con los datos', type='primary', icon=':material/arrow_forward:'):
        jump(1)


def data_page(api, dataset, colors):
    with st.expander('Generar un nuevo dataset', expanded=not bool(dataset)):
        with st.form('generate-dataset'):
            name = st.text_input('Nombre del experimento', value='Comportamiento adaptativo · Estudio 01', max_chars=100)
            a, b, c = st.columns(3)
            participants = a.number_input('Participantes sintéticos', min_value=60, max_value=1000, value=160, step=20)
            rounds = b.number_input('Prácticas por participante', min_value=8, max_value=20, value=10)
            seed = c.number_input('Semilla', min_value=0, max_value=2147483647, value=2026)
            mechanism = st.selectbox('Mecanismo de comportamiento', list(MECHANISMS), format_func=MECHANISMS.get)
            a, b, c = st.columns(3)
            controls = a.slider('Controles legítimos', 0.15, 0.6, 0.3, 0.05, format='%.2f')
            noise = b.slider('Contaminación aleatoria', 0.0, 0.3, 0.08, 0.01)
            learning = c.slider('Tasa de aprendizaje supuesta', 0.0, 0.35, 0.12, 0.01)
            st.caption('La tasa de aprendizaje es un parámetro del simulador. No procede de mediciones en personas.')
            submit = st.form_submit_button('Generar y versionar dataset', type='primary', icon=':material/database:')
        if submit:
            with st.spinner('Generando interacciones y calculando el checksum…'):
                meta = call(api.post, '/lab/datasets', dict(name=name, participants=int(participants), rounds=int(rounds), seed=int(seed), mechanism=mechanism, legitimate_ratio=controls, noise=noise, learning_rate=learning))
            st.session_state['next_dataset'] = meta['id']
            st.session_state['flash'] = 'Dataset generado. Su origen es sintético y sus parámetros quedaron guardados.'
            st.rerun()
    if not dataset:
        return
    eda = call(api.get, f'/lab/datasets/{dataset["id"]}/eda')
    cols = st.columns(4)
    for column, label, value in zip(cols, ['Interacciones', 'Participantes', 'Decisiones incorrectas', 'Faltantes / duplicados'], [f'{eda["rows"]:,}', eda['participants'], f'{dataset["error_rate"]:.1%}', f'{eda["missing"]} / {eda["duplicates"]}']):
        column.metric(label, value)
    interpret(eda.get('interpretations'), 'summary')
    tab1, tab2, tab3, tab4 = st.tabs(['Distribuciones', 'Correlación y asociación', 'Registros', 'Origen y supuestos'])
    with tab1:
        left, right = st.columns(2, gap='large')
        groups = pd.DataFrame(eda['groups'])
        with left:
            st.subheader('Errores por escenario y nivel')
            chart(px.bar(groups.groupby(['scenario', 'difficulty']).apply(lambda group: pd.Series({'error_rate': (group.error_rate * group.rows).sum() / group.rows.sum()}), include_groups=False).reset_index(), x='scenario', y='error_rate', color='difficulty', barmode='group', color_discrete_sequence=['#24775d', '#7fa88b', '#b4c5a8'], labels={'error_rate': 'Proporción de error', 'scenario': 'Escenario', 'difficulty': 'Nivel'}), colors)
        with right:
            st.subheader('Evolución del comportamiento generado')
            chart(px.line(pd.DataFrame(eda['rounds']), x='round', y='error_rate', markers=True, labels={'round': 'Ronda', 'error_rate': 'Proporción de error'}), colors)
        interpret(eda.get('interpretations'), 'distributions')
        interpret(eda.get('interpretations'), 'evolution')
    with tab2:
        matrix = pd.DataFrame(eda['correlation'])
        chart(px.imshow(matrix, zmin=-1, zmax=1, color_continuous_scale=['#a47750', '#f4f6f1', '#24775d'], aspect='auto', labels={'color': 'Spearman'}), colors, 490)
        left, right = st.columns(2)
        with left:
            st.subheader('Variables numéricas y objetivo')
            data_table(pd.DataFrame(eda['target_correlations']), hide_index=True, width='stretch')
        with right:
            st.subheader('Variables categóricas')
            data_table(pd.DataFrame(eda['associations']), hide_index=True, width='stretch')
        interpret(eda.get('interpretations'), 'correlation')
        interpret(eda.get('interpretations'), 'association')
        st.caption(eda['note'])
    with tab3:
        data_table(pd.DataFrame(eda['preview']), hide_index=True, width='stretch', height=400)
        interpret(eda.get('interpretations'), 'records')
        if st.button('Preparar CSV del dataset', icon=':material/download:'):
            st.session_state['dataset_csv'] = (dataset['id'], call(api.download, f'/lab/datasets/{dataset["id"]}/download'))
        saved = st.session_state.get('dataset_csv')
        if saved and saved[0] == dataset['id']:
            st.download_button('Descargar datos sintéticos', saved[1], file_name='sentinel-synthetic.csv', mime='text/csv')
    with tab4:
        st.code(dataset['sha256'], language=None)
        st.caption(f'Checksum SHA-256 · Generador {dataset["generator_version"]} · Semilla {dataset["config"]["seed"]}')
        for assumption in dataset['assumptions']:
            st.markdown('— ' + assumption)
        st.json(dataset['config'], expanded=True)
        interpret(eda.get('interpretations'), 'provenance')
    if st.button('Continuar a preparación', type='primary', icon=':material/arrow_forward:'):
        jump(2)


def preparation_page(api, dataset):
    require_dataset(dataset)
    strategy = st.radio('Objetivo de generalización', ['participants', 'temporal'], format_func=lambda value: 'Participantes nuevos · Grupos separados' if value == 'participants' else 'Prácticas futuras · Orden temporal', horizontal=True, key='split_strategy')
    preview = call(api.get, f'/lab/datasets/{dataset["id"]}/partitions?split={strategy}')
    data_table(pd.DataFrame(preview['parts']), hide_index=True, width='stretch')
    st.caption('Objetivo: 70% entrenamiento, 15% validación y 15% prueba. Los tamaños exactos dependen de los grupos o las rondas.')
    left, right = st.columns([1.4, 1], gap='large')
    with left:
        st.subheader('Predictores disponibles antes de la decisión')
        data_table(pd.DataFrame([dict(variable=name, description=dataset['dictionary'][name]) for name in preview['features']]), hide_index=True, width='stretch')
    with right:
        st.subheader('Variables excluidas del modelo')
        st.write(', '.join(preview['excluded']))
        st.markdown('<div class="lab-rule">El historial se calcula antes de observar la respuesta actual. La habilidad latente del generador nunca se entrega al modelo.</div>', unsafe_allow_html=True)
        st.write('Las categorías se codifican con One-Hot. El escalado se ajusta dentro de las particiones de entrenamiento. SVM usa una partición adicional para calibrar probabilidades.')
    st.caption(preview['note'])
    interpret(preview.get('interpretation'))
    if st.button('Configurar los cinco modelos', type='primary', icon=':material/arrow_forward:'):
        jump(3)


def modeling_page(api, overview, dataset):
    require_dataset(dataset)
    st.caption('Protocolo 2.0 · Optuna · Separación 70/15/15 · Cinco candidatos y una referencia de riesgo constante')
    data_table(pd.DataFrame([{'Modelo': model['label'], 'Familia': model['family']} for model in overview['models']]), hide_index=True, width='stretch')
    preset = st.radio('Presupuesto del experimento', ['Verificación rápida', 'Experimento estándar', 'Búsqueda ampliada'], index=1, horizontal=True)
    defaults = {'Verificación rápida': (1, 2, 60), 'Experimento estándar': (3, 12, 300), 'Búsqueda ampliada': (5, 30, 600)}[preset]
    with st.form('training-config'):
        a, b = st.columns(2)
        metric = a.selectbox('Criterio principal de selección', ['brier', 'f1_macro', 'balanced_accuracy'], format_func=lambda value: {'f1_macro': 'F1 macro', 'balanced_accuracy': 'Exactitud balanceada', 'brier': 'Brier · Calidad de probabilidades · Menor es mejor'}[value])
        strategy = b.selectbox('Separación de datos', ['participants', 'temporal'], index=0 if st.session_state.get('split_strategy', 'participants') == 'participants' else 1, format_func=lambda value: 'Participantes nuevos' if value == 'participants' else 'Prácticas futuras')
        a, b, c = st.columns(3)
        repetitions = a.number_input('Réplicas sintéticas independientes', 1, 5, defaults[0], key='repetitions-' + preset)
        budget = b.number_input('Ensayos Optuna por modelo y réplica', 1, 60, defaults[1], key='budget-' + preset)
        timeout = c.number_input('Máximo de segundos por estudio', 30, 1800, defaults[2], step=30, key='timeout-' + preset)
        with st.expander('Controles de entrenamiento y diagnósticos'):
            a, b, c = st.columns(3)
            iterations = a.number_input('Máximo de iteraciones · Regresión logística', 200, 20000, 2000, step=200)
            svm_iterations = b.number_input('Máximo de iteraciones · SVM', 1000, 200000, 50000, step=1000)
            bootstrap = c.selectbox('Remuestreos estadísticos', [100, 200, 500, 1000], index=1)
            learning = st.checkbox('Calcular curvas de aprendizaje', value=True)
            robustness = st.checkbox('Evaluar tres mecanismos y dos niveles de ruido', value=True)
        st.caption(f'Hasta {int(repetitions) * 5 * int(budget)} ensayos, con validación cruzada y ajustes adicionales en Stacking. El tiempo se limita por modelo y réplica; un ajuste en curso termina antes de aplicar el límite o cancelar.')
        st.caption('La verificación rápida comprueba el circuito. Para comparar modelos usa varias réplicas. La prueba final se evalúa después de congelar el ganador.')
        submit = st.form_submit_button('Entrenar los cinco modelos', type='primary', icon=':material/model_training:')
    if submit:
        result = call(api.post, f'/lab/datasets/{dataset["id"]}/train', dict(split=strategy, repetitions=int(repetitions), search_budget=int(budget), primary_metric=metric, bootstrap_samples=bootstrap, timeout_seconds=int(timeout), max_iter=int(iterations), svm_max_iter=int(svm_iterations), learning_curves=learning, robustness=robustness))
        st.session_state['run_id'] = result['id']
        st.rerun()
    with st.expander('Fichas de modelos, hiperparámetros y parada'):
        for sheet in overview.get('model_sheets', []):
            st.markdown('**' + sheet['label'] + '** · ' + sheet['purpose'])
            st.write(sheet['search'])
            st.caption(sheet['stopping'])
        st.caption('Voting busca bases y pesos de forma conjunta. Stacking genera OOF dentro de cada fold; el combinador no aprende de las etiquetas del fold que lo evalúa.')
    run = run_selector(overview, dataset)
    if run:
        if run['status'] in ('queued', 'running'):
            watch_job(api, 'runs', run['id'])
        elif run['status'] == 'completed':
            st.success('Entrenamiento completado. Ganador por validación: ' + run['champion_label'])
            if st.button('Examinar evaluación', icon=':material/arrow_forward:'):
                jump(4)
        else:
            st.warning(run['message'])


def evaluation_page(api, overview, dataset, colors):
    run = run_selector(overview, dataset)
    if not run:
        return
    if run['status'] in ('queued', 'running'):
        watch_job(api, 'runs', run['id'])
        return
    if run['status'] != 'completed':
        st.warning(run['message'])
        return
    result = call(api.get, f'/lab/runs/{run["id"]}/results')
    winner = next(item for item in result['summary'] if item['model'] == result['champion'])
    a, b, c = st.columns([1.4, 1, 1])
    a.metric('Seleccionado por validación', winner['label'])
    b.metric('Brier · Prueba · Menor es mejor', f'{winner["test"]["brier"]:.3f}')
    c.metric('F1 macro · Prueba', f'{winner["test"]["f1_macro"]:.3f}')
    st.caption('El porcentaje de riesgo mostrado al recomendar una práctica corresponde al participante. Estas métricas evalúan la calidad predictiva del modelo.')
    tabs = st.tabs(['Comparación', 'Prueba reservada', 'Estadística', 'Explicación y trazabilidad', 'Diagnósticos de entrenamiento'])
    with tabs[0]:
        scores = pd.DataFrame([dict(model=item['label'], score=item['validation_score'], selected=item['model'] == result['champion']) for item in result['summary']])
        chart(px.bar(scores, x='score', y='model', orientation='h', color='selected', color_discrete_map={True: '#24775d', False: '#a6bdb2'}, labels={'score': 'Puntuación de validación · Mayor es mejor', 'model': ''}), colors)
        table = pd.DataFrame([{'Modelo': item['label'], 'Familia': item['family'], 'F1 macro': item['validation']['f1_macro'], 'Recall error': item['validation']['recall'], 'Precisión error': item['validation']['precision'], 'Brier': item['validation']['brier'], 'Desv. puntuación': item['validation_std'], 'ms / fila': item['predict_ms_per_row']} for item in result['summary']])
        data_table(table.style.format({column: '{:.4f}' for column in table.columns[2:]}), hide_index=True, width='stretch')
        st.caption(result['selection'])
        interpret(result.get('interpretations'), 'comparison')
        if result.get('reference'):
            reference = result['reference']
            st.subheader('Comparación con una referencia sencilla')
            data_table(pd.DataFrame([{'Método': row['label'], 'Brier validación': row['validation']['brier'], 'Brier prueba': row['test']['brier'], 'F1 macro prueba': row['test']['f1_macro']} for row in (winner, reference)]), hide_index=True, width='stretch')
            if winner['validation']['brier'] >= reference['validation']['brier']:
                st.warning('El seleccionado no mejora el Brier de la referencia en validación. Revisa el criterio elegido, los datos y la estabilidad antes de interpretar sus riesgos.')
            st.caption('La referencia aprende una probabilidad constante solo del entrenamiento. No participa como sexto candidato ni puede activarse.')
            interpret(result.get('interpretations'), 'reference')
    with tabs[1]:
        left, right = st.columns(2, gap='large')
        with left:
            st.subheader('Curvas ROC · Réplica 0')
            figure = go.Figure()
            for item in result['curves']:
                figure.add_trace(go.Scatter(x=[p['fpr'] for p in item['roc']], y=[p['tpr'] for p in item['roc']], name=next(m['label'] for m in overview['models'] if m['id'] == item['model']), mode='lines'))
            figure.add_trace(go.Scatter(x=[0, 1], y=[0, 1], name='Referencia', line=dict(dash='dash', color='#a6b2aa')))
            figure.update_layout(xaxis_title='Falsos positivos', yaxis_title='Sensibilidad')
            chart(figure, colors, 400)
            interpret(result.get('interpretations'), 'roc')
        with right:
            st.subheader('Calibración · Réplica 0')
            figure = go.Figure()
            for item in result['curves']:
                figure.add_trace(go.Scatter(x=[p['predicted'] for p in item['calibration']], y=[p['observed'] for p in item['calibration']], name=next(m['label'] for m in overview['models'] if m['id'] == item['model']), mode='lines+markers'))
            figure.add_trace(go.Scatter(x=[0, 1], y=[0, 1], name='Ideal', line=dict(dash='dash', color='#a6b2aa')))
            figure.update_layout(xaxis_title='Error estimado', yaxis_title='Error observado sintético')
            chart(figure, colors, 400)
            interpret(result.get('interpretations'), 'calibration')
        selected = next(item for item in result['repetitions'] if item['repetition'] == 0 and item['model'] == result['champion'])
        st.subheader('Matriz de confusión del seleccionado · Réplica 0')
        chart(px.imshow(selected['test']['confusion_matrix'], text_auto=True, x=['Correcta', 'Incorrecta'], y=['Correcta', 'Incorrecta'], color_continuous_scale=['#eef3ec', '#24775d'], labels={'x': 'Predicción', 'y': 'Observación sintética'}), colors, 330)
        interpret(result.get('interpretations'), 'confusion')
        st.caption('Las curvas y la matriz corresponden a la réplica 0. La tabla comparativa agrega las réplicas. La prueba no modifica la selección.')
    with tabs[2]:
        stats = result['statistics']
        if result.get('test_statistics'):
            scope = st.radio('Conjunto de la comparación estadística', ['Validación · Exploratoria', 'Prueba · Selección congelada'], horizontal=True)
            if scope.startswith('Prueba'):
                stats = result['test_statistics']
        st.write(stats['method'])
        st.caption(stats['scope'])
        data_table(pd.DataFrame(stats['comparisons']), hide_index=True, width='stretch')
        intervals = pd.DataFrame([dict(model=key, **value) for key, value in stats['intervals'].items()])
        st.subheader('Intervalos del 95% del conjunto seleccionado')
        data_table(intervals, hide_index=True, width='stretch')
        st.caption(f'{stats["samples"]} remuestreos · {stats["groups"]} grupos de participante y réplica. Diferencias pequeñas e intervalos amplios requieren interpretación prudente.')
        interpret(result.get('interpretations'), 'test_statistics' if stats is result.get('test_statistics') else 'statistics')
    with tabs[3]:
        st.subheader('Importancia por permutación · Validación · Réplica 0')
        chart(px.bar(pd.DataFrame(result['importance']).sort_values('decrease'), x='decrease', y='feature', orientation='h', labels={'decrease': 'Disminución de puntuación al permutar', 'feature': ''}), colors, 420)
        interpret(result.get('interpretations'), 'importance')
        st.caption('Análisis descriptivo, no causal. Las variables correlacionadas pueden compartir importancia.')
        data_table(pd.DataFrame([dict(repetition=item['repetition'], model=item['model'], parameters=str(item['parameters'])) for item in result['repetitions']]), hide_index=True, width='stretch')
        interpret(result.get('interpretations'), 'parameters')
        with st.expander('Entorno, semillas y limitaciones'):
            st.json(result['environment'])
            data_table(pd.DataFrame(result['replicas']), hide_index=True, width='stretch')
            interpret(result.get('interpretations'), 'traceability')
            for line in result['limitations']:
                st.markdown('— ' + line)
    with tabs[4]:
        diagnostics(result, colors, chart)
    if st.button('Continuar a despliegue', type='primary', icon=':material/arrow_forward:'):
        jump(5)


def deployment_page(api, overview, dataset, colors):
    run = run_selector(overview, dataset)
    if not run:
        return
    if run['status'] != 'completed':
        st.info('Elige un entrenamiento completado para activar o exportar su modelo.')
        return
    active = overview['active']
    st.subheader('Versión evaluada')
    st.write(f'**{run["champion_label"]}** · Ejecución `{run["id"][:8]}` · Réplica desplegable 0')
    st.caption('Activar utiliza el ganador por validación de esta ejecución. Puedes regresar a otra ejecución completada y activarla como versión anterior.')
    a, b, _ = st.columns([1.4, 1.1, 2])
    if a.button('Activar en Sentinel', type='primary', disabled=bool(active and active['run_id'] == run['id']), icon=':material/check_circle:'):
        call(api.post, f'/lab/runs/{run["id"]}/activate')
        st.session_state['flash'] = 'Modelo activado. El dashboard ya puede solicitar recomendaciones sintéticas.'
        st.rerun()
    if b.button('Desactivar modelo', disabled=not bool(active)):
        call(api.post, '/lab/deactivate')
        st.rerun()
    if active:
        st.success(f'Activo: {active["label"]} · {active["run_id"][:8]} · Uso sintético')
    st.divider()
    first, second, third = st.tabs(['Probar una recomendación', 'Comparar políticas', 'Exportar evidencia'])
    with first:
        if not dataset or not active:
            st.info('Selecciona un dataset y activa un modelo para probar una recomendación.')
        else:
            people = call(api.get, f'/lab/datasets/{dataset["id"]}/participants')
            a, b = st.columns([2, 1])
            person = a.selectbox('Participante sintético', [p['participant_id'] for p in people], format_func=lambda value: next(f'{p["participant_id"]} · {p["practices"]} prácticas · {p["errors"]} errores' for p in people if p['participant_id'] == value))
            target = b.slider('Riesgo objetivo del participante', 0.15, 0.6, 0.35, 0.05, help='Heurística configurable; no es el error predictivo del modelo ni un óptimo educativo demostrado.')
            if st.button('Solicitar recomendación a FastAPI', icon=':material/psychology:'):
                st.session_state['recommendation'] = call(api.post, '/lab/recommend', dict(dataset_id=dataset['id'], participant_id=person, target_error=target))
            recommendation = st.session_state.get('recommendation')
            if recommendation:
                st.caption(f'Modelo {recommendation["model"]} · Historial sintético {recommendation["participant_id"]} · Política {recommendation.get("policy_version", "1.0")}')
                data_table(pd.DataFrame(recommendation['recommendations'])[['scenario_label', 'variant', 'difficulty', 'is_legitimate', 'probability_error', 'repeat_count'] + (['selection_reason'] if 'selection_reason' in recommendation['recommendations'][0] else [])], hide_index=True, width='stretch')
                st.caption(recommendation['note'])
                st.caption('El riesgo corresponde al participante. Consulta Brier, F1 y calibración en Evaluación para valorar el modelo.')
    with second:
        comparison_panel(api, overview, run, colors, call, chart, watch_job, MECHANISMS)
    with third:
        st.subheader('Descarga científica unificada')
        completed = [item for item in overview['simulations'] if item['run_id'] == run['id'] and item['status'] == 'completed' and item.get('policy_version')]
        if completed:
            options = [item['id'] for item in completed]
            chosen = st.selectbox('Evaluación que acompaña al entrenamiento', options, format_func=lambda value: next(f'{local_time(item["created_at"])} · {value[:8]} · Política {item.get("policy_version", "2.0")}' for item in completed if item['id'] == value), key='scientific-simulation')
            st.caption('Incluye informe PDF y HTML, interpretaciones, todas las tablas y figuras exportables, datos, código y auditoría del mismo modelo. Puede tardar al preparar la primera descarga.')
            if st.button('Preparar todo con interpretaciones', type='primary', icon=':material/folder_zip:'):
                with st.spinner('Auditando y preparando el informe y las figuras…'):
                    blob = call(api.download, f'/lab/runs/{run["id"]}/scientific-package?simulation_id={chosen}')
                st.session_state['scientific_zip'] = (run['id'], chosen, blob)
            saved = st.session_state.get('scientific_zip')
            if saved and saved[:2] == (run['id'], chosen):
                st.download_button('Descargar todo con interpretaciones', saved[2], file_name=f'sentinel-scientific-{run["id"][:8]}-{chosen[:8]}.zip', mime='application/zip', icon=':material/download:')
        else:
            st.info('Completa una comparación de políticas 2.0 de este entrenamiento para reunir ambas etapas en una descarga.')
        st.divider()
        st.subheader('Paquete reproducible de entrenamiento')
        st.write('Incluye datasets por réplica, configuración, semillas, predicciones, particiones, hiperparámetros, entorno, seis tablas CSV y seis figuras PNG calculadas.')
        if st.button('Preparar paquete científico', type='primary', icon=':material/folder_zip:'):
            with st.spinner('Generando tablas y figuras a partir de los resultados…'):
                st.session_state['run_zip'] = (run['id'], call(api.download, f'/lab/runs/{run["id"]}/bundle'))
        saved = st.session_state.get('run_zip')
        if saved and saved[0] == run['id']:
            st.download_button('Descargar experimento completo', saved[1], file_name=f'sentinel-experiment-{run["id"][:8]}.zip', mime='application/zip', icon=':material/download:')


def main():
    st.session_state['_lab_table_sequence'] = 0
    if 'next_phase' in st.session_state:
        st.session_state['phase'] = st.session_state.pop('next_phase')
    if 'next_dataset' in st.session_state:
        st.session_state['dataset_id'] = st.session_state.pop('next_dataset')
    colors = apply(st.session_state.get('dark', False))
    if 'api_client' not in st.session_state:
        cookie = None if st.session_state.get('ignore_cookie') else st.context.cookies.get('sentinel_session')
        st.session_state['api_client'] = Client(cookie)
    api = st.session_state['api_client']
    try:
        overview = api.get('/lab/overview')
    except ApiError as error:
        if error.status in (401, 403):
            render_login(api, error.status)
            return
        st.error(str(error))
        return
    with st.sidebar:
        logo = Path(__file__).parent / 'assets' / 'sentinel-mark.png'
        if logo.exists():
            st.image(str(logo), width=47)
        st.markdown('<div class="lab-brand">sentinel<span>.</span><small>RESEARCH LABORATORY</small></div>', unsafe_allow_html=True)
        st.caption('CRISP-DM / MODELOS ADAPTATIVOS')
        st.divider()
        phase = st.radio('Fases del experimento', PHASES, label_visibility='collapsed', key='phase')
        st.divider()
        if overview['datasets']:
            options = [item['id'] for item in overview['datasets']]
            if st.session_state.get('dataset_id') not in options:
                st.session_state['dataset_id'] = options[0]
            dataset_id = st.selectbox('Dataset de trabajo', options, format_func=lambda value: next(f'{item["name"]} · {item["id"][:6]}' for item in overview['datasets'] if item['id'] == value), key='dataset_id')
            dataset = next(item for item in overview['datasets'] if item['id'] == dataset_id)
            st.caption(f'{dataset["rows"]:,} interacciones · Semilla {dataset["config"]["seed"]}')
        else:
            dataset = None
            st.caption('Sin datasets. Genera el primero en Datos y exploración.')
        st.toggle('Modo oscuro', key='dark', on_change=lambda: None)
        st.link_button('Volver a Sentinel', 'http://localhost:8000/#lab', icon=':material/arrow_back:', width='stretch')
        if st.button('Cerrar sesión', key='logout-lab', icon=':material/logout:', width='stretch'):
            call(api.post, '/auth/logout')
            st.session_state.clear()
            st.session_state['ignore_cookie'] = True
            st.rerun()
        st.caption('DATOS SINTÉTICOS\n\nNo representa una evaluación con personas reales.')
    index = PHASES.index(phase)
    top, tag = st.columns([4, 1])
    with top:
        st.markdown('<p class="lab-eyebrow">SENTINEL / LABORATORIO CRISP-DM</p>', unsafe_allow_html=True)
        st.title(TITLES[index])
    with tag:
        st.markdown('<div style="text-align:right;padding-top:12px"><span class="lab-tag">DATOS SINTÉTICOS</span></div>', unsafe_allow_html=True)
    st.markdown(f'<p class="lab-intro">{DESCRIPTIONS[index]}</p>', unsafe_allow_html=True)
    labels = ['Objetivo', 'Datos', 'Preparación', 'Modelado', 'Evaluación', 'Despliegue']
    st.markdown('<div class="lab-steps">' + ''.join(f'<div class="lab-step {"active" if i == index else ""}"><b>{i+1:02d}</b>{label}</div>' for i, label in enumerate(labels)) + '</div>', unsafe_allow_html=True)
    if 'flash' in st.session_state:
        st.success(st.session_state.pop('flash'))
    if index == 0:
        objective_page(overview)
    elif index == 1:
        data_page(api, dataset, colors)
    elif index == 2:
        preparation_page(api, dataset)
    elif index == 3:
        modeling_page(api, overview, dataset)
    elif index == 4:
        evaluation_page(api, overview, dataset, colors)
    else:
        deployment_page(api, overview, dataset, colors)


main()
