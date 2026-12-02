"""Run a full controlled demonstration against the running local services."""
import json
import re
import sys
from pathlib import Path
import httpx
from dotenv import dotenv_values

cfg = dotenv_values('.env')
out = Path('.local/verification')
out.mkdir(parents=True,exist_ok=True)
with httpx.Client(base_url='http://localhost:8000', timeout=120) as client:
    response = client.post('/api/auth/login',json={'email':cfg['ADMIN_EMAIL'],'password':cfg['ADMIN_PASSWORD']})
    response.raise_for_status()
    dep = client.get('/api/departments').json()[0]
    generated = client.post('/api/templates/generate',json={'department_id':dep['id'],'difficulty':2,'provider':'local'})
    generated.raise_for_status()
    campaign = client.post('/api/campaigns',json={'name':'Demostración verificada · Laboratorio local','template_id':generated.json()['template']['id'],'department_id':dep['id'],'difficulty':2,'authorized':True})
    campaign.raise_for_status()
    cid = campaign.json()['id']
    dispatched = client.post(f'/api/campaigns/{cid}/run')
    dispatched.raise_for_status()
    assert dispatched.json()['sent'] == 10, dispatched.text
    assert client.post(f'/api/campaigns/{cid}/run').json()['sent'] == 0
    messages = httpx.get('http://localhost:8025/api/v1/messages').json()['messages']
    message = httpx.get(f"http://localhost:8025/api/v1/message/{messages[0]['ID']}").json()
    token = re.search(r'/learn/([\w-]+)',message['Text']).group(1)
    assert client.get('/learn/'+token).status_code == 200
    assert client.post('/learn/'+token+'/click').status_code == 200
    assert client.post('/learn/'+token+'/report').status_code == 200
    dashboard = client.get('/api/dashboard',params={'campaign_id':cid}).json()
    assert dashboard['clicks'] == 1 and dashboard['reports'] == 1
    exports = {}
    for fmt in ['pdf','docx','xlsx']:
        file = client.get('/api/reports/export/'+fmt,params={'campaign_id':cid,'kind':'operational'})
        file.raise_for_status()
        (out / ('sentinel-operacional.'+fmt)).write_bytes(file.content)
        exports[fmt] = len(file.content)
    # Keep the demonstration active for inspection in the UI.
    proof = {'campaign_id':cid,'delivered':dashboard['delivered'],'clicks':dashboard['clicks'],'reports':dashboard['reports'],'export_bytes':exports,'smtp':'Mailpit local','database':client.get('/api/health').json()['database']}
    (out/'smoke.json').write_text(json.dumps(proof,indent=2),encoding='utf-8')
    print(json.dumps(proof,ensure_ascii=False))
