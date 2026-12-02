"""Readable policy results, paired conditions, coverage and decision traces."""
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd
import plotly.express as px
import streamlit as st
from tables import data_table
from interpretations import show as interpret

POLICIES = {'random': 'Asignación aleatoria', 'rules': 'Reglas de referencia', 'coverage': 'Cobertura y refuerzo sin IA', 'adaptive': 'Motor adaptativo', 'adaptive_legacy': 'Motor anterior · Objetivo 35%'}
STATES = {'completed': 'Completada', 'running': 'En ejecución', 'queued': 'En cola', 'failed': 'Falló', 'cancelled': 'Cancelada', 'interrupted': 'Interrumpida'}
SCENARIOS = {'document': 'Documento compartido', 'approval': 'Aprobación de solicitud', 'account': 'Actualización de cuenta', 'survey': 'Encuesta interna', 'notice': 'Notificación interna'}


def local_time(value):
    return datetime.fromisoformat(value).astimezone(ZoneInfo('America/Lima')).strftime('%d/%m/%Y %H:%M')


def render_results(api, identifier, result, colors, call, chart, mechanisms):
    labels = {**POLICIES, **result.get('policy_labels', {})}
    modern = bool(result.get('policy_version'))
    if not modern:
        st.info('Resultado anterior a la cobertura obligatoria. Se conserva su evaluación original de tres estrategias. Ejecuta una comparación nueva para evaluar la versión 2.0.')
    st.caption(f'{len(result["policies"])} estrategias · Mismo modelo: {result["model"]} · Política {result.get("policy_version", "1.0")}')
    tabs = st.tabs(['Resultados', 'Cobertura de escenarios', 'Recorrido del participante', 'Condiciones y protocolo'])
    palette = {labels['adaptive']: colors['accent'], labels['random']: '#9a8b73', labels['rules']: '#738e9c', labels['coverage']: '#73956a', labels['adaptive_legacy']: '#ad8091'}
    with tabs[0]:
        table = pd.DataFrame([{'Estrategia': labels[row['policy']], 'Aciertos antes': row['pre_accuracy'], 'Aciertos después': row['post_accuracy'], 'Mejora (puntos)': row['gain'] * 100} for row in result['policies']])
        data_table(table.style.format({'Aciertos antes': '{:.2%}', 'Aciertos después': '{:.2%}', 'Mejora (puntos)': '{:+.2f}'}), hide_index=True, width='stretch')
        figure = px.line(pd.DataFrame(result['rounds']).replace({'policy': labels}), x='round', y='error', color='policy', markers=True, color_discrete_map=palette, labels={'round': 'Ronda', 'error': 'Errores durante las prácticas', 'policy': 'Estrategia'})
        figure.update_yaxes(tickformat='.0%')
        chart(figure, colors)
        interpret(result.get('interpretations'), 'results')
        st.subheader('Ventaja del motor en el examen final')
        rows = [{'Referencia': labels[row['baseline']], 'Diferencia (puntos)': row['difference'] * 100, 'IC 95% · Desde': row['ci_low'] * 100, 'IC 95% · Hasta': row['ci_high'] * 100, **({'p ajustado Holm': row['p_holm']} if 'p_holm' in row else {})} for row in result['comparisons']]
        table = pd.DataFrame(rows)
        data_table(table.style.format({name: '{:.4f}' if name == 'p ajustado Holm' else '{:+.2f}' for name in table.columns if name != 'Referencia'}), hide_index=True, width='stretch')
        st.caption('Diferencia = aciertos del motor adaptativo menos aciertos de la referencia. Positiva favorece al motor; negativa favorece a la referencia. Los intervalos pueden incluir cero. Los errores durante prácticas y el resultado del examen final miden cosas diferentes.')
        interpret(result.get('interpretations'), 'comparisons')
        if modern:
            st.caption(result['statistics']['scope'])
    with tabs[1]:
        if modern:
            table = pd.DataFrame(result['coverage']).replace({'policy': labels}).rename(columns={'policy': 'Estrategia', 'mean_scenarios': 'Escenarios por participante', 'full_coverage_rate': 'Recorrieron los 5 escenarios', 'evaluations': 'Evaluaciones'})
            data_table(table.style.format({'Escenarios por participante': '{:.2f}', 'Recorrieron los 5 escenarios': '{:.1%}'}), hide_index=True, width='stretch')
            composition = pd.DataFrame(result['composition']).replace({'policy': labels, 'scenario': SCENARIOS})
            figure = px.bar(composition, x='scenario', y='share', color='policy', barmode='group', color_discrete_map=palette, labels={'scenario': 'Escenario', 'share': 'Proporción de prácticas', 'policy': 'Estrategia'})
            figure.update_yaxes(tickformat='.0%')
            chart(figure, colors, 410)
            interpret(result.get('interpretations'), 'coverage')
            st.caption('Con cinco o más rondas, el motor y la referencia sin IA deben recorrer los cinco escenarios. Ambos comparten reglas de cobertura, refuerzo y progresión; la referencia usa riesgo constante en lugar de probabilidades de IA.')
        else:
            st.info('Esta ejecución anterior no incluye el diagnóstico de cobertura. Sus resultados se conservan sin recalcularlos.')
    with tabs[2]:
        if modern:
            config = result['config']
            a, b, c = st.columns(3)
            person = a.selectbox('Perfil de evaluación', [f'E{number + 1:04d}' for number in range(config['participants'])], key='trace-profile')
            repetition = b.selectbox('Réplica del recorrido', list(range(config['repetitions'])), format_func=lambda value: str(value + 1), key='trace-repetition')
            values = list(mechanisms) if config['all_mechanisms'] else [config['mechanism']]
            mechanism = c.selectbox('Mecanismo del recorrido', values, format_func=mechanisms.get, key='trace-mechanism')
            rows = call(api.get, f'/lab/simulations/{identifier}/trace?participant_id={person}&repetition={repetition}&mechanism={mechanism}')['rows']
            frame = pd.DataFrame(rows)
            frame = frame[['policy', 'round', 'scenario', 'difficulty', 'variant', 'is_legitimate', 'error', 'scenarios_seen_before', 'scenario_count_before', 'selection_reason']].replace({'policy': labels, 'scenario': SCENARIOS, 'is_legitimate': {0: 'Phishing simulado', 1: 'Control legítimo'}, 'error': {0: 'Correcta', 1: 'Incorrecta'}})
            frame.columns = ['Estrategia', 'Ronda', 'Escenario', 'Nivel', 'Variante', 'Tipo', 'Decisión', 'Escenarios vistos antes', 'Prácticas previas del tema', 'Motivo de selección']
            data_table(frame, hide_index=True, width='stretch', height=540)
            interpret(result.get('interpretations'), 'trace')
            st.caption('Cada fila explica una elección real de esta simulación. La política solo consulta respuestas anteriores y, cuando corresponde, riesgos del modelo; no accede a la habilidad oculta del simulador.')
        else:
            st.info('Puedes consultar los registros originales descargando esta simulación.')
    with tabs[3]:
        if modern:
            st.write(f'{result["profiles"]} perfiles sintéticos · {result["evaluations"]} evaluaciones por estrategia · Modelo congelado {result["run_id"][:8]}')
            table = pd.DataFrame(result['condition_summary']).replace({'policy': labels, 'mechanism': mechanisms}).rename(columns={'repetition': 'Réplica', 'seed': 'Semilla', 'mechanism': 'Mecanismo', 'policy': 'Estrategia', 'pre_accuracy': 'Aciertos antes', 'post_accuracy': 'Aciertos después', 'gain': 'Mejora'})
            table['Réplica'] += 1
            data_table(table.style.format({'Aciertos antes': '{:.2%}', 'Aciertos después': '{:.2%}', 'Mejora': '{:+.2%}'}), hide_index=True, width='stretch')
            st.caption(result['statistics']['method'])
            st.caption('Los mismos perfiles se reutilizan entre mecanismos. Las condiciones se promedian por persona antes de calcular los intervalos para conservar esa dependencia.')
        interpret(result.get('interpretations'), 'conditions')
        for assumption in result['assumptions']:
            st.caption(assumption)
    if st.button('Preparar descarga de simulación'):
        st.session_state['simulation_zip'] = (identifier, call(api.download, f'/lab/simulations/{identifier}/download'))
    saved = st.session_state.get('simulation_zip')
    if saved and saved[0] == identifier:
        st.download_button('Descargar comparación', saved[1], file_name=f'sentinel-policies-{identifier[:8]}.zip', mime='application/zip')


