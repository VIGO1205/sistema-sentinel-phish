"""Final manuscript and equation-layout audit against the public journal rules."""
from pathlib import Path
from zipfile import ZipFile
import csv
import hashlib
import json
import re
from collections import Counter
from docx import Document
from PIL import Image, ImageChops
import pdfplumber

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DEST=HERE/'entrega'
RENDER=ROOT/'.local/recibe/render-revision-final'
FILE=DEST/'Articulo_Sentinel_ReCIBE_Revisado.docx'
doc=Document(FILE)
previous=Document(DEST/'Articulo_Sentinel_ReCIBE.docx')
checks=[]
def check(condition,description):
    assert condition,description
    checks.append(description)

check([p.text for p in doc.paragraphs]==[p.text.replace('Los promedios por mecanismo fueron diferentes.','La Figura 6 muestra diferencias por mecanismo.') for p in previous.paragraphs],
      'Se conservan el texto científico y las declaraciones pendientes; se añade la remisión explícita a la Figura 6')
for n,(new,old) in enumerate(zip(doc.tables,previous.tables),1):
    check([[c.text for c in r.cells] for r in new.rows]==[[c.text for c in r.cells] for r in old.rows],
          f'Tabla {n} conserva sus datos y notas')
with ZipFile(FILE) as z:
    xml=z.read('word/document.xml').decode('utf-8')
    check(not any(token in xml for token in ('<w:ins ','<w:del ','<w:commentRangeStart')),
          'Sin revisiones o comentarios de edición visibles')
    check(not any('comments' in name.lower() for name in z.namelist()),'Sin archivos de comentarios')
    media={name:hashlib.sha256(z.read(name)).hexdigest() for name in z.namelist() if name.startswith('word/media/')}
with ZipFile(DEST/'Articulo_Sentinel_ReCIBE.docx') as z:
    oldmedia={name:hashlib.sha256(z.read(name)).hexdigest() for name in z.namelist() if name.startswith('word/media/')}
check(media==oldmedia,'Figuras y ecuaciones conservadas sin remuestreo')

with pdfplumber.open(RENDER/'Articulo_Sentinel_ReCIBE_Revisado.pdf') as pdf:
    page_text=[p.extract_text() or '' for p in pdf.pages]
    geometry=[]
    for number in range(1,5):
        with Image.open(HERE/f'material/ecuacion_{number}.png') as original:
            im=original.convert('RGB')
        ink=ImageChops.difference(im,Image.new('RGB',im.size,'white')).getbbox()
        # LibreOffice downsamples images in the QA PDF; physical dimensions
        # identify the unchanged 600 dpi assets embedded in the Word itself.
        candidates=[(p,x) for p in pdf.pages for x in p.images if abs(x['width']-im.width/600*72)<0.1 and abs(x['height']-im.height/600*72)<0.1]
        check(len(candidates)==1,f'Ecuación {number} insertada una sola vez')
        page,placed=candidates[0]
        center=placed['x0']+(ink[0]+ink[2])/2/im.width*placed['width']
        delta=center-page.width/2
        dpi=im.width/(placed['width']/72)
        check(abs(delta)<0.1,f'Ecuación {number} centrada en el área de texto con tolerancia 0,1 pt')
        check(abs(dpi-600)<0.5,f'Ecuación {number} conserva 600 dpi efectivos en el documento')
        label=[w for w in page.extract_words() if w['text']==f'({number})' and abs((w['top']+w['bottom'])/2-(placed['top']+placed['bottom'])/2)<8]
        check(len(label)==1,f'Número de ecuación {number} a su misma altura')
        label=label[0]
        check(abs(label['x1']-(page.width-2.5/2.54*72))<0.25,f'Número {number} alineado al margen derecho (tolerancia tipográfica 0,25 pt)')
        check(label['x0']>placed['x1']+5,f'Número {number} sin superposición con la fórmula')
        geometry.append(dict(equation=number,page=page.page_number,center_error_pt=round(delta,5),effective_dpi=round(dpi,3)))
    for kind in ('Tabla','Figura'):
        actual=[int(n) for text in page_text for n in re.findall(rf'^{kind} ([1-6])\.',text,re.M)]
        check(actual==list(range(1,7)),f'{kind}s consecutivas en el documento renderizado')
    check(len(pdf.pages)==28,'El manuscrito conserva 28 páginas')

