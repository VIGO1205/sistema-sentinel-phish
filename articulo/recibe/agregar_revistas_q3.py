"""Replace section 7 with an evidence-based journal recommendation."""
from pathlib import Path
from copy import deepcopy
import json,hashlib
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

HERE=Path(__file__).resolve().parent
OUT=HERE/'anexo_metodologico'
source=OUT/'Informe_metodologico_Sentinel.docx'
doc=Document(source)
start=next(p for p in doc.paragraphs if p.text.startswith('7 Fuentes y trazabilidad'))
oldrefs=[deepcopy(p._p) for p in doc.paragraphs if p.text.startswith(('Akiba,','Breiman,','Cortes,','Wolpert,','Scikit-learn developers.','Optuna contributors.'))]
body=doc.element.body
position=list(body).index(start._p)
for element in list(body)[position:]:
    if element.tag!=qn('w:sectPr'):body.remove(element)

def para(text,bold=False,keep=False):
    p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    p.add_run(text).bold=bold;p.paragraph_format.keep_with_next=keep
    return p
def head(text,level=1):return doc.add_paragraph(text,style=f'Heading {level}')
head('7 Recomendación de revistas de acceso abierto de cuartil Q3')
para('Se recomienda priorizar Ingénierie des Systèmes d’Information por la relación con sistemas de información y aprendizaje automático, y considerar Ingeniería e Investigación cuando se prefiera acceso abierto sin costo de publicación. Journal of Web Engineering constituye una alternativa si se refuerza la contribución de ingeniería web. Journal of Cyber Security and Mobility tiene afinidad temática, pero su política sobre IA condiciona su elegibilidad. Esta priorización es una valoración de encaje editorial; no estima probabilidades de aceptación.')
head('7.1 Criterios y alcance de la verificación',2)
para('Consulta realizada el 24 de noviembre de 2026. Los cuartiles de la Tabla 5 corresponden a SJR 2025 de SCImago, construido con datos de Scopus, e indican la categoría concreta. No son cuartiles JCR de Web of Science ni se presentan como cuartiles CiteScore. Las cuatro opciones satisfacen el filtro bibliométrico por la vía SJR; no se certifica aquí un Q3 en JCR. La afiliación a una base y su cuartil son datos diferentes [1–4].')
para('Se contrastaron alcance, acceso abierto y tarifas con las páginas editoriales [5–12]. Las fichas directas de Scopus Sources no fueron accesibles en esta consulta; por ello, el estado de cobertura debe reconfirmarse por ISSN en Sources antes del envío. Una ficha SJR histórica no garantiza la indexación de artículos nuevos. Las tarifas son las anunciadas, no cotizaciones; no se añaden impuestos ni conversiones monetarias no verificadas.')

