"""Structural/numerical checks; visual inspection is performed separately."""
from pathlib import Path
import json
import re
import os
from pypdf import PdfReader
from docx import Document
import pdfplumber

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT.parent
QA=Path(os.environ.get('ARTICLE_QA_DIR',str(PROJECT/'.local/articulo_qa')))
if not (QA/'Articulo_phishing_adaptativo.pdf').is_file():QA=ROOT/'entrega'
doc=Document(ROOT/'entrega/Articulo_phishing_adaptativo.docx')
reader=PdfReader(QA/'Articulo_phishing_adaptativo.pdf')
source=(ROOT/'manuscrito.md').read_text(encoding='utf-8')
stats=json.loads((ROOT/'datos/resultados.json').read_text(encoding='utf-8'))
references=json.loads((ROOT/'fuentes/referencias_apa.json').read_text(encoding='utf-8'))
pages=[]
with pdfplumber.open(QA/'Articulo_phishing_adaptativo.pdf') as pdf:
    for n,page in enumerate(pdf.pages,1):
        text=page.extract_text() or ''
        words=page.extract_words()
        outside=[w['text'] for w in words if w['x0']<45 or w['x1']>page.width-45 or w['top']<30 or w['bottom']>page.height-15]
        pages.append(dict(page=n,words=len(text.split()),start=text[:100],end=text[-85:],outside_margin=outside,table_captions=re.findall(r'Tabla\s+[1-6]\b',text),figure_captions=re.findall(r'Figura\s+[1-6]\.',text)))
full='\n'.join(p.extract_text() for p in reader.pages)
result=dict(pages=len(reader.pages),tables=len(doc.tables),figures=len(doc.inline_shapes),references=len(references),spanish_abstract_words=len(re.findall(r'\b\w+\b',source.split('### Resumen')[1].split('**Palabras clave:**')[0])),english_abstract_words=len(re.findall(r'\b\w+\b',source.split('### Abstract')[1].split('**Keywords:**')[0])),synthetic_messages=stats['n_messages'],synthetic_users=stats['n_users'],pages_detail=pages,checks={
    'six_tables':len(doc.tables)==6,
    'six_figures':len(doc.inline_shapes)==6,
    'thirteen_verified_references':len(references)==13,
    'synthetic_disclosure':'sintético' in full and 'synthetic' in full,
    'no_placeholders':all(x not in full for x in ['[TABLA:','[FIGURA:','[REFERENCIAS]','TODO','TBD']),
    'all_captions':all(f'Tabla {i}' in full and f'Figura {i}.' in full for i in range(1,7)),
    'no_outside_margin':not any(p['outside_margin'] for p in pages),
    'paragraph_borders_removed':not doc.styles.element.xpath('.//w:pBdr'),
    'no_secrets_in_main_text':not any(x in full for x in ['AUTOMATION_KEY=','ADMIN_PASSWORD=','POSTGRES_PASSWORD=']),
})
(ROOT/'datos/verificacion_manuscrito.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='pages_detail'},ensure_ascii=True))
for p in pages:print(json.dumps(p,ensure_ascii=True))
assert all(result['checks'].values()), result['checks']
