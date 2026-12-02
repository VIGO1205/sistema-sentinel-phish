"""Build a scientific DOCX with exactly six tables and six figures.

Input prose is manuscript.md; every numerical table derives from resultados.json.
Bibliography uses verified Crossref metadata and official USENIX proceedings.
"""
from pathlib import Path
import html
import json
import re
import zipfile
from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'entrega'
OUT.mkdir(exist_ok=True)
D=json.loads((ROOT/'datos/resultados.json').read_text(encoding='utf-8'))
REF=json.loads((ROOT/'fuentes/metadatos_verificados.json').read_text(encoding='utf-8'))
FIG_NAMES=['arquitectura','diseno','tendencias','discriminacion','areas','sensibilidad']
FIG_CAPTIONS={
1:('Arquitectura y alcance de la plataforma inspeccionada','El recorrido azul corresponde a componentes y funciones documentados en el laboratorio local. El conector discontinuo distingue la integración generativa no ejecutada con un proveedor externo. La aceptación SMTP y el POST educativo son eventos técnicos, no medidas independientes de aprendizaje.'),
2:('Diseño del escenario longitudinal sintético','Cada condición incluye 300 perfiles artificiales, distribuidos en cinco áreas; cada perfil aporta un mensaje de phishing y uno legítimo en cada uno de siete momentos. La ventaja de aprendizaje de la condición adaptativa es un supuesto del generador, no una estimación de un LLM.'),
3:('Trayectorias de clic y reporte protector en el escenario principal','Datos exclusivamente sintéticos. A: proporción de clics ante phishing. B: proporción de reportes sin clic. Las barras representan intervalos Wilson del 95% puntuales, con 300 perfiles por condición y momento; no son bandas simultáneas ni resultados de una intervención en personas.'),
4:('Discriminación de reporte ante mensajes de phishing y legítimos','Datos sintéticos del momento seis. Cada fila incluye 300 mensajes. Las celdas muestran conteos y porcentajes por clase. Reportar después de hacer clic cuenta como reporte para esta figura, pero no como reporte protector en el desenlace principal. d′ utiliza la corrección de Hautus.'),
5:('Diferencias exploratorias de reporte sin clic por área','Datos sintéticos del momento seis. Los puntos expresan la diferencia adaptativa menos estática y las líneas, intervalos bootstrap del 95%. Las áreas incluyen 60 perfiles por condición y el resultado global, 300. La superposición de intervalos no constituye una prueba formal de interacción por área.'),
6:('Dependencia de los resultados respecto de aprendizaje y selección','Datos sintéticos. A: diferencia media y rango central del 95% de 500 réplicas por escenario con seguimiento completo. B: sesgo medio de casos observados respecto de la cohorte completa de cada réplica, con barras de 1,96 errores estándar Monte Carlo. MCAR: pérdida completamente aleatoria; MNAR: pérdida dependiente de vulnerabilidad latente. Los rangos Monte Carlo no son intervalos de confianza del efecto poblacional.')}


def fmt(x,d=1):
    return f'{x:.{d}f}'.replace('.',',')


def pct(x,d=1):
    return fmt(100*x,d)+'%'


def interval(values,scale=1,d=1):
    return '['+fmt(values[0]*scale,d)+'; '+fmt(values[1]*scale,d)+']'


