import io
import json
import re
import zipfile
from datetime import timedelta
from unittest.mock import AsyncMock, patch
import pytest
from sqlalchemy import select, text
from app.models import Campaign, Result, Outbox, Participant, Session, now
from app.security import digest


def test_authentication_and_logout(client):
    client.cookies.clear()
    assert client.get('/api/dashboard').status_code == 401
    assert client.post('/api/auth/login', json={'email':'admin@sentinel.test','password':'incorrect'}).status_code == 401
    assert client.post('/api/auth/login', json={'email':'admin@sentinel.test','password':'Test-Sentinel-Only!2026'}).status_code == 200
    assert client.get('/api/auth/me').json()['role'] == 'Superadministrador'
    assert client.post('/api/auth/logout').status_code == 200
    assert client.get('/api/auth/me').status_code == 401


def test_rbac_enforced_on_backend(admin):
    roles = admin.get('/api/roles').json()['items']
    role = next(r for r in roles if r['name'] == 'Consulta')
    assert admin.post('/api/users',json={'email':'consulta@sentinel.test','name':'Consulta de prueba','password':'Consultation!2026','role_id':role['id']}).status_code == 200
    admin.cookies.clear()
    assert admin.post('/api/auth/login',json={'email':'consulta@sentinel.test','password':'Consultation!2026'}).status_code == 200
    assert admin.get('/api/dashboard').status_code == 200
    for path in ['/api/audit','/api/users','/api/settings','/api/participants','/api/reports/export/pdf']:
        assert admin.get(path).status_code == 403, path
    assert admin.post('/api/campaigns',json={'name':'No permitida','template_id':'bad'}).status_code == 403


def test_participant_consent_and_domain_validation(admin):
    dep = admin.get('/api/departments').json()[0]['id']
    assert admin.post('/api/participants',json={'email':'thirdparty@gmail.com','name':'No autorizada','department_id':dep,'consent':True}).status_code == 422
    assert admin.post('/api/participants',json={'email':'pending@example.test','name':'Sin consentimiento','department_id':dep,'consent':False}).status_code == 200


def test_template_generation_uses_history_and_rejects_unsafe_content(admin):
    dep = admin.get('/api/departments').json()[0]['id']
    generated = admin.post('/api/templates/generate',json={'department_id':dep,'difficulty':2,'provider':'local'})
    assert generated.status_code == 200, generated.text
    assert generated.json()['context']['resultados'] > 0
    assert generated.json()['template']['source'] == 'local-rules'
    for body in ['Ingresa tu contraseña para continuar con la actividad.','Abre https://thirdparty.test para revisar la actividad.','<script>alert(1)</script> Contenido de ejemplo']:
        assert admin.post('/api/templates',json={'name':'Prueba insegura','subject':'Aviso de prueba','body':body}).status_code == 422
    assert admin.post('/api/templates/generate',json={'department_id':dep,'difficulty':2,'provider':'langflow'}).status_code == 409


def create_campaign(client, **overrides):
    data = {'name':'Campaña de integración','template_id':client.get('/api/templates').json()[0]['id'],'department_id':client.get('/api/departments').json()[0]['id'],'authorized':True}
    data.update(overrides)
    r = client.post('/api/campaigns',json=data)
    assert r.status_code == 200, r.text
    return r.json()['id']


def test_campaign_dispatch_tracking_and_idempotency(admin,db):
    cid = create_campaign(admin)
    sent = []
    with patch('app.services.send_mail',side_effect=lambda recipient,subject,body,**kwargs:sent.append((recipient,body))):
        r = admin.post(f'/api/campaigns/{cid}/run')
        assert r.status_code == 200, r.text
        assert r.json()['sent'] == 10
        assert admin.post(f'/api/campaigns/{cid}/run').json()['sent'] == 0
    assert len(sent) == 10
    assert all('pending@' not in email for email,_ in sent)
    token = re.search(r'/learn/([\w-]+)',sent[0][1]).group(1)
    result = db.scalar(select(Result).where(Result.token_hash == digest(token)))
    assert result.clicked_at is None
    assert admin.get('/learn/'+token).status_code == 200
    db.refresh(result)
    assert result.clicked_at is None, 'GET/scanner visits must not count as clicks'
    assert admin.post('/learn/'+token+'/click').status_code == 200
    assert admin.post('/api/tracking',json={'token':token,'event':'click'}).status_code == 200
    assert admin.post('/api/tracking',json={'token':token,'event':'report'}).status_code == 200
    values = admin.get('/api/dashboard?campaign_id='+cid).json()
    assert values['clicks'] == 1 and values['reports'] == 1 and values['delivered'] == 10
    assert admin.post('/api/tracking',json={'token':'invalid-token-that-is-long-enough','event':'click'}).status_code == 404
    assert admin.post('/api/tracking',json={'token':token,'event':'credentials','password':'x'}).status_code == 422


def test_campaign_requires_authorization_and_recipient_consent(admin):
    cid = create_campaign(admin,authorized=False)
    assert admin.post(f'/api/campaigns/{cid}/run').status_code == 409


