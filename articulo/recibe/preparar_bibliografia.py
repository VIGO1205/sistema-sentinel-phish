import json
from pathlib import Path
import re
import shutil
from html import unescape

HERE=Path(__file__).resolve().parent
F=HERE/'fuentes'
source=HERE.parent/'fuentes/rozema2026.crossref.json'
shutil.copyfile(source,F/source.name)
def initials(given):
    return ' '.join(x[0]+'.' for x in re.split(r'[\s.]+',given) if x)
def names(authors):
    values=[a['family']+', '+initials(a.get('given','')) for a in authors if 'family' in a]
    return ', '.join(values[:-1])+', & '+values[-1] if len(values)>1 else values[0]
titles={
 'akiba2019':'Optuna: A next-generation hyperparameter optimization framework',
 'breiman2001':'Random forests',
 'cortes1995':'Support-vector networks',
 'wolpert1992':'Stacked generalization',
 'vancalster2019':'Calibration: The Achilles heel of predictive analytics',
 'kapoor2023':'Leakage and the reproducibility crisis in machine-learning-based science',
 'ho2025':'Understanding the efficacy of phishing training in practice',
 'lain2022':'Phishing in organizations: Findings from a large-scale and long-term study',
 'steves2020':'Categorizing human phishing difficulty: A Phish Scale',
 'dawkins2023':'NIST Phish Scale user guide',
 'morris2019':'Using simulation studies to evaluate statistical methods',
 'rozema2026':'Anti-phishing training (still) does not work: A reproduction of phishing training inefficacy grounded in the NIST Phish Scale',
}
refs=[]
for key,title in titles.items():
    d=json.loads((F/(key+'.crossref.json')).read_text(encoding='utf-8'))
    year=d['published']['date-parts'][0][0]
    beginning=names(d['author'])+f' ({year}). '
    url='https://doi.org/'+d['DOI']
    container=unescape((d.get('container-title') or [''])[0])
    if key=='dawkins2023':
        text=beginning+'*'+title+'* (NIST Technical Note 2276). National Institute of Standards and Technology. '+url
    elif key in ('akiba2019','ho2025','lain2022','rozema2026'):
        publisher='ACM' if key in ('akiba2019','rozema2026') else 'IEEE'
        text=beginning+title+'. En *'+container+'* (pp. '+d['page'].replace('-','–')+'). '+publisher+'. '+url
    else:
        page=(d.get('page') or d.get('article-number') or '').replace('-','–')
        if key=='vancalster2019': page='Artículo 230'
        elif key in ('kapoor2023','steves2020'): page='Artículo '+page
        text=beginning+title+'. *'+container+', '+d.get('volume','')+'*'+('('+d['issue']+')' if d.get('issue') else '')+', '+page+'. '+url
    refs.append(dict(key=key,text=text,url=url,verified_by='Registro Crossref y consulta de fuente primaria o manuscrito de autores',metadata=str((F/(key+'.crossref.json')).relative_to(HERE))))
refs.extend([
dict(key='cawley2010',text='Cawley, G. C., & Talbot, N. L. C. (2010). On over-fitting in model selection and subsequent selection bias in performance evaluation. *Journal of Machine Learning Research, 11*, 2079–2107. https://www.jmlr.org/papers/v11/cawley10a.html',url='https://www.jmlr.org/papers/v11/cawley10a.html',verified_by='Página y PDF originales de JMLR'),
dict(key='pedregosa2011',text='Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M., & Duchesnay, É. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research, 12*, 2825–2830. https://www.jmlr.org/papers/v12/pedregosa11a.html',url='https://www.jmlr.org/papers/v12/pedregosa11a.html',verified_by='Página y PDF originales de JMLR'),
dict(key='holm1979',text='Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics, 6*(2), 65–70. https://www.jstor.org/stable/4615733',url='https://www.jstor.org/stable/4615733',verified_by='Artículo original digitalizado por JSTOR, copia académica https://www.ime.usp.br/~abe/lista/pdf4R8xPVzCnX.pdf; el identificador estable no se trata como DOI'),
dict(key='ibm',text='IBM. (s. f.). *CRISP-DM help overview*. IBM Documentation. Recuperado el 20 de noviembre de 2026, de https://www.ibm.com/docs/en/spss-modeler/saas?topic=dm-crisp-help-overview',url='https://www.ibm.com/docs/en/spss-modeler/saas?topic=dm-crisp-help-overview',verified_by='Documentación oficial de IBM; guía oficial PDF https://www.ibm.com/docs/en/SS3RA7_18.5.0/pdf/ModelerCRISPDM.pdf'),
])
refs.sort(key=lambda r:r['text'].casefold())
(HERE/'material/bibliografia.json').write_text(json.dumps(refs,ensure_ascii=False,indent=2),encoding='utf-8')
print('Referencias verificadas:',len(refs))
for r in refs:print(r['key'],r['text'][:160])
