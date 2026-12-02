"""Sentinel-branded access screen; native Streamlit fields preserve form behavior."""
import base64
from pathlib import Path
import streamlit as st
from client import UI_URL

def render_login(api, status):
    st.html((Path(__file__).parent / 'login.css').read_text(encoding='utf-8'))
    logo_path = Path(__file__).parent / 'assets' / 'sentinel-mark.png'
    logo = 'data:image/png;base64,' + base64.b64encode(logo_path.read_bytes()).decode('ascii')
    with st.container(key='lab-login-shell', gap=None):
        editorial, access = st.columns([1.02, 1], gap=None, vertical_alignment='center')
        with editorial:
            st.html(f'''<section class="lab-login-editorial" aria-label="Sentinel, laboratorio de investigación">
              <div class="lab-login-brand"><img src="{logo}" alt=""/><div>sentinel<span>.</span><small>SECURITY AWARENESS</small></div></div>
              <div class="lab-login-orbits" aria-hidden="true"><i class="orbit outer"></i><i class="orbit middle"></i><i class="orbit inner"></i><div class="lab-login-emblem"><img src="{logo}" alt=""/></div><i class="lab-login-point one"></i><i class="lab-login-point two"></i><i class="lab-login-point three"></i><span class="orbit-label observe">EXPLORAR</span><span class="orbit-label compare">COMPARAR</span><span class="orbit-label evaluate">EVALUAR</span></div>
              <div class="lab-login-copy"><p class="lab-login-eyebrow">LABORATORIO DE INVESTIGACIÓN</p><h1>Comprender los datos.<br/>Mejorar las decisiones.</h1><p>Explora, entrena y compara modelos para construir experiencias de aprendizaje adaptativas.</p></div>
              <footer><span>Sentinel · CRISP-DM</span><span>Investigación reproducible</span></footer>
            </section>''')
        with access:
            with st.container(key='lab-login-form-panel', gap=None):
                st.html(f'''<div class="lab-login-mobile-brand"><img src="{logo}" alt=""/><span>sentinel.</span></div><div class="lab-login-lock"><img src="{logo}" alt="Sentinel" width="30" height="34"/></div><p class="lab-login-access-label">ACCESO AL LABORATORIO</p><h2 class="lab-login-heading">Bienvenido al laboratorio</h2><p class="lab-login-description">Ingresa con tu cuenta de Sentinel para continuar.</p>''')
                with st.form('lab-login', border=False):
                    email = st.text_input('Correo electrónico', value='admin@admin.com', placeholder='Ingresa tu correo electrónico', autocomplete='username', icon=':material/mail:', key='lab-login-email')
                    password = st.text_input('Contraseña', type='password', placeholder='Ingresa tu contraseña', autocomplete='current-password', icon=':material/key:', key='lab-login-password')
                    submitted = st.form_submit_button('Entrar al laboratorio', type='primary', width='stretch', icon=':material/arrow_forward:', icon_position='right')
                    if submitted:
                        if not email.strip() or not password:
                            st.error('Completa tu correo electrónico y contraseña para continuar.')
                        else:
                            # Keep errors next to the fields and never retain a password in the HTTP client.
                            from client import ApiError
                            try:
                                with st.spinner('Verificando tu acceso…'):
                                    user = api.post('/auth/login', dict(email=email.strip(), password=password))
                                if 'settings:manage' not in user.get('permissions', []):
                                    st.error('Tu cuenta no tiene acceso al laboratorio. Solicita el permiso de configuración al administrador.')
                                else:
                                    st.session_state['ignore_cookie'] = True
                                    st.rerun()
                            except ApiError as error:
                                st.error(str(error))
                if status == 403:
                    st.warning('El laboratorio requiere una cuenta con permiso de configuración.')
                st.html(f'<div class="lab-login-help"><img src="{logo}" alt="" width="17" height="19"/><p>Utiliza la misma cuenta con la que accedes a Sentinel. El laboratorio está disponible para usuarios autorizados.</p></div>')
                with st.container(key='lab-login-back'):
                    st.link_button('Volver a Sentinel', UI_URL, icon=':material/arrow_back:', width='stretch')
                st.html('<p class="lab-login-footnote">Laboratorio CRISP-DM · Datos sintéticos</p>')
