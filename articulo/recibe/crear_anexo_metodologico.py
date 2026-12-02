"""Formal research-method supplement using archived experimental evidence."""
from pathlib import Path
import json
from copy import deepcopy
from docx import Document
from docx.shared import Inches, Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
from docx.enum.section import WD_SECTION_START, WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
OUT=HERE/'anexo_metodologico';OUT.mkdir(exist_ok=True)
R=json.loads((HERE/'evidencia/entrenamiento/results.json').read_text())
DATA=json.loads((HERE/'evidencia/datos/metadata_dataset.json').read_text())

# A monochrome scientific diagram; label size is 12 pt at its inserted width.
DPI=600;W=4000;H=4540
im=Image.new('RGB',(W,H),'white');draw=ImageDraw.Draw(im)
font=ImageFont.truetype('C:/Windows/Fonts/times.ttf',100)
bold=ImageFont.truetype('C:/Windows/Fonts/timesbd.ttf',100)
def wrap(text,width,ft=font):
    lines=[];current=''
    for word in text.split():
        candidate=(current+' '+word).strip()
        if draw.textlength(candidate,font=ft)>width and current:
            lines.append(current);current=word
        else:current=candidate
    if current:lines.append(current)
    return lines
def box(x0,y0,x1,y1,title,body):
    draw.rectangle((x0,y0,x1,y1),outline='black',width=6)
    lines=[(s,bold) for s in wrap(title,x1-x0-80,bold)]+[(s,font) for s in wrap(body,x1-x0-90)]
    height=len(lines)*119
    assert height<y1-y0-20,(title,height,y1-y0)
    y=y0+(y1-y0-height)/2
    for line,ft in lines:
        draw.text(((x0+x1-draw.textlength(line,font=ft))/2,y),line,font=ft,fill='black');y+=119
def arrow(points):
    draw.line(points,fill='black',width=7)
    x,y=points[-1];px,py=points[-2]
    if y>py:triangle=[(x,y),(x-22,y-37),(x+22,y-37)]
    elif x>px:triangle=[(x,y),(x-37,y-22),(x-37,y+22)]
    else:triangle=[(x,y),(x+37,y-22),(x+37,y+22)]
    draw.polygon(triangle,fill='black')
