from pathlib import Path
from zipfile import ZipFile
import hashlib,json,re
from docx import Document
from docx.oxml.ns import qn
from PIL import Image
import pdfplumber

HERE=Path(__file__).resolve().parent
OUT=HERE/'anexo_metodologico'
FILE=OUT/'Informe_metodologico_Sentinel.docx'
RENDER=HERE.parents[1]/'.local/recibe/render-anexo-final'
doc=Document(FILE)
data=json.loads((HERE/'evidencia/entrenamiento/results.json').read_text())
checks=[]
def check(condition,label):
    assert condition,label
    checks.append(label)

check(len(doc.tables)==4,'Cuatro tablas editables para las cuatro solicitudes tabulares')
check(len(doc.inline_shapes)==1,'Un diagrama de bloques insertado')
check(len(doc.element.xpath('.//m:oMath'))==22,'Veintidós expresiones matemáticas editables en doce apartados')
paragraphs=list(doc.paragraphs)+[p for t in doc.tables for row in t.rows for c in row.cells for p in c.paragraphs]+[p for s in doc.sections for p in s.footer.paragraphs]
runs=[r for p in paragraphs for r in p.runs if r.text]
check(all(r.font.name=='Times New Roman' for r in runs),'Todo el texto convencional usa Times New Roman')
check(all(r.font.size.pt==12 for r in runs),'Todo el texto convencional está a doce puntos')
check(all(str(r.font.color.rgb)=='000000' for r in runs),'Todo el texto convencional es negro')
mathruns=doc.element.xpath('.//m:r/w:rPr')
check(all(r.find(qn('w:rFonts')).get(qn('w:ascii'))=='Times New Roman' for r in mathruns),'Tipografía matemática declarada Times New Roman')
check(all(r.find(qn('w:sz')).get(qn('w:val'))=='24' for r in mathruns),'Tamaño base matemático de doce puntos; subíndices proporcionales')
check(all(r.find(qn('w:color')).get(qn('w:val'))=='000000' for r in mathruns),'Fórmulas en negro')
check(not doc.styles['Title'].element.xpath('.//w:pBdr'),'Título sin borde decorativo')
check(len(doc.tables[3].rows)==6,'Los cinco modelos aparecen en la comparación')
keys=['f1_macro','precision','recall','accuracy','balanced_accuracy','brier','roc_auc','pr_auc']
for row,summary in zip(doc.tables[3].rows[1:],data['summary']):
    check(row.cells[0].text==summary['label'],'Modelo correcto '+summary['model'])
    for key,line in zip(keys,row.cells[1].text.splitlines()):
        expected=f'{summary["test"][key]:.4f}'.replace('.',',')
        check(line.endswith(expected),'Métrica '+key+' de '+summary['model']+' conforme al registro de prueba')
    check(f'{summary["fit_seconds"]:.2f}'.replace('.',',')+' s' in row.cells[2].text,'Tiempo de búsqueda y ajuste '+summary['model'])
    check(f'{summary["predict_ms_per_row"]:.4f}'.replace('.',',')+' ms/fila' in row.cells[2].text,'Tiempo de predicción '+summary['model'])
text='\n'.join(p.text for p in doc.paragraphs)
check('no se calcularon' in text.lower() or 'No se realizaron análisis SHAP' in text,'Alcance de explicaciones explícito')
check('55,83 %' in text and '60,00 %' in text,'Diferenciación entre réplica operativa y promedio')
check('sintético' in text,'Origen sintético indicado')
with ZipFile(FILE) as z:
    xml=z.read('word/document.xml').decode()
    check('admin@admin.com' not in xml and 'benkr' not in xml,'Sin credenciales ni rutas personales en el cuerpo')
    check(not any('comments' in n.lower() for n in z.namelist()),'Sin comentarios de edición')
with Image.open(OUT/'flujo_investigacion.png') as im:
    check(all(abs(x-600)<1 for x in im.info['dpi']),'Diagrama a seiscientos dpi')
    check(all(r==g==b for r,g,b in im.getdata()),'Diagrama monocromático')
pages=[]
with pdfplumber.open(RENDER/'Informe_metodologico_Sentinel.pdf') as pdf:
    for n,page in enumerate(pdf.pages,1):
        txt=page.extract_text() or ''
        outside=[c for c in page.chars if c['x0']<50 or c['x1']>page.width-50 or c['top']<45 or c['bottom']>page.height-19]
        check(len(txt.split())>10,'Página '+str(n)+' sin vacío accidental')
        check(not outside,'Página '+str(n)+' sin texto fuera de márgenes')
        badcolors=[c for c in page.chars if c.get('non_stroking_color') not in (None,0,(0,),[0],(0,0,0),[0,0,0])]
        check(not badcolors,'Página '+str(n)+' con texto negro en el render')
        pages.append({'page':n,'words':len(txt.split()),'landscape':page.width>page.height})
record={'passed':True,'checks':len(checks),'details':checks,'pages':pages,'tables':4,'formula_groups':12,'equations':22,'figures':1,'docx_sha256':hashlib.sha256(FILE.read_bytes()).hexdigest(),'source_sha256':hashlib.sha256((HERE/'evidencia/entrenamiento/results.json').read_bytes()).hexdigest(),'visual_review':'Pendiente de registrar tras inspección de todas las páginas'}
(OUT/'Verificacion_informe.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in record.items() if k not in ('details','pages')},ensure_ascii=False,indent=2))
print('Páginas:',len(pages))