p=doc.add_paragraph('Tabla 5. Revistas candidatas y condiciones para el artículo de Sentinel',style='Caption');p.paragraph_format.keep_with_next=True
headers=['Revista y editorial','Cuartil y categoría SJR 2025','Acceso y APC anunciado','Encaje y condición de selección']
rows=[
 ['Ingénierie des Systèmes d’Information\nIIETA\nISSN 1633-1311; 2116-7125',
  'Q3; Information Systems.\nSJR 0,236.\nReferencia Scopus/SJR [1].',
  'Acceso abierto.\nUSD 850 tras aceptación [5].',
  'Primera opción por encaje del artefacto, el motor y su evaluación reproducible. Reforzar novedad y comparación metodológica. La política específica de IA requiere comprobación previa.'],
 ['Ingeniería e Investigación\nUniversidad Nacional de Colombia\nISSN 0120-5609; 2248-8723',
  'Q3; Engineering (miscellaneous).\nSJR 0,214.\nReferencia Scopus/SJR [2].',
  'Acceso abierto diamante.\nSin costo para autores ni lectores [6].',
  'Alternativa sin APC para ingeniería de sistemas. Exige inglés y orienta a 6000 palabras; el artículo actual requiere reducción sustancial o evaluación de su extensión [7].'],
 ['Journal of Web Engineering\nRiver Publishers\nISSN 1540-9589; 1544-5976',
  'Q3; Information Systems, Software y Computer Networks and Communications.\nSJR 0,389 [3].',
  'Acceso abierto completo.\nEUR 1850; anunciado EUR 1950 desde 01/01/2027 [8–9].',
  'Alternativa condicionada a una contribución clara de aplicaciones web adaptativas, servicios y evaluación. El uso de React o FastAPI por sí solo no demuestra novedad [10].'],
 ['Journal of Cyber Security and Mobility\nRiver Publishers\nISSN 2245-1439; 2245-4578',
  'Q3; Computer Networks and Communications.\nSJR 0,305.\nReferencia Scopus/SJR [4].',
  'Acceso abierto Gold.\nEUR 1300; anunciado EUR 1390 desde 01/01/2027 [11–12].',
  'Afinidad con ciberseguridad y simulaciones. No se recomienda envío inmediato: el checklist limita la IA a correcciones gramaticales y excluye generación de contenido original [13].'],
]
t=doc.add_table(rows=1,cols=4);t.autofit=False;t.alignment=WD_TABLE_ALIGNMENT.CENTER
widths=[4.0,4.4,3.1,5.5]
for c,w in zip(t.columns,widths):c.width=Cm(w)
for c,txt in zip(t.rows[0].cells,headers):c.text=txt
for values in rows:
    for c,txt in zip(t.add_row().cells,values):c.text=txt
borders=OxmlElement('w:tblBorders')
for side in ('top','left','bottom','right','insideH','insideV'):
    e=OxmlElement('w:'+side);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');borders.append(e)
t._tbl.tblPr.append(borders)
for i,row in enumerate(t.rows):
    trpr=row._tr.get_or_add_trPr();trpr.append(OxmlElement('w:cantSplit'))
    if i==0:trpr.append(OxmlElement('w:tblHeader'))
    for j,c in enumerate(row.cells):
        c.width=Cm(widths[j]);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
        pr=c._tc.get_or_add_tcPr();margins=OxmlElement('w:tcMar')
        for side in ('top','bottom','left','right'):
            e=OxmlElement('w:'+side);e.set(qn('w:w'),'80');e.set(qn('w:type'),'dxa');margins.append(e)
        pr.append(margins)
        if i==0:
            e=OxmlElement('w:shd');e.set(qn('w:fill'),'F2F2F2');pr.append(e)
        for p in c.paragraphs:
            p.alignment=WD_ALIGN_PARAGRAPH.LEFT;p.paragraph_format.line_spacing=1.05;p.paragraph_format.space_after=Pt(2)
            p.paragraph_format.keep_with_next=(i==0)
            for r in p.runs:r.bold=(i==0)
para('Nota. APC significa cargo por procesamiento de artículo. El acceso abierto describe la lectura del artículo; no implica publicación gratuita. La pertenencia declarada a Web of Science en alguna de estas revistas no cambia la base de esta tabla: el criterio Q3 utilizado es SJR 2025. Los importes deben confirmarse para la fecha efectiva de aceptación o facturación.')