blocks=[
 ('1 Comprensión del problema','Estimar el error del participante y evaluar la recomendación adaptativa.'),
 ('2 Datos y exploración','3 réplicas × 160 perfiles × 10 decisiones; calidad, distribución y correlación.'),
 ('3 Preparación y separación','Por perfil: 70 % entrenamiento, 15 % validación y 15 % prueba reservada.'),
 ('4 Modelado y ajuste interno','Cinco candidatos; Optuna y GroupKFold de 3 folds solo en entrenamiento.'),
 ('5 Selección y congelación','Ajuste final en entrenamiento; elegir por Brier medio de validación externa.'),
]
y=30
for i,(a,b) in enumerate(blocks):
    box(25,y,W-25,y+390,a,b)
    if i<4:arrow([(W//2,y+390),(W//2,y+490)])
    y+=490
branch_y=y+20;branch_h=810;gap=90;mid=W//2
arrow([(mid,y-100),(mid,branch_y-65),(mid//2,branch_y-65),(mid//2,branch_y)])
arrow([(mid,y-100),(mid,branch_y-65),(mid+mid//2,branch_y-65),(mid+mid//2,branch_y)])
box(25,branch_y,mid-gap//2,branch_y+branch_h,'6A Evaluación predictiva','Prueba reservada; métricas, calibración, sensibilidad y contrastes pareados.')
box(mid+gap//2,branch_y,W-25,branch_y+branch_h,'6B Evaluación de políticas','Modelo fijo; 300 perfiles nuevos, 3 mecanismos y postest común frente a 4 referencias.')
merge=branch_y+branch_h+110
arrow([(mid//2,branch_y+branch_h),(mid//2,merge),(mid,merge),(mid,merge+100)])
draw.line([(mid+mid//2,branch_y+branch_h),(mid+mid//2,merge),(mid,merge)],fill='black',width=7)
box(25,merge+100,W-25,merge+490,'7 Despliegue y comunicación','Versión disponible vía FastAPI y React; archivo reproducible, resultados y discusión.')
H=merge+520;im=im.crop((0,0,W,H));im.save(OUT/'flujo_investigacion.png',dpi=(600,600))

doc=Document();sec=doc.sections[0]
def page_settings(s,landscape=False):
    s.orientation=WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
    s.page_width=Cm(29.7 if landscape else 21);s.page_height=Cm(21 if landscape else 29.7)
    s.top_margin=s.bottom_margin=s.left_margin=s.right_margin=Cm(2)
    s.header_distance=s.footer_distance=Cm(1)
page_settings(sec)
for st in doc.styles:
    if st.type in (1,2):
        st.font.name='Times New Roman';st.font.size=Pt(12);st.font.color.rgb=RGBColor(0,0,0)
        rpr=st.element.get_or_add_rPr()
        fonts=rpr.find(qn('w:rFonts'))
        if fonts is not None:
            for attr in list(fonts.attrib):
                if 'Theme' in attr or 'theme' in attr:del fonts.attrib[attr]
            for attr in ('ascii','hAnsi','eastAsia','cs'):fonts.set(qn('w:'+attr),'Times New Roman')
        for color in rpr.findall(qn('w:color')):
            color.attrib.clear();color.set(qn('w:val'),'000000')
normal=doc.styles['Normal'];normal.paragraph_format.line_spacing=1.15;normal.paragraph_format.space_after=Pt(6);normal.paragraph_format.widow_control=True
for name in ('Title','Heading 1','Heading 2'):
    st=doc.styles[name];st.font.bold=True;st.font.italic=False
    st.paragraph_format.keep_with_next=True;st.paragraph_format.space_before=Pt(9);st.paragraph_format.space_after=Pt(6)
    for border in st.element.xpath('.//w:pBdr'):border.getparent().remove(border)
doc.styles['Caption'].font.italic=False;doc.styles['Caption'].font.bold=False
doc.core_properties.author='';doc.core_properties.last_modified_by=''
doc.core_properties.title='Flujo de investigación y fundamentos del entrenamiento del motor Sentinel'

def para(text,bold=False,keep=False):
    p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    p.add_run(text).bold=bold;p.paragraph_format.keep_with_next=keep
    return p
def heading(text,level=1):return doc.add_paragraph(text,style=f'Heading {level}')
def caption(text):
    p=doc.add_paragraph(text,style='Caption');p.paragraph_format.keep_with_next=True
    return p
def table(title,headers,rows,widths):
    caption(title)
    t=doc.add_table(rows=1,cols=len(headers));t.autofit=False;t.alignment=WD_TABLE_ALIGNMENT.CENTER
    for j,(c,w) in enumerate(zip(t.columns,widths)):c.width=Cm(w)
    for c,txt in zip(t.rows[0].cells,headers):c.text=txt
    for values in rows:
        for c,txt in zip(t.add_row().cells,values):c.text=str(txt)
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
            for side,v in [('top',50),('bottom',50),('left',85),('right',85)]:
                e=OxmlElement('w:'+side);e.set(qn('w:w'),str(v));e.set(qn('w:type'),'dxa');margins.append(e)
            pr.append(margins)
            if i==0:
                e=OxmlElement('w:shd');e.set(qn('w:fill'),'F2F2F2');pr.append(e)
            for p in c.paragraphs:
                p.paragraph_format.line_spacing=1.05;p.paragraph_format.space_after=Pt(2)
                p.paragraph_format.keep_with_next=(i==0)
                p.alignment=WD_ALIGN_PARAGRAPH.LEFT
                for r in p.runs:r.bold=(i==0)
    return t

# Editable Office Math expressions with explicit 12 pt black Times New Roman runs.
def mr(text):
    e=OxmlElement('m:r');mp=OxmlElement('m:rPr');mp.append(OxmlElement('m:nor'));e.append(mp)
    rp=OxmlElement('w:rPr');rf=OxmlElement('w:rFonts')
    for a in ('ascii','hAnsi','cs'):rf.set(qn('w:'+a),'Times New Roman')
    rp.append(rf)
    for tag,val in [('sz','24'),('szCs','24'),('color','000000')]:
        a=OxmlElement('w:'+tag);a.set(qn('w:val'),val);rp.append(a)
    e.append(rp);t=OxmlElement('m:t');t.text=text;t.set(qn('xml:space'),'preserve');e.append(t);return e
def nodes(container,items):
    for it in items if isinstance(items,list) else [items]:container.append(mr(it) if isinstance(it,str) else it)
def frac(a,b):
    e=OxmlElement('m:f');num=OxmlElement('m:num');den=OxmlElement('m:den');nodes(num,a);nodes(den,b);e.extend([num,den]);return e
def sub(a,b):
    e=OxmlElement('m:sSub');base=OxmlElement('m:e');idx=OxmlElement('m:sub');nodes(base,a);nodes(idx,b);e.extend([base,idx]);return e
def sup(a,b):
    e=OxmlElement('m:sSup');base=OxmlElement('m:e');idx=OxmlElement('m:sup');nodes(base,a);nodes(idx,b);e.extend([base,idx]);return e
eqcount=0
def eq(items):
    global eqcount
    eqcount+=1;p=doc.add_paragraph();p.paragraph_format.keep_together=True;p.paragraph_format.keep_with_next=True
    area=doc.sections[-1].page_width-doc.sections[-1].left_margin-doc.sections[-1].right_margin
    p.paragraph_format.tab_stops.add_tab_stop(int(area/2),WD_TAB_ALIGNMENT.CENTER)
    p.paragraph_format.tab_stops.add_tab_stop(area,WD_TAB_ALIGNMENT.RIGHT)
    p.paragraph_format.space_before=Pt(5);p.paragraph_format.space_after=Pt(8)
    p.add_run('\t');o=OxmlElement('m:oMath');nodes(o,items);p._p.append(o);p.add_run('\t('+str(eqcount)+')')

doc.add_paragraph('Flujo de investigación y fundamentos del entrenamiento del motor Sentinel',style='Title')
para('Informe metodológico complementario del estudio sobre simulaciones adaptativas de phishing',bold=True)
para('Se presentan el flujo de investigación, las ecuaciones, las configuraciones iniciales y los resultados del experimento sintético del artículo. El ajuste de parámetros, la búsqueda de hiperparámetros y la selección del candidato se distinguen para explicar cómo se evalúa el motor.')
heading('1 Flujo de trabajo de la investigación')
para('El estudio organiza el ciclo CRISP-DM en comprensión del problema, comprensión de datos, preparación, modelado, evaluación y despliegue. La evaluación predictiva y la comparación de políticas responden preguntas distintas. La Figura 1 muestra su relación y la reserva de datos de prueba.')
p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.keep_with_next=True
shape=p.add_run().add_picture(str(OUT/'flujo_investigacion.png'),width=Cm(17))
shape._inline.docPr.set('descr','Diagrama de bloques del ciclo CRISP-DM: problema, datos, preparación, ajuste interno, selección congelada, evaluación predictiva y de políticas, y despliegue reproducible.')
p=doc.add_paragraph('Figura 1. Flujo de investigación del motor Sentinel. La prueba reservada interviene únicamente después de congelar el ganador; la comparación de políticas utiliza perfiles sintéticos nuevos y una versión fija del modelo.',style='Caption')
p.paragraph_format.keep_together=True
heading('2 Ecuaciones y fundamentos de cálculo').paragraph_format.page_break_before=True
para('Se define x como el vector de características, y = 1 como decisión incorrecta del participante y y = 0 como decisión correcta. La probabilidad estimada de error se denota p̂; n representa observaciones y θ representa hiperparámetros. El objetivo no es clasificar directamente el texto de un correo. Las ecuaciones resumen los estimadores y su selección (Breiman, 2001; Cortes y Vapnik, 1995; Wolpert, 1992; Akiba et al., 2019). Las pérdidas internas y el criterio de selección cumplen funciones diferentes.')

heading('2.1 Estandarización de variables numéricas',2)
eq([sub('z','ij'),' = ',frac([sub('x','ij'),' − ',sub('μ','j')],sub('σ','j'))])
para('La media μ y la desviación σ se estiman solo con la porción de ajuste de cada partición. El escalado vuelve comparables las magnitudes numéricas. Las dos variables categóricas se codifican mediante indicadores one-hot; las categorías desconocidas se ignoran sin volver a ajustar el codificador.')
heading('2.2 Regresión logística y regularización',2)
eq([sub('p̂','i'),' = ',frac('1',['1 + exp[−(b + ',sup('β','T'),sub('z','i'),')]' ])])
eq(['min β,b  {−Σᵢ [',sub('y','i'),' ln(',sub('p̂','i'),') + (1 − ',sub('y','i'),') ln(1 − ',sub('p̂','i'),')] + ',frac(sup('‖β‖','2'),'2C'),'}'])
para('La función sigmoide transforma una combinación lineal en probabilidad. El ajuste minimiza la pérdida logística con regularización L2; se muestra una formulación equivalente para observaciones sin ponderación. C controla inversamente la regularización: valores pequeños restringen más los coeficientes. Los coeficientes son parámetros aprendidos y C es un hiperparámetro seleccionado mediante búsqueda.')
heading('2.3 Random Forest y criterio de división',2)
eq(['G(t) = 1 − Σ',sub(' ','c∈{0,1}'),sup('p(c | t)','2')])
eq([sub('p̂','RF'),'(x) = ',frac('1','T'),' Σ',sub(' ','t=1…T'),sub('p̂','t'),'(x)'])
para('La impureza de Gini mide la mezcla de clases en un nodo. Cada árbol busca divisiones que reduzcan la impureza ponderada de sus hijos. El bosque promedia probabilidades de T árboles; no realiza una votación mayoritaria de etiquetas para producir este riesgo. Su capacidad depende del número de árboles, profundidad, tamaño mínimo de hoja y fracción de variables disponibles.')
heading('2.4 SVM con kernel radial',2)
eq(['min w,b,ξ  {',frac(sup('‖w‖','2'),'2'),' + C Σᵢ ',sub('ξ','i'),'}'])
eq([sub('ỹ','i'),'[',sup('w','T'),'φ(',sub('z','i'),') + b] ≥ 1 − ',sub('ξ','i'),',     ',sub('ξ','i'),' ≥ 0'])
eq(['K(',sub('z','i'),', ',sub('z','j'),') = exp[−γ ',sup(['‖',sub('z','i'),' − ',sub('z','j'),'‖'],'2'),']'])
para('La SVM equilibra amplitud del margen y violaciones ξ. En esta formulación, ỹ pertenece a {−1, +1}. El kernel RBF representa relaciones no lineales; γ regula el alcance de influencia y C penaliza violaciones del margen. La expresión primal representa un problema en el espacio de características, aunque el estimador lo resuelve mediante su formulación computacional correspondiente.')
heading('2.5 Calibración sigmoide de la SVM',2)
eq([sub('p̂','SVM'),'(x) = ',frac('1','1 + exp[A f(x) + B]')])
para('La puntuación de frontera f(x) se transforma en probabilidad mediante A y B. Estos parámetros se aprenden en un subconjunto separado: 25 % de los grupos disponibles dentro de la porción de ajuste de SVM. Ese porcentaje no se toma de la validación externa ni de la prueba final.')
heading('2.6 Voting heterogéneo',2)
eq([sub('p̂','Voting'),'(x) = ',frac([sub('w','1'),sub('p̂','LR'),'(x) + ',sub('w','2'),sub('p̂','RF'),'(x) + ',sub('w','3'),sub('p̂','SVM'),'(x)'],[sub('w','1'),' + ',sub('w','2'),' + ',sub('w','3')])])
para('Combina los riesgos de las tres bases mediante un promedio ponderado. Los pesos son enteros entre 1 y 4. Cada ensayo ajusta y valida el ensamble completo, incluidas las configuraciones de las bases; los pesos no se fijan a partir de los resultados de prueba.')
heading('2.7 Stacking con predicciones fuera de partición',2)
eq([sub('h','i'),' = (',sup(sub('p̂','RF,i'),'OOF'),', ',sup(sub('p̂','SVM,i'),'OOF'),')'])
eq([sub('p̂','Stack'),'(x) = σ[',sub('a','0'),' + ',sub('a','1'),sub('p̂','RF'),'(x) + ',sub('a','2'),sub('p̂','SVM'),'(x)]'])
para('Las entradas del metamodelo son predicciones OOF, generadas sin entrenar las bases con las observaciones que predicen. Una regresión logística aprende a combinarlas. La generación OOF se repite dentro de la porción de entrenamiento de cada fold de búsqueda; posteriormente las bases se ajustan con la porción completa que corresponda.')
heading('2.8 Brier como criterio probabilístico',2)
eq(['BS = ',frac('1','n'),' Σ',sub(' ','i=1…n'),sup(['(',sub('p̂','i'),' − ',sub('y','i'),')'],'2'),',     S = −BS'])
para('Brier mide el error cuadrático de las probabilidades. Un valor menor es mejor; el motor maximiza su negativo para mantener una dirección común de optimización. Brier guía la selección de configuraciones, pero no sustituye la pérdida interna de regresión logística, la optimización de SVM ni el criterio de partición de los árboles.')
heading('2.9 Validación cruzada y selección de hiperparámetros',2)
eq([sub('J','m'),'(θ) = ',frac('1','K'),' Σ',sub(' ','k=1…K'),' S(',sub('y','Vₖ'),', ',sup(sub('p̂','m,θ'),'−k'),')'])
eq([sup(sub('θ','m'),'*'),' = arg max',sub(' ','θ∈Θ completas'),sub('J','m'),'(θ)'])
para('Vₖ es la porción retenida del fold k y el superíndice −k indica ajuste sin esa porción. Se promedian por igual las puntuaciones de K = 3 folds. GroupKFold mantiene juntas las decisiones de cada perfil. El mejor θ se elige entre ensayos completados: los podados no cuentan como configuraciones completamente evaluadas. Las pequeñas diferencias de tamaño entre folds no se ponderan por número de filas.')
heading('2.10 Propuesta TPE y poda entre folds',2)
eq([sub('θ','siguiente'),' ≈ arg max θ ',frac('ℓ(θ)','g(θ)')])
eq([sup(sub('J','j,s'),'mejor'),' = max',sub(' ','u≤s'),sub('J','j,u'),',     podar si ',sup(sub('J','j,s'),'mejor'),' < mediana {',sub('J','h,s'),'}'])
para('TPE compara densidades de configuraciones asociadas con objetivos favorables y restantes; la expresión es un resumen conceptual del algoritmo. El muestreador conserva diez ensayos iniciales por defecto antes de utilizar TPE. MedianPruner compara el mejor resultado intermedio del ensayo actual con la mediana de los ensayos completados en el mismo paso, una vez satisfechos los umbrales de inicio y calentamiento. La poda ocurre entre folds, no entre épocas del estimador.')
heading('2.11 Selección del candidato por validación externa',2)
eq([sup(sub('S̄','m'),'val'),' = ',frac('1','R'),' Σ',sub(' ','r=1…R'),sup(sub('S','m,r'),'val'),',     ',sup('m','*'),' = arg max m ',sup(sub('S̄','m'),'val')])
para('Tras ajustar los hiperparámetros dentro de entrenamiento, cada candidato se reajusta en su entrenamiento externo y se evalúa en validación externa. Se promedian las R = 3 réplicas; luego se congela el ganador antes de calcular prueba. Esta validación externa pertenece al experimento sintético y no equivale a validación con otra organización o población humana.')
heading('2.12 Clasificación y métricas complementarias',2)
eq([sub('ŷ','i'),' = I(',sub('p̂','i'),' ≥ 0,5),     Exactitud = ',frac('TP + TN','TP + TN + FP + FN')])
eq(['P = ',frac('TP','TP + FP'),',     R = ',frac('TP','TP + FN'),',     ',sub('F1','c'),' = ',frac([ '2 ',sub('P','c'),sub('R','c')],[sub('P','c'),' + ',sub('R','c')])])
eq([sub('F1','macro'),' = ',frac([sub('F1','0'),' + ',sub('F1','1')],'2'),',     Exactitud balanceada = ',frac('TPR + TNR','2')])
eq(['AUC ROC = ∫₀¹ TPR(u) du,     AP = Σ',sub(' ','j'), '(',sub('R','j'),' − ',sub('R','j−1'),')',sub('P','j')])
para('I es la función indicadora. TP y TN son errores y aciertos del participante correctamente anticipados; FP son aciertos pronosticados como error y FN son errores no anticipados. La precisión P mide la fiabilidad de las alertas del modelo, mientras R mide sensibilidad a la clase error. F1 macro equilibra ambas clases. AUC resume ordenación del riesgo; u representa la tasa de falsos positivos. AP integra la precisión Pⱼ por incrementos de sensibilidad Rⱼ; el campo pr_auc del archivo corresponde a average_precision_score, no a integración trapezoidal. Para denominadores nulos, precisión y F1 se computan como cero. El umbral 0,5 permanece fijo.')

heading('3 Parámetros iniciales del entrenamiento')
para('La Tabla 1 reúne la configuración registrada del experimento y las condiciones iniciales del generador. La tasa de aprendizaje del generador no es una tasa de optimización de los cinco modelos; no se emplean redes neuronales ni entrenamiento por épocas.')
rows=[
 ('Origen y objetivo','Sintético; error binario','Decisiones generadas; error = 1 identifica una decisión incorrecta.'),
 ('Tamaño por réplica','160 perfiles; 10 rondas; 1600 filas','Cada perfil aporta diez decisiones longitudinales.'),
 ('Réplicas y semillas','3; 2026, 3035 y 4044','Se generan conjuntos independientes; la semilla aumenta 1009 por réplica.'),
 ('Generador de entrenamiento','Heterogéneo','Mecanismo usado en las réplicas de entrenamiento; otros mecanismos se reservan para sensibilidad.'),
 ('Supuestos del generador','Controles 0,30; ruido 0,08; aprendizaje 0,12','La proporción es nominal. Ruido y aprendizaje son supuestos del simulador.'),
 ('Predictores','11: 9 numéricos y 2 categóricos','Historial previo y metadatos; excluye identidad, resultado actual y rasgos latentes.'),
 ('Transformaciones','StandardScaler y OneHotEncoder','Se ajustan dentro de cada porción de entrenamiento, sin utilizar etiquetas retenidas.'),
 ('Límites de iteración','LR y metamodelo: 2000; SVM: 50 000','Son máximos del solver, no épocas. Un aviso de falta de convergencia rechaza el ajuste.'),
 ('Calibración SVM','Sigmoide; 25 % de grupos internos','Separa ajuste de frontera y calibración de probabilidades.'),
 ('Clasificación','Umbral 0,50','Mismo criterio para métricas de etiquetas; no se optimiza con prueba.'),
 ('Ejecución','Linux x86_64; un hilo nativo','Limita paralelismo; tiempos válidos para la ejecución registrada.'),
 ('Versiones registradas','Python 3.12.16; scikit-learn 1.9.1; Optuna 5.1.0','Entorno del experimento archivado; no implica que sean versiones obligatorias para todo uso.'),
]
table('Tabla 1. Configuración inicial del entrenamiento',['Parámetro','Valor utilizado','Explicación'],rows,[4.0,5.0,8.0])
para('Nota. Fuente: metadatos del dataset, configuración de entrenamiento y código archivado del experimento. Los valores de configuración permanecen separados de las métricas obtenidas.')

heading('4 Parámetros iniciales de validación cruzada')
rows=[
 ('Estrategia del experimento','Separación por participantes','El identificador agrupa observaciones, pero no entra como predictor.'),
 ('Partición externa','70/15/15 % de perfiles','112 perfiles para entrenamiento, 24 para validación y 24 para prueba en cada réplica.'),
 ('Filas por partición','1120 / 240 / 240','Cada perfil conserva sus diez decisiones en una única partición externa.'),
 ('Semillas externas','r: 2026, 3035, 4044; segunda división: r + 1','GroupShuffleSplit divide primero entrenamiento y reserva; luego validación y prueba.'),
 ('Validación cruzada interna','GroupKFold; n_splits = 3','Aplica solo a los 112 perfiles de entrenamiento, nunca al conjunto externo de prueba.'),
 ('Tamaño interno por fold','Ajuste: 74 o 75 perfiles; validación: 38 o 37','Con diez decisiones por perfil: 740/380 o 750/370 filas. GroupKFold no estratifica por clase.'),
 ('Preprocesamiento interno','Nuevo ajuste en cada fold','Evita conocer medias, desviaciones o categorías de la porción retenida.'),
 ('Objetivo interno','Promedio no ponderado de −Brier','Cada fold aporta igual peso a la puntuación del ensayo.'),
 ('OOF de Stacking','3 folds agrupados dentro del ajuste','Los dos modelos base generan entradas retenidas para entrenar el metamodelo.'),
 ('Calibración interna SVM','25 % de grupos; semilla r + 71','Se repite dentro de cada ajuste requerido por búsqueda u OOF.'),
 ('Selección de candidato','Validación externa media de 3 réplicas','Se realiza después de buscar θ; evita elegir el algoritmo por sus métricas de prueba.'),
 ('Diagnósticos de incertidumbre','1000 remuestreos; agrupación perfil y réplica','Son controles posteriores; no amplían ni sustituyen los tres folds de búsqueda.'),
]
table('Tabla 2. Configuración de partición y validación cruzada',['Parámetro','Valor utilizado','Explicación'],rows,[4.0,5.0,8.0])
para('Nota. El software también admite separación temporal, pero esa modalidad no fue la utilizada en el experimento del artículo. GroupKFold preserva grupos; por sí mismo no asegura igual prevalencia de clases.')

heading('5 Parámetros iniciales de búsqueda de hiperparámetros')
para('La Tabla 3 distingue valores iniciales, dominios explorados y reglas de búsqueda. No representa los hiperparámetros finales seleccionados; se aplica independientemente por candidato y réplica.')
rows=[
 ('LR: regularización C','Inicial 1,0; rango [0,001; 100], logarítmico','Control inverso de regularización L2.'),
 ('RF: árboles','Inicial 100; {50, 100, 150, 200}','Cantidad de árboles; incrementos de 50.'),
 ('RF: profundidad','Inicial 6; {3, 6, 10, sin límite}','Restringe la complejidad de cada árbol.'),
 ('RF: mínimo por hoja','Inicial 6; enteros de 2 a 12','Evita hojas con muy pocas observaciones.'),
 ('RF: variables por división','Inicial 0,8; {0,5; 0,8; 1,0}','Fracción de predictores transformados considerada en cada división.'),
 ('SVM: C','Inicial 1,0; [0,05; 30], logarítmico','Penalización de violaciones del margen.'),
 ('SVM: gamma','Inicial scale; {scale; 0,01; 0,05; 0,1}','Ancho del kernel RBF. scale depende de número de columnas y varianza en la porción de ajuste.'),
 ('Voting: bases y pesos','Bases con valores iniciales anteriores; pesos (1,1,1); cada peso en {1,2,3,4}','Búsqueda conjunta del ensamble; no reutiliza como fijas las bases ganadoras de otros estudios.'),
 ('Stacking: bases y metamodelo','RF y SVM anteriores; C meta inicial 1,0, rango [0,001; 100] log','Ajusta conjuntamente las bases y el combinador logístico mediante OOF.'),
 ('Muestreador y dirección','TPESampler(seed = r); maximizar −Brier','Se fija semilla para permitir repetición del estudio.'),
 ('Exploración inicial TPE','n_startup_trials = 10 por defecto','Con solo doce propuestas por estudio, gran parte del presupuesto corresponde a exploración inicial.'),
 ('Presupuesto','12 ensayos por candidato y réplica','5 candidatos × 3 réplicas × 12 = 180 propuestas totales; no 180 configuraciones por modelo.'),
 ('Límite de tiempo','300 segundos por estudio','Se comprueba entre ensayos; no detiene por fuerza un ajuste ya iniciado.'),
 ('Poda','MedianPruner: inicio 5; calentamiento 1 paso','Compara puntuaciones intermedias entre folds; no representa early stopping por épocas.'),
 ('Fallo de convergencia','FitRejected','El ensayo fallido no puede ser seleccionado como ganador.'),
]
table('Tabla 3. Condiciones iniciales y dominios de búsqueda',['Parámetro','Valor inicial o dominio','Explicación'],rows,[4.0,5.5,7.5])
para('Nota. Se registraron 180 propuestas: 142 completadas, 38 podadas y ninguna fallida. Diez ensayos iniciales del muestreador y cinco del podador son controles distintos. El primer ensayo se programa con los valores iniciales indicados.')

land=doc.add_section(WD_SECTION_START.NEW_PAGE);page_settings(land,True)
heading('6 Resultados comparativos e interpretación de los modelos')
para('La Tabla 4 presenta promedios aritméticos de prueba entre tres réplicas sintéticas. Precisión y sensibilidad corresponden a la clase error del participante. Los valores están entre 0 y 1, excepto los tiempos. El tiempo de búsqueda y ajuste incluye Optuna y el ajuste final del candidato; no es tiempo de un único fit. La predicción se expresa en milisegundos por fila, con preprocesamiento incluido.')
explanations={
 'logistic':('Seleccionada por Brier de validación 0,2346. AUC de prueba ≈ 0,621: ordenación limitada del riesgo, con sensibilidad cercana al 50 %.','Alta en su forma: coeficientes y signo permiten describir asociaciones; el escalado y la correlación condicionan su lectura.','Se calculó importancia por permutación del ganador y calibración. No se presentaron explicaciones causales ni informes SHAP.'),
 'forest':('Brier de prueba más alto y menor F1 entre los cinco. El mayor costo frente a LR no produjo una ventaja descriptiva.','Menor: cada árbol es examinable, pero el bosque completo carece de una regla breve que explique cada decisión.','Las reglas de árbol permiten inspección. El experimento no reporta una importancia por permutación específica de RF ni SHAP.'),
 'svm':('Menor Brier medio de prueba, pero no fue elegida por prueba. Mayor precisión y menor sensibilidad que LR.','Baja en variables originales por el kernel RBF; los vectores de soporte no constituyen una explicación directa de atributos.','La calibración convierte puntuaciones en riesgos. No equivale a explicar causas; no se calcularon atribuciones locales específicas.'),
 'voting':('Mayor F1, exactitud y AUC medios de prueba, con diferencias pequeñas. El resultado no justifica cambiar retrospectivamente al ganador.','Los pesos describen la contribución de las bases; la interpretación de atributos queda limitada por RF y SVM.','Se conoce la regla de combinación probabilística. No se generaron explicaciones locales o causales del ensamble.'),
 'stacking':('Mayor tiempo de búsqueda y ajuste, aproximadamente 10,6 veces LR, sin ventaja concluyente en prueba.','El metamodelo logístico es legible sobre probabilidades de las bases; eso no hace transparente la relación con atributos originales.','La trazabilidad OOF explica cómo se entrenó el combinador. No se calcularon atribuciones de características por observación.'),
}
rows=[]
for x in R['summary']:
    m=x['test'];fmt=lambda v:f'{v:.4f}'.replace('.',',')
    metrics='\n'.join([f'F1 macro: {fmt(m["f1_macro"])}',f'Precisión: {fmt(m["precision"])}',f'Sensibilidad: {fmt(m["recall"])}',f'Exactitud: {fmt(m["accuracy"])}',f'Exact. balanceada: {fmt(m["balanced_accuracy"])}',f'Brier: {fmt(m["brier"])}',f'AUC ROC: {fmt(m["roc_auc"])}',f'AP: {fmt(m["pr_auc"])}'])
    timing=f'Búsqueda y ajuste:\n{x["fit_seconds"]:.2f} s\n\nPredicción:\n{x["predict_ms_per_row"]:.4f} ms/fila'.replace('.',',')
    rows.append([x['label'],metrics,timing,*explanations[x['model']]])
table('Tabla 4. Métricas de prueba, procesamiento e interpretación de los cinco candidatos',['Modelo','Métricas de prueba','Tiempo medio','Interpretación del resultado','Interpretabilidad estructural','Explicabilidad y alcance'],rows,[2.8,4.0,3.0,5.1,4.3,6.5-1.7])
para('Nota. Resultados de la ejecución archivada, con Linux x86_64 y un hilo nativo. La precisión no es exactitud: 0,6037 en LR significa que cerca del 60,37 % de las decisiones pronosticadas como error fueron errores reales del simulador. AP corresponde a precisión media. Los tiempos no incluyen generación de datos, gráficos ni todas las comprobaciones estadísticas y no constituyen un benchmark universal de producción.')
heading('6.1 Lectura conjunta del desempeño',2)
para('La elección de LR se realizó con validación externa, no buscando la mejor celda de prueba. Su Brier de prueba fue 0,2392 frente a 0,2498 de una referencia de riesgo constante; la reducción relativa descriptiva fue aproximadamente 4,24 %. Tras la corrección Holm de las diez comparaciones entre candidatos, no se establecieron diferencias concluyentes en prueba. La tabla muestra diferencias de promedios, no un ranking de superioridad estadísticamente demostrada.')
para('Los promedios de la tabla no equivalen al artefacto operativo individual. La réplica cero de LR, utilizada para inferencia en la comparación de políticas, obtuvo 55,83 % de exactitud en prueba, mientras el promedio de las tres réplicas fue 60,00 %. Las probabilidades expresan incertidumbre sobre decisiones sintéticas y no garantizan que una persona falle o acierte.')
heading('6.2 Interpretabilidad y explicabilidad',2)
para('Interpretabilidad describe cuán comprensible es la estructura del modelo. Explicabilidad comprende los procedimientos usados para examinar por qué produce una salida. El informe distingue capacidades estructurales de análisis efectivamente calculados: disponer de coeficientes o árboles no acredita un análisis causal, y una curva de calibración evalúa probabilidades sin explicar por sí sola cada predicción.')
para('En la réplica cero del ganador se calculó importancia por permutación con cinco repeticiones por predictor en validación. El nivel fue la variable de mayor importancia, seguido del error reciente y del número previo de prácticas del escenario. Estas relaciones dependen de los supuestos del generador y de la correlación entre atributos. No se realizaron análisis SHAP ni LIME y no se atribuyen esos resultados a los modelos restantes.')

portrait=doc.add_section(WD_SECTION_START.NEW_PAGE);page_settings(portrait)
heading('7 Fuentes y trazabilidad del informe')
para('La base del informe es el artículo revisado «Evaluación sintética de un motor de aprendizaje automático para simulaciones adaptativas de phishing» y su paquete científico final. Se consultaron results.json, metadata_dataset.json, los registros de búsqueda y los módulos archivados estimators.py, optimization.py y training.py. La ejecución de entrenamiento se identifica como 18e9e02b-2360-4753-8ea1-052e40b63cb5 y el dataset como 8b88b169-67e8-4968-9e2f-8ab0defa34ae. No se incorporaron cifras del estudio anterior.')
para('Las expresiones matemáticas se contrastaron con documentación de los estimadores y de Optuna. Las fórmulas de SVM y TPE son representaciones explicativas del método; no afirman que el código implemente manualmente esas optimizaciones. Las versiones registradas del experimento se distinguen de las páginas de documentación mantenidas por cada proyecto.')
refs=[
 'Akiba, T., Sano, S., Yanase, T., Ohta, T., y Koyama, M. (2019). Optuna: A next-generation hyperparameter optimization framework. Proceedings of the 25th ACM SIGKDD International Conference on Knowledge Discovery & Data Mining, 2623–2631. https://doi.org/10.1145/3292500.3330701',
 'Breiman, L. (2001). Random forests. Machine Learning, 45(1), 5–32. https://doi.org/10.1023/A:1010933404324',
 'Cortes, C., y Vapnik, V. (1995). Support-vector networks. Machine Learning, 20(3), 273–297. https://doi.org/10.1007/BF00994018',
 'Wolpert, D. H. (1992). Stacked generalization. Neural Networks, 5(2), 241–259. https://doi.org/10.1016/S0893-6080(05)80023-1',
 'Scikit-learn developers. (s. f.). Logistic regression. Scikit-learn documentation. https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression',
 'Scikit-learn developers. (s. f.). Support vector machines. Scikit-learn documentation. https://scikit-learn.org/stable/modules/svm.html#mathematical-formulation',
 'Optuna contributors. (s. f.). TPESampler y MedianPruner. Optuna 5.1.0 documentation. https://optuna.readthedocs.io/en/v5.1.0/reference/samplers/generated/optuna.samplers.TPESampler.html',
]
for ref in refs:
    p=para(ref);p.alignment=WD_ALIGN_PARAGRAPH.LEFT;p.paragraph_format.left_indent=Cm(1.27);p.paragraph_format.first_line_indent=Cm(-1.27);p.paragraph_format.keep_together=True
para('Fecha de preparación del informe: 24 de noviembre de 2026.')
for s in doc.sections:
    p=s.footer.paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    if not p.text and not p._p.xpath('.//w:fldSimple'):
        field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');p._p.append(field)
# Apply direct font properties to every run, including tables and footers.
for p in list(doc.paragraphs)+[p for t in doc.tables for row in t.rows for c in row.cells for p in c.paragraphs]+[p for s in doc.sections for p in s.footer.paragraphs]:
    for r in p.runs:
        r.font.name='Times New Roman';r.font.size=Pt(12);r.font.color.rgb=RGBColor(0,0,0)
        rf=r._r.get_or_add_rPr().rFonts
        for a in ('ascii','hAnsi','eastAsia','cs'):rf.set(qn('w:'+a),'Times New Roman')
dest=OUT/'Informe_metodologico_Sentinel.docx';doc.save(dest)
(OUT/'datos_tabla_modelos.json').write_text(json.dumps(R['summary'],ensure_ascii=False,indent=2),encoding='utf-8')
print(dest);print('Tablas:',len(doc.tables),'Ecuaciones:',eqcount,'Figura:',len(doc.inline_shapes))