def tables():
    t={}
    t[1]=dict(title='Síntesis crítica de evidencia primaria relevante',widths=[1.16,1.52,1.95,1.82],headers=['Fuente','Diseño o foco','Hallazgo pertinente','Implicación y límite'],rows=[
        ['Kumaraguru et al. (2009)','Formación integrada en el trabajo','Evidencia temprana favorable en condiciones de intervención delimitadas.','El contexto y el diseño condicionan la transferencia.'],
        ['Lain et al. (2022)','Estudio organizacional longitudinal','La formación habitual no garantizó menor susceptibilidad; reporte colectivo útil.','Separar exposición, entrenamiento y detección.'],
        ['Steves et al. (2020)','Phish Scale y ejercicios organizacionales','Pistas y alineación contextual modifican la dificultad humana.','Comparar campañas con dificultad caracterizada.'],
        ['Ho et al. (2025)','Evaluación aleatorizada en salud','Valor práctico limitado de modalidades habituales de formación.','Incluir comparador y compromiso efectivo con el material.'],
        ['Rozema y Davis (2026)','Reproducción con dificultad estandarizada','El entrenamiento no produjo efectos principales concluyentes.','Mantener un escenario nulo y controlar dificultad.'],
        ['Czybik et al. (2026)','Personalización con LLM a gran escala','La personalización incrementó la susceptibilidad al mensaje dirigido.','Motiva una amenaza; no demuestra eficacia educativa defensiva.']
    ],note='Fuentes primarias verificadas; se comparan diseños y alcance, no se combinan sus tasas como si pertenecieran a una misma población. LLM: modelo de lenguaje de gran tamaño.')
    t[2]=dict(title='Trazabilidad funcional y límites de evidencia del artefacto Sentinel',widths=[1.05,1.87,1.76,1.77],headers=['Módulo','Implementación inspeccionada','Verificación documentada','Alcance y límite'],rows=[
        ['Acceso y roles','FastAPI; sesiones opacas; permisos por endpoint.','Pruebas de login, rol, expiración y recuperación.','Control de acceso funcional; no auditoría integral de seguridad.'],
        ['Campañas y outbox','Unicidad campaña/participante; bloqueo y reintento.','SMTP local; ausencia de duplicados en reintento normal.','Sin garantía de entrega exactamente una vez ante cualquier caída.'],
        ['Consentimiento','Autorización, actividad y dominio antes de envío y reintento.','Reintento cancelado tras retirar consentimiento.','Control técnico; no sustituye autorización ética institucional.'],
        ['Eventos y datos','PostgreSQL; fechas SMTP/POST; hash de token.','Un clic y un reporte confirmados en prueba local.','POST educativo no equivale al primer clic espontáneo.'],
        ['Indicadores y reportes','Tasas por área y mes; exportación PDF, DOCX y XLSX.','Archivos y estructuras válidos; filtros y bitácora.','El dashboard inicial contiene tendencias ficticias programadas.'],
        ['Adaptación e IA','Regla por área y nivel; conectores LangChain/LangFlow.','Reglas locales; contrato LangFlow con respuesta simulada.','Sin LLM externo ejecutado ni adaptación individual aprendida.'],
        ['Automatización e infraestructura','n8n 2.46.6; PostgreSQL 18 nativo; Compose alternativo.','Flujo publicado; ejecución CLI con diez envíos locales.','Temporizador no ensayado por separado; Docker sin ejecución.']
    ],note='Fuente: código inspeccionado y registros históricos docs/VALIDACION.md, smoke.json y schedule.json. La suite documenta 16 casos satisfactorios. Las comprobaciones técnicas no constituyen datos de eficacia educativa.')
    t[3]=dict(title='Especificación reproducible del escenario sintético principal',widths=[1.55,2.68,2.22],headers=['Elemento','Valor o regla','Naturaleza del dato'],rows=[
        ['Unidades y condiciones','600 perfiles; 300 por condición.','Unidades totalmente artificiales.'],
        ['Estratos','5 áreas; 60 perfiles por área y condición.','Intercepción fija por área; sin muestreo de organizaciones.'],
        ['Exposiciones','7 momentos; 1 phishing + 1 legítimo por perfil y momento.','8 400 registros; prevalencia de clase fijada al 50%.'],
        ['Vulnerabilidad latente','Normal con media 0 y desviación 0,75.','Dependencia intraindividual mediante un factor compartido.'],
        ['Aprendizaje estático','Pendiente de clic: −0,065/mes; reporte: +0,055/mes.','Supuestos sobre el predictor logístico.'],
        ['Ventaja adaptativa','γ = 0,16 para clic; 1,125γ para reporte.','Supuesto favorable, no efecto observado de IA.'],
        ['Desafío compartido','q = [0; 0,08; −0,05; 0,10; −0,02; 0,06; 0].','Misma secuencia para ambas condiciones.'],
        ['Reproducción e incertidumbre','Semilla 20261105; 2 000 remuestras; 500 réplicas por escenario.','Bootstrap por perfil y seis escenarios Monte Carlo.']
    ],note='Los predictores completos se especifican en el método y en analisis.py. No se generaron correos operativos ni se incorporaron estos datos a la base de la aplicación.')
    b0,b1,e0,e1=D['trend']['0'][0],D['trend']['1'][0],D['trend']['0'][6],D['trend']['1'][6]
    items=[b0,b1,e0,e1]
    rows=[]
    for title,count,rate in [('Clic ante phishing','clicks','click_rate'),('Reporte de phishing','reports','report_rate'),('Reporte sin clic','actionable','actionable_rate'),('Falsa alarma en legítimo','false_reports','false_rate')]:
        rows.append([title]+[f"{m[count]}/300 ({pct(m[rate])})" for m in items])
    rows += [['Exactitud balanceada de reporte']+[pct(m['balanced_accuracy']) for m in items],['Discriminabilidad d′']+[fmt(m['dprime'],2) for m in items]]
    t[4]=dict(title='Desenlaces basales y finales del escenario sintético',widths=[1.91,1.11,1.11,1.11,1.21],headers=['Métrica','Basal\nEstática','Basal\nAdaptativa','Mes 6\nEstática','Mes 6\nAdaptativa'],rows=rows,note='Cada condición incluye 300 perfiles y, por momento, 300 mensajes de cada clase. Clic y reporte pueden coexistir. Exactitud balanceada = (sensibilidad de reporte + especificidad)/2; d′ usa tasas corregidas. Las tasas no provienen de participantes humanos.')
    e=D['effects'];model=D['model']
    t[5]=dict(title='Estimandos del contraste sintético adaptativo frente al estático',widths=[2.48,.79,1.44,.62,1.12],headers=['Estimando','Valor','IC del 95%','p','Método'],rows=[
        ['Diferencia final en reporte sin clic (pp)',fmt(e['difference']*100),interval(e['ci']['difference'],100),'< 0,001','Bootstrap; Fisher'],
        ['Razón de riesgos del reporte sin clic',fmt(e['rr'],2),interval(e['ci']['rr'],1,2),'No aplica','Bootstrap'],
        ['Diferencia de cambios basal-final (pp)',fmt(e['did']*100),interval(e['ci']['did'],100),'No aplica','Bootstrap pareado por perfil'],
        ['Razón de momios de condición × mes',fmt(model['odds_ratio'],2),interval(model['ci'],1,2),'< 0,001','Logístico; sándwich agrupado'],
        ['Diferencia final de falsas alarmas (pp)',fmt(e['false_difference']*100),interval(e['ci']['false_difference'],100),'0,333','Bootstrap; Fisher'],
    ],note='Datos sintéticos. pp: puntos porcentuales. Intervalos percentiles de 2 000 remuestras estratificadas por área y condición, excepto la interacción logística, cuyo intervalo es robusto agrupado por perfil. Fisher proporciona los valores p de las dos diferencias finales. No aplica indica que no se añadió otra prueba al estimando. Un valor p pequeño no verifica eficacia humana.')
    rows=[]
    for m in D['monte_carlo']:
        rows.append([m['scenario'],fmt(m['extra_slope'],2),pct(m['mean_retention']),fmt(100*m['mean_difference'],2)+' ± '+fmt(100*m['mean_mcse'],2),interval(m['mc_interval'],100,2),fmt(m['mean_bias']*100,2)])
    t[6]=dict(title='Sensibilidad Monte Carlo a aprendizaje supuesto y pérdidas finales',widths=[1.30,.47,.78,1.34,1.60,.96],headers=['Escenario','γ','Retención','Δ media ± EE_MC (pp)','Rango central 95% (pp)','Sesgo medio (pp)'],rows=rows,note='Cada escenario contiene 500 réplicas. Δ = reporte sin clic adaptativo menos estático en el momento seis. El rango central describe la distribución de realizaciones, no un IC del efecto poblacional. Sesgo: diferencia de casos observados menos diferencia en la cohorte completa de la misma réplica. En el nulo, 5,2% de intervalos excluyeron cero; EE_MC = 0,99 pp. MCAR: pérdida completamente aleatoria; MNAR: pérdida dependiente de vulnerabilidad latente.')
    return t


