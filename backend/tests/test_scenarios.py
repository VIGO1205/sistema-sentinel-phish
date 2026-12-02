import re
import uuid
from collections import Counter
from unittest.mock import patch
import pytest
from sqlalchemy import select
from app.models import Result, Template
from app.security import digest
from test_experiences import FormInspector

EXPECTED_ACTIONS = {
    'document': ('submit', 'acknowledge'), 'approval': ('approve', 'approve'),
    'account': ('submit', 'acknowledge'), 'survey': ('submit', 'submit'),
    'notice': ('acknowledge', 'acknowledge'),
}


def department_with_people(client, count=1):
    key = uuid.uuid4().hex[:12]
    department = client.post('/api/departments', json={'name': 'Catálogo ' + key}).json()
    for index in range(count):
        assert client.post('/api/participants', json={'name': f'Persona {index}', 'email': f'{key}-{index}@example.test', 'department_id': department['id'], 'consent': True}).status_code == 200
    return department['id']


def generate(client, department, scenario, level=2, kind='phishing', variant='a', path='/api/templates/generate'):
    response = client.post(path, json={'department_id': department, 'scenario': scenario, 'difficulty': level, 'message_type': kind, 'variant_key': variant, 'provider': 'local'})
    assert response.status_code == 200, response.text
    return response.json()['template']


def dispatch(client, department, templates):
    created = client.post('/api/campaigns', json={'name': 'Composición de prueba', 'department_id': department, 'template_id': templates[0]['id'], 'template_ids': [t['id'] for t in templates], 'authorized': True})
    assert created.status_code == 200, created.text
    cid = created.json()['id']
    with patch('app.services.send_mail') as mail:
        response = client.post(f'/api/campaigns/{cid}/run')
        assert response.status_code == 200, response.text
        tokens = {call.args[0]: re.search(r'/learn/([\w-]+)', call.args[2]).group(1) for call in mail.call_args_list}
    return cid, tokens


@pytest.mark.parametrize('scenario', list(EXPECTED_ACTIONS))
@pytest.mark.parametrize('level', [1, 2, 3])
@pytest.mark.parametrize('kind', ['phishing', 'legitimate'])
def test_each_scenario_level_and_control_has_its_own_valid_action(admin, db, scenario, level, kind):
    dep = department_with_people(admin)
    template = generate(admin, dep, scenario, level, kind)
    assert template['design']['scenario'] == scenario and template['design']['catalog_version'] == 1
    assert template['experience_version'] == 3 and template['signature']
    cid, tokens = dispatch(admin, dep, [template])
    token = next(iter(tokens.values()))
    landing = admin.get('/learn/' + token)
    assert landing.status_code == 200
    parser = FormInspector(); parser.feed(landing.text)
    assert all('name' not in field for field in parser.inputs)
    row = db.scalar(select(Result).where(Result.token_hash == digest(token)))
    assert row.decision is None and row.clicked_at is None
    action = EXPECTED_ACTIONS[scenario][kind == 'legitimate']
    assert admin.post(f'/learn/{token}/{action}').status_code == 200
    db.refresh(row)
    assert row.decision == action and row.assigned_template_id == template['id']
    results = admin.get(f'/api/campaigns/{cid}/results').json()
    assert results['campaign']['correct' if kind == 'legitimate' else 'missed'] == 1
    assert results['items'][0]['scenario'] == scenario and results['items'][0]['difficulty'] == level
    assert len(results['campaign']['scenario_stats']) == 1
    assert admin.get(f'/api/templates/{template["id"]}/preview?step=feedback&decision={action}').status_code == 200


def test_drafts_preview_and_variant_rotation_do_not_save_until_commit(admin):
    dep = department_with_people(admin)
    before = len(admin.get('/api/templates').json())
    draft = generate(admin, dep, 'approval', path='/api/templates/draft')
    assert draft['id'] is None
    preview = admin.post('/api/templates/preview', json=draft)
    assert preview.status_code == 200 and 'Aprobar solicitud' in preview.json()['html']
    assert len(admin.get('/api/templates').json()) == before
    saved = admin.post('/api/templates', json=draft)
    assert saved.status_code == 200 and saved.json()['design'] == draft['design']
    variants = [saved.json()] + [generate(admin, dep, 'approval', variant='auto') for _ in range(3)]
    assert [t['variant_key'] for t in variants] == ['a', 'b', 'c', 'a']
    assert len({t['design']['brand'] for t in variants}) == 3
    assert len({t['subject'] for t in variants}) == 3


