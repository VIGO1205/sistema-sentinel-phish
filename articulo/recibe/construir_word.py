"""Build the editable anonymous manuscript using the bundled document runtime."""
import json
import re
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image, ImageChops

HERE=Path(__file__).resolve().parent
MAT=HERE/'material'
DEST=HERE/'entrega'
DEST.mkdir(exist_ok=True)
values=json.loads((MAT/'valores.json').read_text(encoding='utf-8'))
tables=json.loads((MAT/'tablas.json').read_text(encoding='utf-8'))
refs=json.loads((MAT/'bibliografia.json').read_text(encoding='utf-8'))
text=(HERE/'manuscrito_fuente.txt').read_text(encoding='utf-8')
for key,value in values.items():text=text.replace('{{'+key+'}}',value)
assert '{{' not in text
(HERE/'manuscrito_resuelto.txt').write_text(text,encoding='utf-8')
doc=Document()
sec=doc.sections[0]
sec.page_width,sec.page_height=Inches(8.5),Inches(11)
sec.top_margin=sec.bottom_margin=sec.left_margin=sec.right_margin=Cm(2.5)
sec.header_distance=sec.footer_distance=Cm(1.25)
width=sec.page_width-sec.left_margin-sec.right_margin
for style in doc.styles:
    if style.type==1:
        style.font.name='Times New Roman'
        style.font.color.rgb=RGBColor(0,0,0)
        style.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Times New Roman')
        lang=OxmlElement('w:lang');lang.set(qn('w:val'),'es-PE');style.element.get_or_add_rPr().append(lang)
normal=doc.styles['Normal']
normal.font.size=Pt(12)
normal.paragraph_format.line_spacing=1.15
normal.paragraph_format.space_after=Pt(6)
normal.paragraph_format.widow_control=True
for style in ('Heading 1','Heading 2','Heading 3'):
    s=doc.styles[style];s.font.size=Pt(12);s.font.bold=True
    s.paragraph_format.space_before=Pt(12 if style=='Heading 1' else 9)
    s.paragraph_format.space_after=Pt(6)
    s.paragraph_format.keep_with_next=True
    s.paragraph_format.keep_together=True
    # Explicitly clear theme colors and paragraph borders.
    for color in s.element.xpath('.//w:color'):
        color.set(qn('w:val'),'000000')
        for name in ('themeColor','themeTint','themeShade'):
            if qn('w:'+name) in color.attrib: del color.attrib[qn('w:'+name)]
title=doc.styles['Title'];title.font.size=Pt(16);title.font.bold=True;title.font.color.rgb=RGBColor(0,0,0)
title.paragraph_format.space_after=Pt(8);title.paragraph_format.keep_with_next=True
for s in (title,):
    for border in s.element.xpath('.//w:pBdr'):border.getparent().remove(border)
caption=doc.styles['Caption'];caption.font.name='Times New Roman';caption.font.size=Pt(10.5);caption.font.italic=False;caption.font.bold=False;caption.font.color.rgb=RGBColor(0,0,0)
caption.paragraph_format.line_spacing=1.05;caption.paragraph_format.space_before=Pt(5);caption.paragraph_format.space_after=Pt(7)
caption.paragraph_format.widow_control=True
caption.paragraph_format.keep_together=True
props=doc.core_properties
props.title=text.splitlines()[0].removeprefix('@TITLE ')
props.subject='Investigación computacional con datos sintéticos'
props.author='';props.last_modified_by='';props.keywords='phishing, CRISP-DM, aprendizaje automático, datos sintéticos';props.comments=''
settings=doc.settings.element
auto=OxmlElement('w:autoHyphenation');auto.set(qn('w:val'),'false');settings.append(auto)

def runs(paragraph,content,bold_prefix=False):
    if bold_prefix and ':' in content:
        a,b=content.split(':',1);paragraph.add_run(a+':').bold=True;paragraph.add_run(b)
    else:
        for i,part in enumerate(content.split('*')):
            r=paragraph.add_run(part);r.italic=bool(i%2)