def comparison_panel(api, overview, run, colors, call, chart, watch_job, mechanisms):
    st.write('Compara estrategias usando el mismo modelo y el mismo examen final. La cobertura y el refuerzo sin IA permiten examinar qué añaden las probabilidades del modelo.')
    scope = st.radio('Alcance de la evaluación', ['Una condición', 'Varias semillas y mecanismos'], horizontal=True, key='policy-scope')
    expanded = scope != 'Una condición'
    with st.form('simulation-config'):
        a, b, c = st.columns(3)
        participants = a.number_input('Participantes de evaluación', 12, 100, 100 if expanded else 24, key='eval-people-' + scope)
        rounds = b.number_input('Rondas de intervención', 3, 12, 6)
        seed = c.number_input('Semilla de evaluación', 0, 2147483647, 9001 if expanded else 8128, key='eval-seed-' + scope)
        a, b = st.columns(2)
        repetitions = a.number_input('Réplicas con semillas distintas', 1, 5, 3 if expanded else 1, key='eval-reps-' + scope)
        mechanism = b.selectbox('Comportamiento de evaluación', list(mechanisms), format_func=mechanisms.get, key='evaluation-mechanism')
        all_mechanisms = st.checkbox('Evaluar los tres mecanismos', value=expanded, key='eval-all-' + scope)
        legacy = st.checkbox('Comparar también con la estrategia anterior', value=False)
        a, b = st.columns(2)
        learning = a.slider('Aprendizaje supuesto en evaluación', 0.0, 0.35, 0.12, 0.01)
        noise = b.slider('Ruido en evaluación', 0.0, 0.3, 0.08, 0.01)
        st.caption('Conserva seis o más rondas para comprobar cobertura y refuerzo. Cada réplica suma 1009 a la semilla. La evaluación ampliada tarda más y conserva todas las condiciones, incluyendo resultados desfavorables.')
        submitted = st.form_submit_button('Ejecutar comparación de políticas', type='primary')
    if submitted:
        job = call(api.post, f'/lab/runs/{run["id"]}/simulate', dict(participants=int(participants), rounds=int(rounds), seed=int(seed), mechanism=mechanism, learning_rate=learning, noise=noise, repetitions=int(repetitions), all_mechanisms=all_mechanisms, include_legacy=legacy))
        st.session_state['simulation_id'] = job['id']
        st.rerun()
    simulations = [item for item in overview['simulations'] if item['run_id'] == run['id']]
    if not simulations:
        return
    options = [item['id'] for item in simulations]
    if st.session_state.get('simulation_id') not in options:
        st.session_state['simulation_id'] = options[0]
    # Stable labels: changing job state is shown separately using fresh metadata,
    # rather than retaining a stale 'running' label inside the select widget.
    identifier = st.selectbox('Comparación de políticas', options, key='simulation_id', format_func=lambda value: next(f'{local_time(item["created_at"])} · {value[:8]} · Política {item.get("policy_version", "1.0")}' for item in simulations if item['id'] == value))
    simulation = call(api.get, f'/lab/simulations/{identifier}')
    st.caption('Estado actual: ' + STATES.get(simulation['status'], simulation['status']))
    if simulation['status'] in ('running', 'queued'):
        watch_job(api, 'simulations', identifier)
    elif simulation['status'] == 'completed':
        result = call(api.get, f'/lab/simulations/{identifier}/results')
        render_results(api, identifier, result, colors, call, chart, mechanisms)
    else:
        st.warning(simulation['message'])
