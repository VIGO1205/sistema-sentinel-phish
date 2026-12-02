import json
from pathlib import Path
import sys
import pdfplumber
from PIL import Image,ImageDraw

folder=Path(sys.argv[1])
pdf_files=list(folder.glob('*.pdf'))
assert len(pdf_files)==1, 'Se requiere exactamente un PDF en la carpeta de render'
pdf=pdf_files[0]
pages=[]
with pdfplumber.open(pdf) as document:
    for n,page in enumerate(document.pages,1):
        text=page.extract_text() or ''
        outside=[c for c in page.chars if c['x0']<64 or c['x1']>page.width-64 or c['top']<58 or c['bottom']>page.height-25]
        marks=[line for line in text.splitlines() if line.startswith(('Tabla ','Figura ','4.','5.','6 ','Referencias'))]
        pages.append(dict(page=n,words=len(text.split()),outside=len(outside),outside_text=''.join(c['text'] for c in outside)[:150],marks=marks))
    summary={'pages':len(document.pages),'empty_pages':[r['page'] for r in pages if r['words']<5],'out_of_bounds':[r for r in pages if r['outside']],'page_summary':pages}
(folder/'revision.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
images=sorted(folder.glob('page-*.png'),key=lambda p:int(p.stem.split('-')[-1]))
for start in range(0,len(images),6):
    canvas=Image.new('RGB',(3*460,2*615),'#c5cbc8')
    draw=ImageDraw.Draw(canvas)
    for offset,path in enumerate(images[start:start+6]):
        im=Image.open(path).convert('RGB');im.thumbnail((440,580))
        x=offset%3*460+10;y=offset//3*615+24
        canvas.paste(im,(x,y));draw.text((x,y-17),str(start+offset+1),fill='black')
    canvas.save(folder/f'contacto-{start//6+1}.png')
print(json.dumps({k:v for k,v in summary.items() if k!='page_summary'},ensure_ascii=False))
print(json.dumps(pages,ensure_ascii=False))