def paragraph(content,style=None):
    p=doc.add_paragraph(style=style)
    runs(p,content)
    p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    return p

def note(content):
    p=paragraph('Nota. '+content)
    p.paragraph_format.line_spacing=1.05
    p.paragraph_format.space_after=Pt(9)
    for r in p.runs:r.font.size=Pt(10)
    return p

def table(number):
    item=tables[str(number)]
    p=doc.add_paragraph(style='Caption');p.paragraph_format.keep_with_next=True
    p.add_run(f'Tabla {number}. ').bold=True;p.add_run(item['title'])
    tab=doc.add_table(rows=1,cols=len(item['headers']))
    tab.autofit=False;tab.alignment=WD_TABLE_ALIGNMENT.CENTER
    widths=item['widths']
    for i,w in enumerate(widths):tab.columns[i].width=Inches(w)
    for i,label in enumerate(item['headers']):tab.rows[0].cells[i].text=label
    for row in item['rows']:
        cells=tab.add_row().cells
        for i,value in enumerate(row):cells[i].text=str(value)
    borders=OxmlElement('w:tblBorders')
    for side in ('top','left','bottom','right','insideH','insideV'):
        el=OxmlElement('w:'+side);el.set(qn('w:val'),'single');el.set(qn('w:sz'),'4');el.set(qn('w:color'),'D9D9D9');borders.append(el)
    tab._tbl.tblPr.append(borders)
    for ri,row in enumerate(tab.rows):
        trpr=row._tr.get_or_add_trPr()
        prevent=OxmlElement('w:cantSplit');trpr.append(prevent)
        if ri==0:
            header=OxmlElement('w:tblHeader');trpr.append(header)
        for ci,cell in enumerate(row.cells):
            cell.width=Inches(widths[ci]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            tcpr=cell._tc.get_or_add_tcPr()
            margins=OxmlElement('w:tcMar')
            for side,size in [('top',75),('bottom',75),('left',85),('right',85)]:
                el=OxmlElement('w:'+side);el.set(qn('w:w'),str(size));el.set(qn('w:type'),'dxa');margins.append(el)
            tcpr.append(margins)
            if ri==0:
                shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'F2F2F2');tcpr.append(shade)
            for p in cell.paragraphs:
                p.paragraph_format.line_spacing=1.05;p.paragraph_format.space_after=Pt(1)
                p.paragraph_format.keep_with_next=(number in (2,3,4,5,6) or ri==0)
                p.alignment=WD_ALIGN_PARAGRAPH.LEFT if number in (1,2) or ci==0 else WD_ALIGN_PARAGRAPH.CENTER
                for r in p.runs:r.font.size=Pt(9.5 if number==3 else 10);r.bold=ri==0
    note(item['note'])

def figure(number,legend):
    image=MAT/f'figura_{number}.png'
    p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next=True;p.paragraph_format.space_before=Pt(5);p.paragraph_format.space_after=Pt(3)
    p.add_run().add_picture(str(image),width=Inches(6.3))
    inline=p._p.xpath('.//wp:docPr')[0];inline.set('descr',legend);inline.set('title',f'Figura {number}')
    cap=doc.add_paragraph(style='Caption');cap.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    cap.add_run(f'Figura {number}. ').bold=True;cap.add_run(legend)

