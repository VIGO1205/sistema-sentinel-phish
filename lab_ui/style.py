import streamlit as st
from pathlib import Path


def apply(dark=False):
    colors = dict(bg='#111b16', surface='#19261f', soft='#213129', text='#e2ece4', secondary='#a8b9ac', border='#34483a', accent='#88d0ae') if dark else dict(bg='#f7f9f6', surface='#ffffff', soft='#eef3ec', text='#243e32', secondary='#6c7e70', border='#dce5db', accent='#24775d')
    colors.update(mode='dark' if dark else 'light', hover='#2a4033' if dark else '#e9f1e8', alternate='#1c2b23' if dark else '#f8faf7', muted='#96ac9c' if dark else '#738773', on_accent='#11251b' if dark else '#ffffff')
    st.html('''<style>
    :root{--lab-bg:BG;--lab-surface:SURFACE;--lab-soft:SOFT;--lab-text:TEXT;--lab-secondary:SECONDARY;--lab-border:BORDER;--lab-accent:ACCENT;}
    .stApp,[data-testid="stHeader"]{background:var(--lab-bg);color:var(--lab-text)}
    [data-testid="stAppViewBlockContainer"]{max-width:1350px;padding:2.8rem 3.5rem 3rem}
    [data-testid="stSidebar"]{background:#192e25;border-right:1px solid #30473a;min-width:265px;max-width:290px}
    [data-testid="stSidebar"] *{color:#d6e3d8}
    [data-testid="stSidebar"] [data-baseweb="select"] *{color:var(--lab-text)}
    [data-testid="stSidebar"] .stButton button,[data-testid="stSidebar"] .stLinkButton a{background:#233e30;border-color:#3b5847}
    [data-testid="stSidebar"] .stCaption p{color:#9bb29f;font-size:11px;line-height:1.8}
    [data-testid="stSidebar"] [role="radiogroup"]{gap:4px}
    [data-testid="stSidebar"] [role="radiogroup"] label{padding:12px 10px;border-radius:6px;transition:background .15s;min-height:46px}
    [data-testid="stSidebar"] [role="radiogroup"] label:hover{background:#2c4336}
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){background:#304a3a}
    [data-testid="stSidebar"] [role="radiogroup"] label>div:first-child{display:none}
    h1,h2,h3,h4,p,label{color:var(--lab-text)}
    h1{font-size:2.3rem!important;font-weight:500!important;letter-spacing:-1.2px!important;padding:.35rem 0 .7rem!important}
    h2{font-size:1.2rem!important;font-weight:550!important;letter-spacing:-.3px!important}
    h3{font-size:1.02rem!important;font-weight:550!important}
    .stCaption p{color:var(--lab-secondary);line-height:1.8}
    .lab-eyebrow{font-size:10px;color:var(--lab-secondary);letter-spacing:2px;margin-bottom:7px}
    .lab-brand{font-size:29px;font-weight:650;letter-spacing:-1px;color:#edf3e5;margin:2px 0 4px}
    .lab-brand span{color:#b7ce8d}.lab-brand small{display:block;font-size:9px;letter-spacing:2.5px;font-weight:400;color:#adbf9e;margin-top:7px}
    .lab-tag{display:inline-block;font-size:10px;font-weight:550;letter-spacing:1px;padding:7px 10px;border:1px solid var(--lab-border);border-radius:4px;color:var(--lab-accent);background:var(--lab-soft)}
    .lab-intro{color:var(--lab-secondary);font-size:14px;line-height:1.8;max-width:780px;margin-bottom:25px}
    .lab-rule{padding:15px 0 15px 17px;border-left:2px solid var(--lab-accent);color:var(--lab-secondary);font-size:13px;line-height:1.8;margin:15px 0 24px}
    .lab-steps{display:grid;grid-template-columns:repeat(6,1fr);border-block:1px solid var(--lab-border);margin:20px 0 30px;gap:10px;padding:17px 0}
    .lab-step{font-size:10px;color:var(--lab-secondary);text-align:center;line-height:1.6}
    .lab-step b{display:block;margin:0 auto 7px;font-size:12px;font-weight:500;color:var(--lab-secondary)}
    .lab-step.active,.lab-step.active b{color:var(--lab-accent);font-weight:650}
    [data-testid="stMetric"]{padding:9px 0 22px;border-bottom:1px solid var(--lab-border)}
    [data-testid="stMetricLabel"] p{font-size:12px;color:var(--lab-secondary)}
    [data-testid="stMetricValue"]{font-size:2rem;font-weight:450;letter-spacing:-1px;color:var(--lab-text)}
    [data-testid="stMetricValue"] div{white-space:normal;overflow-wrap:anywhere}
    [data-testid="stForm"]{border:0!important;padding:0!important}
    .stButton button,.stDownloadButton button,.stLinkButton a{min-height:41px;border-radius:6px;font-weight:500;font-size:12px;transition:transform .15s,background .15s}
    .stButton button:hover,.stDownloadButton button:hover{transform:translateY(-1px)}
    .stButton button[kind="primary"],.stFormSubmitButton button[kind="primary"]{background:var(--lab-accent);border-color:var(--lab-accent);color:var(--lab-surface)}
    .stButton button[kind="primary"] p,.stFormSubmitButton button[kind="primary"] p{color:var(--lab-surface)}
    .stTextInput input,.stNumberInput input,.stTextArea textarea,[data-baseweb="select"]>div{background:var(--lab-surface)!important;color:var(--lab-text)!important;border-color:var(--lab-border)!important}
    [data-testid="stExpander"],[data-testid="stDataFrame"]{border-color:var(--lab-border)!important}
    hr{border-color:var(--lab-border)!important}
    [data-testid="stToolbar"]{visibility:hidden}
    .stMain{animation:lab-in .3s ease-out}@keyframes lab-in{from{opacity:.45;transform:translateY(5px)}to{opacity:1;transform:translateY(0)}}
    @media(prefers-reduced-motion:reduce){.stMain{animation:none}.stButton button{transition:none}}
    @media(max-width:760px){[data-testid="stAppViewBlockContainer"]{padding:2.2rem 1.2rem}.lab-steps{gap:5px}.lab-step{font-size:8px}h1{font-size:1.8rem!important}}
    </style>'''.replace('SECONDARY', colors['secondary']).replace('SURFACE', colors['surface']).replace('BORDER', colors['border']).replace('ACCENT', colors['accent']).replace('TEXT', colors['text']).replace('SOFT', colors['soft']).replace('BG', colors['bg']))
    primary_hover = '#a2debf' if dark else '#1d624e'
    variables = f':root{{--lab-color-scheme:{colors["mode"]};--lab-muted:{colors["muted"]};--lab-hover:{colors["hover"]};--lab-row-alternate:{colors["alternate"]};--lab-on-accent:{colors["on_accent"]};--lab-primary-hover:{primary_hover};}}'
    stylesheet = (Path(__file__).parent / 'theme.css').read_text(encoding='utf-8')
    st.html(stylesheet.replace('<style>', '<style>' + variables, 1))
    return colors