head('7.2 Ajuste del artículo a las revistas candidatas',2)
para('La recomendación se basa en el contenido disponible: comparación de tres modelos clásicos y dos ensambles, selección separada de la prueba, análisis de probabilidades e integración de un artefacto reproducible. La contribución defendible es tecnológica y metodológica. No corresponde presentarlo como una demostración de que los usuarios reales mejoraron su detección ni afirmar que el motor adaptativo superó concluyentemente a las referencias.')
para('Para Ingénierie des Systèmes d’Information, conviene destacar la conexión entre gestión de campañas, laboratorio CRISP-DM y servicio de inferencia, acompañada del control sin aprendizaje automático. La justificación debe explicar qué añade esa integración frente a soluciones existentes. Esta valoración se infiere del alcance editorial de sistemas de información y de la estructura del estudio [1, 5].')
para('Para Ingeniería e Investigación, la recomendación se sostiene en ingeniería de sistemas y desarrollos tecnológicos. Su política indica publicación en inglés, plantillas y hasta 6000 palabras, salvo evaluación de una extensión mayor. El manuscrito revisado contiene aproximadamente 10 222 palabras al sumar párrafos y celdas de tablas con un conteo simple; esta cifra es orientativa y no sustituye el conteo editorial. Sería necesario condensarlo y adaptar el formato, conservando la evidencia decisiva. No se recomienda como opción rápida: la revista anuncia una media de ocho meses para la etapa de revisión por pares, sin garantía individual [6–7].')
para('Para Journal of Web Engineering, el foco debe desplazarse a la arquitectura, la adaptación de experiencias web y la evaluación del sistema. Se necesita una contribución generalizable de ingeniería web; una descripción de pantallas, herramientas o despliegue no basta. La compatibilidad se infiere de su interés en personalización, servicios, calidad y evaluación de aplicaciones [10].')
para('Journal of Cyber Security and Mobility admite trabajo aplicado y simulaciones [11]. Sin embargo, su checklist prohíbe generar contenido original mediante IA y permite asistencia gramatical [13]. Dado el uso de IA en la preparación del borrador, esa condición no puede darse por cumplida. Corresponde aclarar la compatibilidad con la editorial y actuar según su respuesta; una declaración de transparencia, por sí sola, no anula una restricción editorial. No se debe afirmar que la IA solo corrigió gramática si realizó otras tareas.')

head('7.3 Estrategia recomendada de postulación',2)
para('Si se prioriza afinidad con el motor y existe presupuesto de APC, la primera candidata es Ingénierie des Systèmes d’Information, sujeta a verificar la política de IA y el estado de Sources. Si la prioridad es evitar el APC y se puede preparar una versión abreviada en inglés, Ingeniería e Investigación es la alternativa preferente. Journal of Web Engineering requiere reforzar el aporte de ingeniería web y prever su tarifa. Journal of Cyber Security and Mobility permanece condicionada por su política de generación de contenido.')
para('Antes de remitir el artículo deben completarse la revisión científica humana, las declaraciones auténticas sobre herramientas empleadas, los datos de autoría, la disponibilidad de materiales y la adaptación al formato de la revista elegida. La postulación debe hacerse a una revista por vez. El cuartil Q3 no reduce la exigencia de originalidad, rigor o relevancia y no garantiza aceptación.')
para('Se excluye Informatica (Slovenia), aunque conserva un Q3 histórico, porque figura en el listado de títulos descontinuados de Scopus con cobertura final de 2025 alojado por la biblioteca de UNIMAS [14]. Este contraste ilustra por qué no basta consultar el cuartil. Tampoco se atribuye a ReCIBE una indexación Scopus o un Q3 no acreditados en esta revisión.')