def clean(text):
    return html.unescape(str(text)).replace('\u202f','\u00a0').replace('–','-').replace('—','-')


def inline(paragraph,text):
    for j,part in enumerate(re.split(r'\*\*(.*?)\*\*',clean(text))):
        position=0
        for match in re.finditer(r'(EE|[A-Za-zΑ-Ωα-ω])_([A-Za-z0-9]+)',part):
            if match.start()>position:
                run=paragraph.add_run(part[position:match.start()]);run.bold=(j%2==1)
            run=paragraph.add_run(match[1]);run.italic=True;run.bold=(j%2==1)
            run=paragraph.add_run(match[2]);run.font.subscript=True;run.italic=True;run.bold=(j%2==1)
            position=match.end()
        run=paragraph.add_run(part[position:]);run.bold=(j%2==1)
    return paragraph


def set_font(style,name='Times New Roman',size=11,bold=False):
    style.font.name=name;style.font.size=Pt(size);style.font.bold=bold;style.font.italic=False;style.font.color.rgb=RGBColor(0,0,0)
    style.element.get_or_add_rPr().rFonts.set(qn('w:ascii'),name)
    style.element.rPr.rFonts.set(qn('w:hAnsi'),name)
    style.element.rPr.rFonts.set(qn('w:cs'),name)
    style.element.rPr.rFonts.set(qn('w:eastAsia'),name)
    for theme in ['asciiTheme','hAnsiTheme','cstheme','csTheme','eastAsiaTheme']:
        style.element.rPr.rFonts.attrib.pop(qn('w:'+theme),None)