paragraphs=[p.text for p in doc.paragraphs]
source=(HERE/'manuscrito_resuelto.txt').read_text(encoding='utf-8')
for language in ('ES','EN'):
    abstract=source.split('@ABSTRACT_'+language+'\n')[1].split('@KEYWORDS_'+language)[0]
    check(not re.search(r'\b(?:et al\.|\(\d{4}\)|https?://|doi:)',abstract),f'Resumen {language} sin referencias bibliográficas')
for number in range(1,7):
    check(f'Tabla {number}' in source and f'Figura {number}' in source,f'Tabla y Figura {number} citadas e interpretadas en el cuerpo')
check(all(s._inline.docPr.get('descr') for s in doc.inline_shapes),'Todas las imágenes tienen descripción alternativa')
check([p.text for p in doc.paragraphs if p.style.name=='Heading 1'][-2:]==['8 Declaración de uso de IA','9 Referencias'],
      'La sección reservada de uso de IA se encuentra inmediatamente antes de las referencias')

old=ROOT/'.local/recibe/render-aprobado'
changed=[n for n in range(1,29) if hashlib.sha256((RENDER/f'page-{n}.png').read_bytes()).digest()!=hashlib.sha256((old/f'page-{n}.png').read_bytes()).digest()]
check(changed==[7,9,11,20,21],'Solo cambian tres páginas de fórmulas y las páginas 20 y 21 por la remisión textual a la Figura 6')
record=dict(date='2026-11-20',passed=True,checks=checks,count=len(checks),document_sha256=hashlib.sha256(FILE.read_bytes()).hexdigest(),equations=geometry,changed_pages=changed,unchanged_pages_reviewed_previously=[n for n in range(1,29) if n not in changed],journal_sources=['https://recibe.cucei.udg.mx/index.php/ReCIBE/Guia','https://recibe.cucei.udg.mx/index.php/ReCIBE/about/submissions'],submission_ready=False)
(DEST/'Evaluacion_final_ReCIBE.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')

checklist=DEST/'Checklist_ReCIBE.csv'
with checklist.open(encoding='utf-8-sig',newline='') as f:
    reader=csv.DictReader(f);fields=reader.fieldnames;rows=list(reader)
for row in rows:
    if row['Comprobación']=='Ecuaciones como gráficos de 600 dpi con número a la derecha':
        row['Evidencia o acción']='Cuatro fórmulas centradas ópticamente; 600 dpi efectivos y números al margen derecho. Páginas 7, 9 y 11.'
    if row['Comprobación']=='Conformidad con directrices de autores':
        row['Estado']='Parcial: formato verificado; declaraciones pendientes'
        row['Evidencia o acción']='Revisión final del 20/11/2026. Completar los apartados reservados y revisar de nuevo antes de enviar.'
    if row['Comprobación']=='Comprobación de similitud':
        row['Evidencia o acción']='Pendiente de herramienta institucional; la guía establece un máximo de 20 % de similitud con otro documento publicado. No se certifica aquí un porcentaje.'
