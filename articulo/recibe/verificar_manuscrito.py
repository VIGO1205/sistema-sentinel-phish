"""Check editorial structure, source provenance and numerical consistency."""
import hashlib
import io
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile
from docx import Document
from PIL import Image
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
docfile=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else HERE/'entrega/Articulo_Sentinel_ReCIBE_Revisado.docx'
source=(HERE/'manuscrito_resuelto.txt').read_text(encoding='utf-8')
doc=Document(docfile)
checks=[]
def check(value,label):
    assert value,label
    checks.append(label)
check(len(doc.tables)==6,'Seis tablas editables')
check(len(doc.inline_shapes)==10,'Seis figuras y cuatro ecuaciones')
check(len(re.findall(r'^@FIGURE [1-6]$',source,re.M))==6,'Figuras consecutivas')
check(len(re.findall(r'^@TABLE [1-6]$',source,re.M))==6,'Tablas consecutivas')
abstracts={key:source.split('@ABSTRACT_'+key+'\n',1)[1].split('@KEYWORDS_'+key,1)[0].strip() for key in ('ES','EN')}
for language,text in abstracts.items():check(len(text.split())<=250,'Resumen '+language+' dentro de 250 palabras')
for language in ('ES','EN'):
    keywords=source.split('@KEYWORDS_'+language+' ',1)[1].split('\n',1)[0]
    check(3<=len(keywords.split(';'))<=8,'Palabras clave '+language+' entre 3 y 8')
check('600 perfiles' not in source and '8\u202f400' not in source and '8 400' not in source,'No se mezcló el estudio anterior')
check('{{' not in source,'Variables numéricas resueltas')
check(doc.core_properties.author=='' and doc.core_properties.last_modified_by=='','Propiedades sin identidad de autores')
headings=[p.text for p in doc.paragraphs if p.style.name=='Heading 1']
check(headings[-2:]==['8 Declaración de uso de IA','9 Referencias'],'Declaración de IA inmediatamente antes de referencias')
for sec in doc.sections:
    cols=sec._sectPr.find('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}cols')
    check(cols is None or cols.get('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}num','1')=='1','Una columna')
for n in range(1,5):
    with Image.open(HERE/f'material/ecuacion_{n}.png') as im:
        check(all(abs(v-600)<1 for v in im.info['dpi']),f'Ecuación {n} a 600 dpi')
with ZipFile(docfile) as z:
    xml=''.join(z.read(name).decode('utf-8') for name in z.namelist() if name.endswith('.xml'))
    check('admin@admin.com' not in xml and 'benkr' not in xml,'Sin correo de acceso ni ruta personal en el Word')
    check('turn40search' not in xml and '\\frac' not in xml,'Sin tokens de herramientas ni LaTeX sin renderizar')
with ZipFile(ROOT/'articulo/evidencia_final/Evidencia_cientifica_Sentinel.zip') as z:
    manifest=json.loads(z.read('manifiesto_sha256.json'))
    for name in ['entrenamiento/results.json','evaluacion_politicas/results.json','datos/dataset_original.csv']:
        local=(HERE/'evidencia'/name).read_bytes()
        check(hashlib.sha256(local).hexdigest()==manifest['files'][name]['sha256'],'Fuente original íntegra '+name)
    r=json.loads(z.read('entrenamiento/results.json'))
    e=json.loads(z.read('evaluacion_politicas/results.json'))
tables=json.loads((HERE/'material/tablas.json').read_text(encoding='utf-8'))
for row,summary in zip(tables['3']['rows'][:5],r['summary']):
    check(row[2].startswith(f'{summary["test"]["brier"]:.4f}'.replace('.',',')),'Brier de prueba en tabla 3 '+summary['model'])
for row,comparison in zip(tables['6']['rows'],e['comparisons']):
    check(row[1]==f'{comparison["difference"]*100:.3f}'.replace('.',','),'Diferencia pareada en tabla 6 '+comparison['baseline'])
refs=json.loads((HERE/'material/bibliografia.json').read_text(encoding='utf-8'))
surname={'akiba2019':'Akiba','breiman2001':'Breiman','cawley2010':'Cawley','cortes1995':'Cortes','dawkins2023':'Dawkins','ho2025':'Ho et al.','holm1979':'Holm','ibm':'IBM','kapoor2023':'Kapoor','lain2022':'Lain','morris2019':'Morris','pedregosa2011':'Pedregosa','rozema2026':'Rozema','steves2020':'Steves','vancalster2019':'Van Calster','wolpert1992':'Wolpert'}
for ref in refs:
    check(surname[ref['key']] in source,'Referencia citada '+ref['key'])
    if ref.get('metadata'):check((HERE/ref['metadata']).exists(),'Metadatos disponibles '+ref['key'])
render=(Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'.local/recibe/render-revision-final')/'revision.json'
if render.exists():
    qa=json.loads(render.read_text(encoding='utf-8'))
    check(not qa['out_of_bounds'] and not qa['empty_pages'],'PDF renderizado sin texto fuera de márgenes ni páginas vacías')
    pages=qa['pages']
else:pages=None
results=source.split('# 4 Resultados',1)[1].split('# 5 Discusión',1)[0]
discussion=source.split('# 5 Discusión',1)[1].split('# 6 Conclusiones',1)[0]
record=dict(passed=True,checks=checks,check_count=len(checks),pages=pages,abstract_words={k:len(v.split()) for k,v in abstracts.items()},results_words=len(results.split()),discussion_words=len(discussion.split()),references=len(refs),tables=6,figures=6,equations=4,docx_sha256=hashlib.sha256(docfile.read_bytes()).hexdigest(),pending=['Datos de autoría y correspondencia en archivo separado','Financiamiento, conflictos y contribuciones','Modalidad de disponibilidad de datos y código','Declaración y notas de uso de IA a cargo de los autores','Revisión humana y comprobación de similitud antes del envío'])
(HERE/'entrega/Verificacion_manuscrito.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in record.items() if k!='checks'},ensure_ascii=False,indent=2))