def add_hyperlink(paragraph,label,url):
    rel=paragraph.part.relate_to(url,'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',is_external=True)
    link=OxmlElement('w:hyperlink');link.set(qn('r:id'),rel)
    run=OxmlElement('w:r');pr=OxmlElement('w:rPr');color=OxmlElement('w:color');color.set(qn('w:val'),'000000');pr.append(color);run.append(pr)
    tx=OxmlElement('w:t');tx.text=label;run.append(tx);link.append(run);paragraph._p.append(link)


def initials(given):
    def token(word):
        return '-'.join(piece[0].upper()+'.' for piece in word.split('-') if piece)
    return ' '.join(token(word) for word in given.split() if word)


def authors(ref):
    a=[]
    for item in ref['authors']:
        family=item['family'].title() if item['family'].isupper() else item['family']
        a.append(f"{family}, {initials(item.get('given',''))}")
    return ', '.join(a[:-1])+', & '+a[-1] if len(a)>1 else a[0]


TITLES={
'dhamija2006':'Why phishing works',
'kumaraguru2009':'School of phish: A real-world evaluation of anti-phishing training',
'lain2022':'Phishing in organizations: Findings from a large-scale and long-term study',
'steves2020':'Categorizing human phishing difficulty: A Phish Scale',
'dawkins2023':'NIST Phish Scale user guide',
'ho2025':'Understanding the efficacy of phishing training in practice',
'rozema2026':'Anti-phishing training (still) does not work: A reproduction of phishing training inefficacy grounded in the NIST Phish Scale',
'peffers2007':'A design science research methodology for information systems research',
'morris2019':'Using simulation studies to evaluate statistical methods',
'liang1986':'Longitudinal data analysis using generalized linear models',
'hautus1995':'Corrections for extreme proportions and their biasing effects on estimated values of d′',
'tabassi2023':'Artificial intelligence risk management framework (AI RMF 1.0)',
'czybik2026':'A large-scale study of personalized phishing using large language models'}