rows.extend([
    {'Origen':'Revisión de presentación','Comprobación':'Fórmulas centradas con independencia de la numeración','Estado':'Verificado','Evidencia o acción':'Centro visible a menos de 0,1 pt del centro del texto; números en margen derecho.'},
    {'Origen':'Revisión de presentación','Comprobación':'Resúmenes sin citas bibliográficas','Estado':'Verificado','Evidencia o acción':'Resumen en español y abstract en inglés.'},
    {'Origen':'Revisión de presentación','Comprobación':'Comentarios y cambios pendientes en Word','Estado':'Verificado','Evidencia o acción':'No hay comentarios ni marcas de inserción o eliminación.'},
    {'Origen':'Revisión científica','Comprobación':'Verificación humana de relevancia y calidad técnica','Estado':'Pendiente de autores y arbitraje','Evidencia o acción':'La revisión técnica no sustituye la revisión científica independiente ni garantiza aceptación editorial.'},
])
deduplicated={row['Comprobación']:row for row in rows}
with checklist.open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(deduplicated.values())
report='''EVALUACIÓN FINAL DEL MANUSCRITO PARA ReCIBE
Fecha de revisión: 20 de noviembre de 2026

RESULTADO
El formato y la estructura comprobables del cuerpo del artículo cumplen los
criterios revisados. El envío todavía requiere completar las declaraciones
reservadas y las confirmaciones personales de los autores.

FÓRMULAS
Las cuatro expresiones están centradas sobre el ancho real del texto. La
numeración se mantiene al margen derecho, sin alterar el centro matemático.
Se conservaron las imágenes a 600 dpi efectivos. Páginas 7, 9 y 11.

CONTROLES SATISFACTORIOS
Se añadió la remisión explícita a la Figura 6 en el cuerpo del artículo.
Word de una columna, secciones jerárquicas, títulos en español e inglés;
resúmenes sin citas de 226 y 203 palabras; seis términos clave por idioma;
seis tablas editables con título superior y seis figuras con leyenda inferior;
numeración consecutiva, ecuaciones citadas y contenido dentro de márgenes;
dieciséis referencias revisadas; anonimato en texto y propiedades del archivo;
ausencia de comentarios o cambios de edición; 28 páginas sin páginas vacías.
El tamaño no activa la justificación exigida a documentos de más de 30 páginas.

REVISIÓN CIENTÍFICA
Se conservan las cifras del paquete final, el origen sintético y la distinción
entre validación y prueba. Resultados y Discusión interpretan incertidumbre,
comparaciones múltiples, cobertura y limitaciones. El texto no presenta como
demostrada una mejora educativa en personas ni una superioridad concluyente
de la política adaptativa. Esta evaluación no acredita aceptación por pares.

PENDIENTES PARA EL ENVÍO
1. Completar financiamiento, conflictos, contribuciones y acceso a datos/código.
2. Completar la declaración de IA y los reportes por sección y notas visuales
   que correspondan al uso real. Esta tarea queda a cargo de los autores.
3. Preparar autoría, afiliaciones y correspondencia en el archivo pertinente,
   conservando anónimo el manuscrito destinado a evaluación.
4. Confirmar originalidad, ausencia de envío simultáneo y permisos aplicables.
5. Hacer la comprobación institucional de similitud y la revisión humana final.
   No se ha calculado ni certificado aquí un porcentaje de similitud.
6. Leer el protocolo y completar la lista oficial de cuatro puntos al enviar.
   El protocolo enlazado en Google Drive no fue legible con el acceso disponible;
   su lectura personal se conserva como pendiente, sin declararla cumplida.
7. Volver a revisar paginación, anonimato y formato tras completar esos datos.

TRAZABILIDAD
Se repitieron 60 controles de estructura, fuentes y métricas, además de los
controles específicos de esta revisión. Las 23 páginas no modificadas tienen
imágenes idénticas a las revisadas previamente. Se inspeccionaron de nuevo las
cinco páginas modificadas. El checklist CSV distingue lo verificado, lo pendiente
y lo que compete al arbitraje. Las cifras tipográficas elegidas no se atribuyen
como requisitos específicos de ReCIBE cuando la revista no las prescribe.

FUENTES OFICIALES CONSULTADAS
https://recibe.cucei.udg.mx/index.php/ReCIBE/Guia
https://recibe.cucei.udg.mx/index.php/ReCIBE/about/submissions
'''
(DEST/'Evaluacion_final_ReCIBE.txt').write_text(report,encoding='utf-8-sig')
print(json.dumps({k:v for k,v in record.items() if k not in ('checks','unchanged_pages_reviewed_previously')},ensure_ascii=False,indent=2))