def equation(number):
    file=MAT/f'ecuacion_{number}.png'
    with Image.open(file) as original:
        im=original.convert('RGB')
    ink=ImageChops.difference(im,Image.new('RGB',im.size,'white')).getbbox()
    # Center the visible mathematical expression on the actual text area.
    # The number remains at the right margin and does not shift the formula.
    image_width=Inches(im.width/600)
    optical_offset=Inches((im.width-ink[0]-ink[2])/(2*600))
    p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.left_indent=p.paragraph_format.right_indent=Inches(0)
    p.paragraph_format.first_line_indent=Inches(0)
    p.paragraph_format.tab_stops.add_tab_stop(int(width/2+optical_offset),WD_TAB_ALIGNMENT.CENTER)
    p.paragraph_format.tab_stops.add_tab_stop(width,WD_TAB_ALIGNMENT.RIGHT)
    p.paragraph_format.space_before=Pt(5);p.paragraph_format.space_after=Pt(8)
    p.add_run('\t')
    picture=p.add_run().add_picture(str(file),width=image_width)
    number_run=p.add_run('\t'+f'({number})')
    raise_by=max(0,picture.height.pt/2-4)
    position=OxmlElement('w:position');position.set(qn('w:val'),str(round(raise_by*2)))
    number_run._r.get_or_add_rPr().append(position)
    p._p.xpath('.//wp:docPr')[0].set('descr',f'Ecuación {number} descrita en el texto')

lines=text.splitlines();i=0
while i<len(lines):
    line=lines[i].strip();i+=1
    if not line:continue
    if line.startswith('@TITLE '):
        p=doc.add_paragraph(line[7:],style='Title');p.alignment=WD_ALIGN_PARAGRAPH.LEFT
    elif line.startswith('@ENGLISH '):
        p=paragraph(line[9:]);p.alignment=WD_ALIGN_PARAGRAPH.LEFT;p.paragraph_format.keep_with_next=True
        for r in p.runs:r.font.size=Pt(13);r.italic=True
    elif line in ('@ABSTRACT_ES','@ABSTRACT_EN'):
        english=line.endswith('_EN')
        p=doc.add_paragraph('Abstract' if english else 'Resumen',style='Heading 2')
        while i<len(lines) and not lines[i].strip():i+=1
        content=lines[i].strip();i+=1
        p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
        pattern=r'(Objetivo:|Metodología:|Resultados:|Conclusiones:|Objective:|Methods:|Results:|Conclusions:)'
        for part in re.split(pattern,content):
            r=p.add_run(part);r.bold=bool(re.fullmatch(pattern,part))
            r.font.size=Pt(11)
        p.paragraph_format.line_spacing=1.05
        if english:
            for r in p.runs:
                lang=OxmlElement('w:lang');lang.set(qn('w:val'),'en-US');r._r.get_or_add_rPr().append(lang)
    elif line.startswith(('@KEYWORDS_ES ','@KEYWORDS_EN ')):
        label='Keywords: ' if line.startswith('@KEYWORDS_EN') else 'Palabras clave: '
        content=line.split(' ',1)[1];p=doc.add_paragraph();p.add_run(label).bold=True;p.add_run(content);p.paragraph_format.space_after=Pt(10);p.paragraph_format.line_spacing=1.05
        for r in p.runs:r.font.size=Pt(11)
    elif line.startswith('@TABLE '):table(int(line.split()[1]))
    elif line.startswith('@FIGURE '):
        number=int(line.split()[1])
        while i<len(lines) and not lines[i].strip():i+=1
        legend=lines[i].strip();i+=1
        figure(number,legend)
    elif line.startswith('@EQUATION '):equation(int(line.split()[1]))
    elif line=='@REFERENCES':
        for item in refs:
            p=paragraph(item['text']);p.alignment=WD_ALIGN_PARAGRAPH.LEFT;p.paragraph_format.left_indent=Cm(1.27);p.paragraph_format.first_line_indent=Cm(-1.27);p.paragraph_format.space_after=Pt(7)
            p.paragraph_format.keep_together=True
            for r in p.runs:r.font.size=Pt(11)
    elif line.startswith('## '):doc.add_paragraph(line[3:],style='Heading 2')
    elif line.startswith('# '):doc.add_paragraph(line[2:],style='Heading 1')
    else:paragraph(line)

footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=footer.add_run();r.font.name='Times New Roman';r.font.size=Pt(9)
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');r._r.addnext(field)
output=DEST/'Articulo_Sentinel_ReCIBE_Revisado.docx'
doc.save(output)
print(output)
print('Tablas',len(doc.tables),'imágenes',len(doc.inline_shapes),'referencias',len(refs))