def add_references(doc):
    refs=[]
    ordered=sorted(REF.items(),key=lambda kv:kv[1]['authors'][0]['family'].lower())
    for key,r in ordered:
        year=r.get('year') or r['published']['date-parts'][0][0]
        p=doc.add_paragraph(style='Reference')
        pre=f"{authors(r)} ({year}). {TITLES[key]}. "
        p.add_run(clean(pre))
        if key in ['dawkins2023','tabassi2023']:
            number='NIST TN 2276' if key=='dawkins2023' else 'NIST AI 100-1'
            p.add_run(f'({number}). National Institute of Standards and Technology. ')
            mid=f'({number}). National Institute of Standards and Technology. '
        elif r.get('volume'):
            container=html.unescape(r['container'][0])
            run=p.add_run(container+', '+r['volume']);run.italic=True
            tail=('('+r['issue']+')' if r.get('issue') else '')+', '+(r.get('pages') or r.get('article_number'))+'. '
            p.add_run(clean(tail));mid=container+', '+r['volume']+tail
        else:
            run=p.add_run(html.unescape(r['container'][0]));run.italic=True
            tail=f" (pp. {r['pages']}). "+('USENIX Association. ' if key=='czybik2026' else '')
            p.add_run(clean(tail));mid=html.unescape(r['container'][0])+tail
        url='https://doi.org/'+r['doi'] if r.get('doi') else r['url']
        add_hyperlink(p,url,url)
        refs.append(dict(key=key,text=clean(pre+mid+url),url=url))
    (ROOT/'fuentes/referencias_apa.json').write_text(json.dumps(refs,ensure_ascii=False,indent=2),encoding='utf-8')
    ris=[]
    for key,r in ordered:
        ris+=['TY  - '+('JOUR' if r.get('volume') else 'RPRT' if key in ['tabassi2023','dawkins2023'] else 'CONF')]
        ris+=['AU  - '+a['family']+', '+a.get('given','') for a in r['authors']]
        ris+=['PY  - '+str(r.get('year') or r['published']['date-parts'][0][0]),'TI  - '+TITLES[key]]
        if r.get('container'):ris+=['T2  - '+html.unescape(r['container'][0])]
        if r.get('volume'):ris+=['VL  - '+r['volume']]
        if r.get('issue'):ris+=['IS  - '+r['issue']]
        if r.get('pages'):ris+=['SP  - '+r['pages'].split('-')[0],'EP  - '+r['pages'].split('-')[-1]]
        if r.get('doi'):ris+=['DO  - '+r['doi']]
        ris+=['UR  - '+('https://doi.org/'+r['doi'] if r.get('doi') else r['url']),'ER  - ','']
    (ROOT/'fuentes/referencias.ris').write_text('\n'.join(ris),encoding='utf-8')