def test_mixed_assignment_is_balanced_avoids_repeats_and_survives_retry(admin, db):
    dep = department_with_people(admin, 4)
    pool = [generate(admin, dep, 'approval', 1), generate(admin, dep, 'survey', 3, 'legitimate')]
    cid, tokens = dispatch(admin, dep, pool)
    first = admin.get(f'/api/campaigns/{cid}/results').json()
    assert first['campaign']['message_type'] == 'mixed' and first['campaign']['difficulty'] is None
    assert first['campaign']['difficulty_levels'] == [1, 3]
    assert Counter(row['template_id'] for row in first['items']) == {pool[0]['id']: 2, pool[1]['id']: 2}
    assert first['campaign']['phishing_delivered'] == first['campaign']['control_delivered'] == 2
    assert first['campaign']['repeated_experiences'] == 0
    with patch('app.services.send_mail') as mail:
        assert admin.post(f'/api/campaigns/{cid}/run').json()['sent'] == 0
        mail.assert_not_called()
    assert admin.get(f'/api/campaigns/{cid}/results').json()['items'] == first['items']
    for email, token in tokens.items():
        row = db.scalar(select(Result).where(Result.token_hash == digest(token)))
        event = 'approve' if row.assigned_template.scenario == 'approval' else 'submit'
        assert admin.post(f'/learn/{token}/{event}').status_code == 200
    data = admin.get(f'/api/dashboard?campaign_id={cid}').json()
    assert data['correct'] == data['missed'] == 2
    assert data['submissions'] == 0 and data['approvals'] == 2
    assert len(data['scenario_stats']) == len(data['variant_stats']) == len(data['level_stats']) == 2
    second_id, _ = dispatch(admin, dep, pool)
    second = admin.get(f'/api/campaigns/{second_id}/results').json()
    originals = {row['email']: row['template_id'] for row in first['items']}
    assert all(row['template_id'] != originals[row['email']] for row in second['items'])
    assert second['campaign']['repeated_experiences'] == 0
    third_id, _ = dispatch(admin, dep, pool)
    assert admin.get(f'/api/campaigns/{third_id}/results').json()['campaign']['repeated_experiences'] == 4


@pytest.mark.parametrize('kind,expected', [('phishing', 'correct'), ('legitimate', 'false_positives')])
def test_rejecting_a_request_uses_the_rule_and_first_decision_is_frozen(admin, kind, expected):
    dep = department_with_people(admin)
    template = generate(admin, dep, 'approval', kind=kind)
    cid, tokens = dispatch(admin, dep, [template])
    token = next(iter(tokens.values()))
    assert admin.post(f'/learn/{token}/submit').status_code == 422
    assert admin.post(f'/learn/{token}/reject').status_code == 200
    assert admin.post(f'/learn/{token}/approve').status_code == 200
    result = admin.get(f'/api/campaigns/{cid}/results').json()
    assert result['campaign'][expected] == 1
    assert result['items'][0]['declined_at'] and result['items'][0]['approved_at'] is None


def test_catalog_is_authenticated_and_input_cannot_inject_a_renderer(admin):
    catalog = admin.get('/api/scenarios').json()
    assert len(catalog['items']) == 5 and all(len(item['variants']) == 3 for item in catalog['items'])
    dep = department_with_people(admin)
    assert admin.post('/api/templates/generate', json={'department_id': dep, 'scenario': 'external-url'}).status_code == 422
    draft = generate(admin, dep, 'notice', path='/api/templates/draft')
    draft['design'] = {'brand': '<script>bad()</script>', 'accent': 'javascript:bad()'}
    preview = admin.post('/api/templates/preview', json=draft)
    assert preview.status_code == 200 and 'bad()' not in preview.json()['html']
    assert admin.post('/api/templates', json={**draft, 'sender_name': 'Injected\nBcc: outsider'}).status_code == 422
    admin.cookies.clear()
    assert admin.get('/api/scenarios').status_code == 401


def test_small_mixed_cohort_receives_both_kinds_even_with_more_templates(admin):
    dep = department_with_people(admin, 2)
    pool = [generate(admin, dep, 'approval'), generate(admin, dep, 'survey'), generate(admin, dep, 'notice', kind='legitimate'), generate(admin, dep, 'document', kind='legitimate')]
    cid, _ = dispatch(admin, dep, pool)
    data = admin.get(f'/api/campaigns/{cid}/results').json()['campaign']
    assert data['phishing_delivered'] == data['control_delivered'] == 1
