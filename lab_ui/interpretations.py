"""Display evidence-based explanations returned by FastAPI."""
import streamlit as st


def show(notes, key=None):
    item = (notes or {}).get(key) if key is not None else notes
    if not item:
        return
    st.markdown('**Interpretación · ' + item['title'] + '**')
    st.write(item['observation'])
    st.write(item['interpretation'])
    st.caption('Límite: ' + item['limitation'])