def table(doc,index,spec):
    cap=doc.add_paragraph(style='Table Caption');inline(cap,f'**Tabla {index}**  {spec["title"]}')
    tb=doc.add_table(rows=1,cols=len(spec['headers']));tb.alignment=WD_TABLE_ALIGNMENT.CENTER;tb.autofit=False
    for col,width in zip(tb.columns,spec['widths']):col.width=Inches(width)
    for cell,width,label in zip(tb.rows[0].cells,spec['widths'],spec['headers']):
        cell.width=Inches(width);cell.text=clean(label)
    header=OxmlElement('w:tblHeader');header.set(qn('w:val'),'true');tb.rows[0]._tr.get_or_add_trPr().append(header)
    for row in spec['rows']:
        cells=tb.add_row().cells
        for cell,width,value in zip(cells,spec['widths'],row):cell.width=Inches(width);cell.text=clean(value)
    borders=OxmlElement('w:tblBorders')
    for edge in ['top','left','bottom','right','insideH','insideV']:
        border=OxmlElement('w:'+edge);border.set(qn('w:val'),'single');border.set(qn('w:sz'),'4');border.set(qn('w:color'),'D9D9D9');borders.append(border)
    tb._tbl.tblPr.append(borders)
    for ridx,row in enumerate(tb.rows):
        cant=OxmlElement('w:cantSplit');row._tr.get_or_add_trPr().append(cant)
        for cidx,cell in enumerate(row.cells):
            cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            pr=cell._tc.get_or_add_tcPr()
            margin=OxmlElement('w:tcMar')
            for edge,value in [('top',75),('bottom',75),('left',85),('right',85)]:
                el=OxmlElement('w:'+edge);el.set(qn('w:w'),str(value));el.set(qn('w:type'),'dxa');margin.append(el)
            pr.append(margin)
            if ridx==0:
                shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'E8EEF2');pr.append(shade)
            for p in cell.paragraphs:
                p.paragraph_format.space_before=Pt(1);p.paragraph_format.space_after=Pt(1);p.paragraph_format.line_spacing=1.02;p.paragraph_format.keep_with_next=(index==5 and ridx<len(tb.rows)-1)
                p.alignment=WD_ALIGN_PARAGRAPH.LEFT if cidx==0 or index in [1,2,3] else WD_ALIGN_PARAGRAPH.CENTER
                for run in p.runs:
                    run.font.name='Times New Roman';run.font.size=Pt(9.2 if index!=5 else 9.0);run.bold=ridx==0;run.font.color.rgb=RGBColor(0,0,0)
    p=doc.add_paragraph(style='Note');inline(p,'**Nota.** '+spec['note'])


def figure(doc,index):
    p=doc.add_paragraph();p.paragraph_format.keep_with_next=True;p.paragraph_format.space_before=Pt(8);p.paragraph_format.space_after=Pt(3);p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    path=ROOT/'figuras'/f'figura_{index}_{FIG_NAMES[index-1]}.png'
    run=p.add_run();shape=run.add_picture(str(path),width=Inches(6.40))
    title,desc=FIG_CAPTIONS[index]
    shape._inline.docPr.set('descr',clean(title+'. '+desc))
    cap=doc.add_paragraph(style='Figure Caption');inline(cap,f'**Figura {index}.** {title}. {desc}')