head('7.4 Fuentes de la recomendación editorial',2)
sources=[
 ('1','SCImago. Ingénierie des Systèmes d’Information. SJR 2025.','https://www.scimagojr.com/journalsearch.php?clean=0&q=21100202935&tip=sid'),
 ('2','SCImago. Ingeniería e Investigación. SJR 2025.','https://www.scimagojr.com/journalsearch.php?q=19700173003&tip=sid'),
 ('3','SCImago. Journal of Web Engineering. SJR 2025.','https://www.scimagojr.com/journalsearch.php?clean=0&q=18400156714&tip=sid'),
 ('4','SCImago. Journal of Cyber Security and Mobility. SJR 2025.','https://www.scimagojr.com/journalsearch.php?q=21100781741&tip=sid'),
 ('5','IIETA. ISI. Directrices de envío y APC.','https://www.iieta.org/ojs/index.php/ISI/about/submissions'),
 ('6','Universidad Nacional de Colombia. Ingeniería e Investigación. Alcance, indexación y acceso diamante.','https://revistas.unal.edu.co/index.php/ingeinv/about'),
 ('7','Universidad Nacional de Colombia. Ingeniería e Investigación. Directrices para autores.','https://revistas.unal.edu.co/index.php/ingeinv/about/submissions'),
 ('8','River Publishers. Journal of Web Engineering. Tarifas.','https://journals.riverpublishers.com/index.php/JWE/charges'),
 ('9','River Publishers. Journal of Web Engineering. Acceso abierto.','https://journals.riverpublishers.com/index.php/JWE/openaccess'),
 ('10','River Publishers. Journal of Web Engineering. Alcance.','https://journals.riverpublishers.com/index.php/JWE/about'),
 ('11','River Publishers. Journal of Cyber Security and Mobility. Alcance y acceso abierto.','https://journals.riverpublishers.com/index.php/JCSANDM/about'),
 ('12','River Publishers. Journal of Cyber Security and Mobility. Tarifas.','https://journals.riverpublishers.com/index.php/JCSANDM/charges'),
 ('13','River Publishers. Journal of Cyber Security and Mobility. Checklist de envío y política sobre IA.','https://journals.riverpublishers.com/index.php/JCSANDM/about/submissions'),
 ('14','Biblioteca de UNIMAS. Copia del listado Scopus Discontinued Titles, noviembre de 2026.','https://www.library.unimas.my/images/2026/research/Scopus_Discontinued%20Titles_as%20of%20Nov%202026.pdf'),
]
def hyperlink(p,text,url):
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    h=OxmlElement('w:hyperlink');h.set(qn('r:id'),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
    r=OxmlElement('w:r');pr=OxmlElement('w:rPr');fonts=OxmlElement('w:rFonts')
    for k in ('ascii','hAnsi','cs'):fonts.set(qn('w:'+k),'Times New Roman')
    pr.append(fonts)
    for tag,value in [('sz','24'),('color','000000')]:
        e=OxmlElement('w:'+tag);e.set(qn('w:val'),value);pr.append(e)
    r.append(pr);t=OxmlElement('w:t');t.text=text;r.append(t);h.append(r);p._p.append(h)
for number,label,url in sources:
    p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.keep_together=True;p.paragraph_format.space_after=Pt(6)
    p.add_run('['+number+'] ');hyperlink(p,label,url)
para('Las fuentes enlazadas se consultaron el 24 de noviembre de 2026. Los perfiles SCImago se contrastaron por título e ISSN. La evaluación de encaje y las prioridades son inferencias del análisis del manuscrito, no compromisos de los comités editoriales.')

heading=doc.add_paragraph('Referencias metodológicas de las secciones 1 a 6',style='Heading 1')
heading.paragraph_format.page_break_before=True
for element in oldrefs:body.insert(list(body).index(body.sectPr),element)
for p in list(doc.paragraphs)+[p for table in doc.tables for row in table.rows for c in row.cells for p in c.paragraphs]:
    for r in p.runs:
        r.font.name='Times New Roman';r.font.size=Pt(12);r.font.color.rgb=RGBColor(0,0,0)
        fonts=r._r.get_or_add_rPr().rFonts
        for k in ('ascii','hAnsi','eastAsia','cs'):fonts.set(qn('w:'+k),'Times New Roman')
dest=OUT/'Informe_metodologico_Sentinel_Revistas_Q3.docx'
doc.save(dest)
record={'date':'2026-11-24','output':dest.name,'quarter_basis':'SJR 2025, no JCR ni CiteScore','sources':[{'id':n,'description':label,'url':url} for n,label,url in sources],'coverage_limit':'Scopus Sources no accesible directamente; indexación por editorial y perfiles SJR, con comprobación definitiva previa al envío.','recommended':['ISI por afinidad, sujeto a política de IA y cobertura','Ingeniería e Investigación sin APC, requiere inglés y adaptación de extensión'],'conditional':['Journal of Web Engineering: enfoque y tarifa','JCSM: política restrictiva de IA'],'docx_sha256':hashlib.sha256(dest.read_bytes()).hexdigest()}
(OUT/'Fuentes_revistas_Q3.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(dest);print('Tablas',len(doc.tables),'Fórmulas',len(doc.element.xpath('.//m:oMath')))
