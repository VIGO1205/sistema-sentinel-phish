import re
import uuid
from html.parser import HTMLParser
from unittest.mock import patch
import pytest
from sqlalchemy import select
from app.models import Result, AuditLog
from app.security import digest


def sent_exercise(client, kind='phishing', level=3):
    suffix = uuid.uuid4().hex[:10]
    department = client.post('/api/departments', json={'name': 'Recorrido ' + suffix}).json()
    assert client.post('/api/participants', json={'name': 'Persona ficticia', 'email': suffix + '@example.test', 'department_id': department['id'], 'consent': True}).status_code == 200
    template = client.post('/api/templates/generate', json={'department_id': department['id'], 'difficulty': level, 'message_type': kind, 'provider': 'local'}).json()['template']
    campaign = client.post('/api/campaigns', json={'name': 'Recorrido ' + suffix, 'template_id': template['id'], 'department_id': department['id'], 'authorized': True}).json()
    with patch('app.services.send_mail') as mail:
        assert client.post(f'/api/campaigns/{campaign["id"]}/run').json()['sent'] == 1
        delivery = mail.call_args
    token = re.search(r'/learn/([\w-]+)', delivery.args[2]).group(1)
    return template, campaign['id'], token, delivery


@pytest.mark.parametrize('level', [1, 2, 3])
def test_realistic_emails_do_not_disclose_the_answer(admin, level):
    template, _, token, delivery = sent_exercise(admin, level=level)
    assert template['experience_version'] == 3
    assert 'html_body' in delivery.kwargs
    assert token in delivery.kwargs['html_body']
    assert 'Reportar mensaje' in delivery.kwargs['html_body']
    for text in (template['body'], delivery.args[2], delivery.kwargs['html_body']):
        assert 'Simulación autorizada' not in text and 'práctica de concientización' not in text
        assert '{{nombre}}' not in delivery.args[2]
    assert 'href="http://testserver/learn/' in delivery.kwargs['html_body']


class FormInspector(HTMLParser):
    def __init__(self):
        super().__init__(); self.inputs = []; self.forms = []; self.scripts = []

    def handle_starttag(self, tag, attrs):
        if tag in ('input', 'select', 'textarea'): self.inputs.append(dict(attrs))
        if tag == 'form': self.forms.append(dict(attrs))
        if tag == 'script': self.scripts.append(dict(attrs))


def test_form_sends_no_input_values_and_only_records_submission(admin, db):
    _, cid, token, _ = sent_exercise(admin)
    assert admin.get('/learn/' + token).status_code == 200
    row = db.scalar(select(Result).where(Result.token_hash == digest(token)))
    assert row.clicked_at is None and row.decision is None
    opened = admin.post(f'/learn/{token}/click')
    assert str(opened.url).endswith('?step=login')
    assert admin.get(str(opened.url)).status_code == 200
    form = FormInspector(); form.feed(opened.text)
    assert len(form.inputs) == 2 and {item['type'] for item in form.inputs} == {'text', 'password'}
    assert all('name' not in item for item in form.inputs)
    assert not form.scripts
    assert any(item['action'] == f'/learn/{token}/submit' for item in form.forms)
    rejected_value = 'not-a-real-secret-do-not-store'
    assert admin.post(f'/learn/{token}/submit', data={'password': rejected_value}).status_code == 422
    assert admin.post('/api/tracking', json={'token': token, 'event': 'submit', 'password': rejected_value}).status_code == 422
    db.refresh(row)
    assert row.submitted_at is None and row.decision is None
    response = admin.post(f'/learn/{token}/submit')
    assert str(response.url).endswith('/learn/' + token)
    assert response.status_code == 200 and 'no se han enviado' in response.text.lower()
    db.refresh(row)
    assert row.submitted_at and row.decision == 'submit'
    result = admin.get(f'/api/campaigns/{cid}/results').json()
    assert result['campaign']['submissions'] == 1 and result['campaign']['missed'] == 1
    assert result['items'][0]['assessment'] == 'Phishing no identificado'
    assert not any(rejected_value in log.detail for log in db.scalars(select(AuditLog)).all())


@pytest.mark.parametrize('kind,event,key', [('phishing', 'report', 'correct'), ('phishing', 'trust', 'missed'), ('legitimate', 'trust', 'correct'), ('legitimate', 'report', 'false_positives')])
def test_decisions_are_classified_and_immutable(admin, db, kind, event, key):
    _, cid, token, _ = sent_exercise(admin, kind=kind)
    assert admin.get(f'/api/campaigns/{cid}/results').json()['campaign']['pending'] == 1
    assert admin.get('/learn/' + token + '?report=1').status_code == 200
    row = db.scalar(select(Result).where(Result.token_hash == digest(token)))
    assert row.decision is None
    if kind == 'legitimate':
        assert admin.post(f'/learn/{token}/submit').status_code == 422
    assert admin.post(f'/learn/{token}/{event}').status_code == 200
    opposite = 'trust' if event == 'report' else 'report'
    assert admin.post(f'/learn/{token}/{opposite}').status_code == 200
    db.refresh(row)
    assert row.decision == event
    data = admin.get(f'/api/dashboard?campaign_id={cid}').json()
    assert data[key] == 1 and data['pending'] == 0 and data['evaluated_decisions'] == 1
    assert ('Resultado de la práctica' in admin.get('/learn/' + token).text)
    if kind == 'legitimate':
        assert data['phishing_delivered'] == data['clicks'] == data['reports'] == 0
        assert data['control_delivered'] == 1
        assert sum(data['risk'].values()) == 0


def test_invalid_revoked_and_foreign_origin_events_are_rejected(admin, db):
    _, _, token, _ = sent_exercise(admin)
    assert admin.get('/learn/' + token).headers['referrer-policy'] == 'same-origin'
    assert admin.get('/learn/unknown-token-that-is-not-real').status_code == 404
    assert admin.post(f'/learn/{token}/report', headers={'Origin': 'https://elsewhere.test'}).status_code == 403
    assert admin.post(f'/learn/{token}/report', headers={'Origin': 'null'}).status_code == 403
    assert admin.post(f'/learn/{token}/click', headers={'Origin': 'http://testserver'}).status_code == 200
    row = db.scalar(select(Result).where(Result.token_hash == digest(token)))
    row.participant.consent = False
    db.commit()
    assert admin.get('/learn/' + token).status_code == 404
    assert admin.post(f'/learn/{token}/submit').status_code == 404


def test_admin_preview_does_not_create_events(admin, db):
    template, _, token, _ = sent_exercise(admin)
    path = f'/api/templates/{template["id"]}/preview'
    for step in ('landing', 'login', 'feedback'):
        response = admin.get(path + '?step=' + step)
        assert response.status_code == 200 and 'VISTA PREVIA' in response.text
    row = db.scalar(select(Result).where(Result.token_hash == digest(token)))
    assert row.decision is None and row.clicked_at is None
    admin.cookies.clear()
    assert admin.get(path).status_code == 401
