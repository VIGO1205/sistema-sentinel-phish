"""Fetch bibliographic metadata; preserve the records used by the manuscript."""
import json
from pathlib import Path
import time
from urllib.request import Request, urlopen

HERE=Path(__file__).resolve().parent
DEST=HERE/'fuentes'
DEST.mkdir(exist_ok=True)
DOIS={
 'akiba2019':'10.1145/3292500.3330701',
 'breiman2001':'10.1023/A:1010933404324',
 'cortes1995':'10.1007/BF00994018',
 'wolpert1992':'10.1016/S0893-6080(05)80023-1',
 'vancalster2019':'10.1186/s12916-019-1466-7',
 'kapoor2023':'10.1016/j.patter.2023.100804',
 'ho2025':'10.1109/SP61157.2025.00076',
 'lain2022':'10.1109/SP46214.2022.9833766',
 'steves2020':'10.1093/cybsec/tyaa009',
 'dawkins2023':'10.6028/NIST.TN.2276',
 'morris2019':'10.1002/sim.8086',
}
def fetch(item):
    key,doi=item
    existing=DEST/(key+'.crossref.json')
    previous=HERE.parent/'fuentes'/(key+'.crossref.json')
    if existing.exists(): value=json.loads(existing.read_text(encoding='utf-8'))
    elif previous.exists(): value=json.loads(previous.read_text(encoding='utf-8'))
    else:
        request=Request('https://api.crossref.org/works/'+doi,headers={'User-Agent':'SentinelResearchVerification/1.0'})
        with urlopen(request,timeout=45) as response:
            value=json.load(response)['message']
    (DEST/(key+'.crossref.json')).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
    return key,value.get('title'),value.get('container-title'),value.get('published'),value.get('volume'),value.get('issue'),value.get('page'),value.get('article-number')
if __name__=='__main__':
    for item in DOIS.items():
        try: print(json.dumps(fetch(item),ensure_ascii=False),flush=True)
        except Exception as error: print(item[0],str(error),flush=True)
        time.sleep(2)
