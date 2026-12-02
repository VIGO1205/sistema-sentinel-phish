"""Training diagnostics shared by the evaluation workspace."""
import pandas as pd
import plotly.express as px
import streamlit as st
from tables import data_table
from interpretations import show as interpret


def diagnostics(result, colors, chart):
    if not result.get('protocol_version'):
        st.info('Esta ejecución utiliza el protocolo anterior. Crea un entrenamiento nuevo para obtener Optuna y los diagnósticos ampliados.')
        return
    labels = {row['model']: row['label'] for row in result['summary']}
    a, b, c = st.columns(3)
    completed = sum(row['completed'] for row in result['studies'])
    a.metric('Ensayos completados', completed)
    b.metric('Ensayos podados', sum(row['pruned'] for row in result['studies']))
    c.metric('Ensayos rechazados', sum(row['failed'] for row in result['studies']))
    tab1, tab2, tab3, tab4 = st.tabs(['Optimización', 'Aprendizaje', 'Robustez', 'Errores por segmento'])
    with tab1:
        model = st.selectbox('Modelo optimizado', list(labels), format_func=labels.get, key='optimization-model')
        rows = [row for row in result['searches'] if row['model'] == model]
        valid = [dict(ensayo=row['trial'] + 1, replica=str(row['repetition'] + 1), puntuacion=row['cv_score']) for row in rows if row['state'] == 'COMPLETE']
        if valid:
            chart(px.line(pd.DataFrame(valid), x='ensayo', y='puntuacion', color='replica', markers=True, labels={'ensayo': 'Ensayo Optuna', 'puntuacion': 'Puntuación CV · Mayor es mejor', 'replica': 'Réplica'}), colors)
        data_table(pd.DataFrame([{'Réplica': row['repetition'] + 1, 'Ensayo': row['trial'] + 1, 'Estado': row['state'], 'Puntuación CV': row['cv_score'], 'Segundos': row['seconds'], 'Configuración': str(row['parameters'])} for row in rows]), hide_index=True, width='stretch')
        data_table(pd.DataFrame(result['studies']), hide_index=True, width='stretch')
        interpret(result.get('interpretations'), 'optimization.' + model)
        st.caption('Optuna usa únicamente folds de entrenamiento. La poda se aplica entre folds; los límites de tiempo se comprueban entre ensayos. Un ajuste sin convergencia se rechaza.')
    with tab2:
        if not result['learning_curves']:
            st.info('Las curvas de aprendizaje se desactivaron en esta ejecución.')
        else:
            model = st.selectbox('Modelo de la curva', list(labels), format_func=labels.get, key='learning-model')
            selected = [row for row in result['learning_curves'] if row['model'] == model]
            points = [dict(filas=row['rows'], conjunto=label, brier=row[key]) for row in selected if row['status'] == 'completed' for label, key in [('Entrenamiento', 'train_brier'), ('Validación', 'validation_brier')]]
            if points:
                chart(px.line(pd.DataFrame(points), x='filas', y='brier', color='conjunto', markers=True, labels={'filas': 'Filas de entrenamiento', 'brier': 'Brier · Menor es mejor', 'conjunto': ''}), colors)
            data_table(pd.DataFrame(selected), hide_index=True, width='stretch')
            interpret(result.get('interpretations'), 'learning.' + model)
            st.caption('Configuración congelada y réplica 0. Una brecha grande puede indicar sobreajuste. Estos puntos no son validación independiente; los tamaños temporales insuficientes se muestran como no disponibles.')
    with tab3:
        if not result['robustness']:
            st.info('Las pruebas de sensibilidad se desactivaron en esta ejecución.')
        else:
            model = st.selectbox('Modelo bajo distintas condiciones', list(labels), format_func=labels.get, key='stress-model')
            rows = pd.DataFrame([row for row in result['robustness'] if row['model'] == model])
            rows['Ruido'] = rows.noise.map(lambda value: f'{value:.0%}')
            chart(px.bar(rows, x='mechanism', y='brier', color='Ruido', barmode='group', labels={'mechanism': 'Mecanismo sintético', 'brier': 'Brier · Menor es mejor'}), colors)
            data_table(rows, hide_index=True, width='stretch')
            interpret(result.get('interpretations'), 'robustness.' + model)
            st.caption('Nuevos participantes sintéticos, tres mecanismos y dos niveles de ruido. Se mantiene el modelo de la réplica 0, sin reajustarlo ni cambiar el ganador. Condiciones emparejadas por semilla; no son seis réplicas independientes.')
    with tab4:
        st.write('Modelo seleccionado · Prueba reservada · Réplica 0')
        rows = pd.DataFrame(result['segments']).rename(columns={'scenario': 'Escenario', 'difficulty': 'Nivel', 'is_legitimate': 'Control legítimo', 'rows': 'Decisiones', 'observed_error': 'Error del participante observado', 'estimated_error': 'Riesgo estimado medio', 'brier': 'Brier', 'classification_error': 'Error de clasificación del modelo'})
        data_table(rows, hide_index=True, width='stretch')
        interpret(result.get('interpretations'), 'segments')
        st.caption('El riesgo del participante y el error de clasificación del modelo son cantidades diferentes. Los segmentos pequeños producen estimaciones inestables.')
