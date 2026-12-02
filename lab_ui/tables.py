"""Read-only, accessible HTML tables that follow the session's appearance.

Streamlit's canvas dataframe uses the browser's native theme, independently of
our session toggle. Native HTML keeps headers, body and scroll surfaces coherent.
Sorting/filtering and CSV export stay available through an inline, collapsible options section.
"""
from html import escape
import pandas as pd
from pandas.io.formats.style import Styler
import streamlit as st


def data_table(data, *, hide_index=True, width='stretch', height=None):
    number = st.session_state.get('_lab_table_sequence', 0)
    st.session_state['_lab_table_sequence'] = number + 1
    key = f'lab-table-{number}'
    styled = isinstance(data, Styler)
    frame = data.data.copy() if styled else pd.DataFrame(data).copy()
    count = len(frame)
    with st.container(key=key, gap=None):
        with st.expander('Opciones de tabla', icon=':material/tune:', expanded=False), st.container(key=key + '-options', gap='small'):
            query = st.text_input('Buscar en esta tabla', placeholder='Escribe para filtrar…', key=key + '-search')
            sort = st.selectbox('Ordenar por', [''] + list(frame.columns), format_func=lambda value: 'Orden original' if value == '' else str(value), key=key + '-sort')
            descending = st.checkbox('Orden descendente', key=key + '-descending')
            if query:
                mask = frame.astype(str).apply(lambda column: column.str.contains(query, case=False, regex=False)).any(axis=1)
                frame = frame.loc[mask]
            if sort != '':
                frame = frame.sort_values(sort, ascending=not descending, kind='stable', na_position='last')
            csv = frame.copy()
            # CSV cells remain safe when opened by a spreadsheet application.
            for column in csv.select_dtypes(include=['object', 'string']).columns:
                csv[column] = csv[column].map(lambda value: "'" + value if isinstance(value, str) and value.startswith(('=', '+', '-', '@')) else value)
            st.download_button('Descargar CSV', csv.to_csv(index=not hide_index).encode('utf-8-sig'), file_name=f'sentinel-tabla-{number + 1}.csv', mime='text/csv', key=key + '-download', icon=':material/download:')
        if frame.empty:
            st.caption('No hay filas que coincidan con la búsqueda.')
            return
        # Render each cell explicitly: preserve existing number formats and escape
        # all text from datasets/API. No arbitrary HTML is accepted from the data.
        formatters = getattr(data, '_display_funcs', {}) if styled else {}
        headings = ('' if hide_index else '<th scope="col">Índice</th>') + ''.join(f'<th scope="col">{escape(str(column))}</th>' for column in frame.columns)
        rows = []
        for index, values in frame.iterrows():
            cells = '' if hide_index else f'<th scope="row">{escape(str(index))}</th>'
            source_index = data.data.index.get_loc(index) if styled else None
            for column_index, value in enumerate(values):
                numeric = pd.api.types.is_number(value) and not isinstance(value, bool)
                formatter = formatters.get((source_index, column_index)) if styled else None
                if pd.isna(value):
                    text = '—'
                elif formatter:
                    text = str(formatter(value))
                elif isinstance(value, float):
                    text = f'{value:.4f}'
                else:
                    text = str(value)
                cells += f'<td class="{"numeric" if numeric else "text"}">{escape(text)}</td>'
            rows.append('<tr>' + cells + '</tr>')
        maximum = min(max(int(height), 180), 650) if isinstance(height, (int, float)) else 420
        st.html(f'<div class="lab-table-scroll" style="max-height:{maximum}px" role="region" aria-label="Tabla de resultados, desplazable" tabindex="0"><table class="lab-data-table"><thead><tr>{headings}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')
        if query:
            st.caption(f'{len(frame)} de {count} filas')