def test_retries_respect_revoked_consent(admin,db):
    cid = create_campaign(admin)
    with patch('app.services.send_mail',side_effect=ConnectionError('Mail sink unavailable')):
        first = admin.post(f'/api/campaigns/{cid}/run')
    assert first.json()['failed'] == 10
    row = db.scalar(select(Result).where(Result.campaign_id == cid))
    person = db.get(Participant,row.participant_id)
    person.consent = False
    db.commit()
    with patch('app.services.send_mail') as sender:
        retry = admin.post(f'/api/campaigns/{cid}/run')
        assert retry.json()['sent'] == 9
        assert sender.call_count == 9
    db.expire_all()
    assert db.scalar(select(Outbox).where(Outbox.result_id == row.id)).status == 'cancelled'


def test_schedule_and_automation_key(admin,db):
    cid = create_campaign(admin,scheduled_at=(now()+timedelta(days=1)).isoformat()+'Z')
    assert admin.post('/api/automation/tick').status_code == 401
    c = db.get(Campaign,cid)
    c.scheduled_at = now()-timedelta(minutes=1)
    db.commit()
    with patch('app.services.send_mail'):
        result = admin.post('/api/automation/tick',headers={'x-automation-key':'automated-testing-secret'})
    assert result.status_code == 200, result.text
    assert any(c['id']==cid for c in result.json()['campaigns'])


@pytest.mark.parametrize('format',['pdf','docx','xlsx'])
def test_real_report_files(admin,format):
    response = admin.get('/api/reports/export/'+format+'?kind=operational')
    assert response.status_code == 200, response.text[:300] if response.status_code!=200 else ''
    assert len(response.content) > 1000
    if format == 'pdf':
        assert response.content.startswith(b'%PDF-')
    else:
        archive = zipfile.ZipFile(io.BytesIO(response.content))
        assert ('word/document.xml' if format=='docx' else 'xl/workbook.xml') in archive.namelist()
        if format == 'xlsx':
            from openpyxl import load_workbook
            book = load_workbook(io.BytesIO(response.content))
            assert 'Resultados' in book.sheetnames
            assert book['Resumen']['A5'].value == 'Área'
    assert admin.get('/api/reports').json()[0]['format'] == format


def test_dashboard_filtering_and_validation(admin):
    data = admin.get('/api/dashboard').json()
    assert data['total_campaigns'] >= 6 and data['participants'] == 50
    assert len(data['trend']) >= 6
    assert admin.get('/api/dashboard?start=not-a-date').status_code == 422
    empty = admin.get('/api/dashboard?start=2099-01-01').json()
    assert empty['delivered'] == 0 and empty['click_rate'] == 0
    assert admin.get('/api/dashboard?start=2026-10-02&end=2026-01-01').status_code == 422


def test_append_only_audit_and_export(admin,db):
    assert admin.post('/api/navigation',json={'module':'campaigns','event':'enter'}).status_code == 200
    data = admin.get('/api/audit?q=module.enter').json()
    assert data['total'] > 0
    assert data['items'][0]['session_id']
    with pytest.raises(Exception):
        db.execute(text("UPDATE audit_logs SET actor='tampered' WHERE id=:id"),{'id':data['items'][0]['id']})
        db.commit()
    db.rollback()
    assert admin.get('/api/audit/export?q=module.enter').status_code == 200


def test_origin_protection_and_session_timeout(admin,db):
    assert admin.post('/api/navigation',json={'module':'campaigns','event':'enter'},headers={'Origin':'https://untrusted.test'}).status_code == 403
    token = admin.cookies.get('sentinel_session')
    session = db.get(Session,digest(token))
    session.last_seen = now() - timedelta(minutes=31)
    db.commit()
    assert admin.get('/api/auth/me').status_code == 401


def test_password_reset_revokes_sessions(admin,db):
    with patch('app.main.send_mail') as mail:
        response = admin.post('/api/auth/forgot',json={'email':'admin@sentinel.test'})
        assert response.status_code == 200
        body = mail.call_args.args[2]
    token = re.search(r'reset=([\w-]+)',body).group(1)
    assert admin.post('/api/auth/reset',json={'token':token,'password':'Changed-Sentinel!2026'}).status_code == 200
    assert admin.get('/api/auth/me').status_code == 401
    assert admin.post('/api/auth/reset',json={'token':token,'password':'Changed-Again!2026'}).status_code == 400
    from app.models import User
    from app.security import hash_password
    user = db.scalar(select(User).where(User.email == 'admin@sentinel.test'))
    user.password_hash = hash_password('Test-Sentinel-Only!2026')
    db.commit()


def test_langflow_connector_parses_validated_response(admin,monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings(),'langflow_flow_id','test-flow')
    monkeypatch.setattr(settings(),'langflow_api_key','test-key')
    import httpx
    payload = {'outputs':[{'outputs':[{'results':{'message':{'text':json.dumps({'subject':'Aviso de formación','body':'Hola {{nombre}}, revisa este aviso interno de ejemplo del equipo de formación.'})}}}]}]}
    response = httpx.Response(200,json=payload,request=httpx.Request('POST','http://localhost'))
    with patch('httpx.AsyncClient.post',new=AsyncMock(return_value=response)):
        dep = admin.get('/api/departments').json()[0]['id']
        generated = admin.post('/api/templates/generate',json={'department_id':dep,'difficulty':1,'provider':'langflow'})
        assert generated.status_code == 200, generated.text
        assert generated.json()['template']['source'] == 'langflow'