def build():
    doc=Document();s=doc.sections[0]
    s.page_width=Cm(21);s.page_height=Cm(29.7);s.top_margin=Cm(2.1);s.bottom_margin=Cm(2.1);s.left_margin=Cm(2.3);s.right_margin=Cm(2.3);s.header_distance=Cm(.9);s.footer_distance=Cm(.9)
    set_font(doc.styles['Normal'],size=11)
    p=doc.styles['Normal'].paragraph_format;p.line_spacing=1.12;p.space_after=Pt(6);p.widow_control=True
    for name,size in [('Title',17),('Subtitle',12),('Heading 1',13),('Heading 2',11.5),('Heading 3',11)]:
        set_font(doc.styles[name],size=size,bold=True)
        pf=doc.styles[name].paragraph_format;pf.keep_with_next=True;pf.space_before=Pt(12 if 'Heading' in name else 0);pf.space_after=Pt(6);pf.line_spacing=1.05
    for name,size,after in [('Table Caption',9.5,4),('Figure Caption',9.0,9),('Note',9.0,10),('Reference',10,6),('Equation',10.5,9),('Abstract Body',10.2,6)]:
        if name not in doc.styles:doc.styles.add_style(name,1)
        set_font(doc.styles[name],size=size)
        pf=doc.styles[name].paragraph_format;pf.space_before=Pt(0);pf.space_after=Pt(after);pf.line_spacing=1.06;pf.widow_control=True
    doc.styles['Table Caption'].paragraph_format.keep_with_next=True
    doc.styles['Figure Caption'].paragraph_format.keep_together=True
    doc.styles['Reference'].paragraph_format.left_indent=Cm(.65);doc.styles['Reference'].paragraph_format.first_line_indent=Cm(-.65)
    footer=s.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
    field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE')
    field_run=OxmlElement('w:r');field_text=OxmlElement('w:t');field_text.text='1';field_run.append(field_text);field.append(field_run);footer._p.append(field)
    doc.core_properties.title='Simulaciones de phishing adaptativas asistidas por inteligencia artificial para la concientización organizacional'
    doc.core_properties.subject='Diseño y evaluación reproducible con datos sintéticos'
    doc.core_properties.author='';doc.core_properties.last_modified_by=''
    doc.core_properties.keywords='phishing; concientización; adaptación; datos sintéticos; reporte; seguridad utilizable'
    source=(ROOT/'manuscrito.md').read_text(encoding='utf-8')
    specs=tables();in_abstract=False;equation_number=0
    for block in re.split(r'\n\s*\n',source.strip()):
        block=block.strip()
        if not block:continue
        match=re.fullmatch(r'\[TABLA:(\d)\]',block)
        if match:table(doc,int(match[1]),specs[int(match[1])]);continue
        match=re.fullmatch(r'\[FIGURA:(\d)\]',block)
        if match:figure(doc,int(match[1]));continue
        if block=='[REFERENCIAS]':add_references(doc);continue
        if block.startswith('# '):
            p=doc.add_paragraph(clean(block[2:]),style='Title');continue
        if block.startswith('## Diseño '):
            doc.add_paragraph(clean(block[3:]),style='Subtitle');continue
        if block.startswith('### Resumen') or block.startswith('### Abstract'):
            in_abstract=True;doc.add_paragraph(block[4:],style='Heading 2');continue
        if block.startswith('## '):
            in_abstract=False;p=doc.add_paragraph(clean(block[3:]),style='Heading 1')
            if block.startswith('## 1 '):p.paragraph_format.page_break_before=True
            continue
        if block.startswith('### '):
            doc.add_paragraph(clean(block[4:]),style='Heading 2');continue
        if block.startswith('logit '):
            equation_number+=1
            p=doc.add_paragraph(style='Equation');inline(p,block);p.paragraph_format.keep_together=True;p.paragraph_format.keep_with_next=equation_number<3;continue
        p=doc.add_paragraph(style='Abstract Body' if in_abstract else 'Normal');inline(p,block)
        if in_abstract:p.paragraph_format.keep_together=True
        else:p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
        if block.startswith('**Asistencia de inteligencia artificial.**'):p.paragraph_format.keep_together=True
    for border in list(doc.styles.element.xpath('.//w:pBdr'))+list(doc.element.xpath('.//w:pBdr')):
        border.getparent().remove(border)
    target=OUT/'Articulo_phishing_adaptativo.docx';doc.save(target)
    (ROOT/'datos/tablas.json').write_text(json.dumps(specs,ensure_ascii=False,indent=2),encoding='utf-8')
    assert len(doc.tables)==6
    assert len(doc.inline_shapes)==6
    xml=zipfile.ZipFile(target).read('word/document.xml').decode('utf-8')
    assert '[TABLA:' not in xml and '[FIGURA:' not in xml and '[REFERENCIAS]' not in xml
    print(json.dumps({'docx':str(target),'tables':len(doc.tables),'figures':len(doc.inline_shapes),'references':len(REF)},ensure_ascii=True))


if __name__=='__main__':build()
