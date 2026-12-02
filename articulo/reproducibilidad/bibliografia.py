"""Download authoritative DOI metadata. No journal-index access is claimed."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import urllib.request
import urllib.parse
import time

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'fuentes'
OUT.mkdir(exist_ok=True)
DOIS={
    'dhamija2006':'10.1145/1124772.1124861',
    'kumaraguru2009':'10.1145/1572532.1572536',
    'lain2022':'10.1109/SP46214.2022.9833766',
    'steves2020':'10.1093/cybsec/tyaa009',
    'dawkins2023':'10.6028/NIST.TN.2276',
    'ho2025':'10.1109/SP61157.2025.00076',
    'rozema2026':'10.1145/3774904.3792467',
    'peffers2007':'10.2753/MIS0742-1222240302',
    'morris2019':'10.1002/sim.8086',
    'liang1986':'10.1093/biomet/73.1.13',
    'hautus1995':'10.3758/BF03203619',
    'tabassi2023':'10.6028/NIST.AI.100-1',
}


def fetch(item):
    key,doi=item
    url='https://api.crossref.org/works/'+urllib.parse.quote(doi,safe='')
    request=urllib.request.Request(url,headers={'User-Agent':'SentinelScientificManuscript/1.0 (metadata verification)'})
    try:
        cached=OUT/(key+'.crossref.json')
        if cached.exists():
            obj=json.loads(cached.read_text(encoding='utf-8'))
        else:
            for attempt in range(4):
                try:
                    with urllib.request.urlopen(request,timeout=45) as response:
                        obj=json.load(response)['message']
                    break
                except urllib.error.HTTPError as exc:
                    if exc.code != 429 or attempt == 3:
                        raise
                    time.sleep(2*(attempt+1))
        (OUT/(key+'.crossref.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
        return key,dict(doi=doi,title=obj.get('title',[''])[0],authors=obj.get('author',[]),container=obj.get('container-title',[]),volume=obj.get('volume'),issue=obj.get('issue'),pages=obj.get('page'),article_number=obj.get('article-number'),published=obj.get('published'),published_print=obj.get('published-print'),published_online=obj.get('published-online'),source=url)
    except Exception as exc:
        return key,{'doi':doi,'error':str(exc)}


if __name__=='__main__':
    metadata=dict(ThreadPoolExecutor(max_workers=2).map(fetch,DOIS.items()))
    metadata['czybik2026']={'title':'A Large-Scale Study of Personalized Phishing using Large Language Models','authors':[{'given':'Stefan','family':'Czybik'},{'given':'Anne Josiane','family':'Kouam'},{'given':'Peter','family':'Heubl'},{'given':'Jan Magnus','family':'Nold'},{'given':'Konrad','family':'Rieck'}],'container':['35th USENIX Security Symposium (USENIX Security 26)'],'pages':'1687–1706','year':2026,'url':'https://www.usenix.org/conference/usenixsecurity26/presentation/czybik','source':'Official proceedings BibTeX, accessed 2026-11-05'}
    (OUT/'metadatos_verificados.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
    for k,v in metadata.items():
        print(k,json.dumps(v,ensure_ascii=True))
