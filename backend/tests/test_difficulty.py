from unittest.mock import patch
from sqlalchemy import select
from app.models import Campaign, Department, Participant, Result, Template, now


def test_campaign_inherits_difficulty_and_rejects_conflicting_level(admin, db):
    template = admin.post('/api/templates', json={'name': 'Plantilla avanzada de integración', 'subject': 'Aviso de coordinación', 'body': 'Hola {{nombre}}, revisa este aviso ficticio del equipo de {{area}}.', 'difficulty': 3}).json()
    payload = {'name': 'Nivel enlazado', 'template_id': template['id'], 'authorized': True}
    created = admin.post('/api/campaigns', json=payload)
    assert created.status_code == 200, created.text
    assert created.json()['difficulty'] == 3
    campaign = db.get(Campaign, created.json()['id'])
    assert campaign.difficulty == campaign.template.difficulty == 3
    visible = next(c for c in admin.get('/api/campaigns').json() if c['id'] == campaign.id)
    assert visible['difficulty'] == 3
    rejected = admin.post('/api/campaigns', json={**payload, 'difficulty': 1})
    assert rejected.status_code == 422
    assert 'plantilla' in rejected.json()['detail']
    assert admin.post('/api/campaigns', json={**payload, 'difficulty': 3}).status_code == 200
    assert admin.post('/api/campaigns', json={**payload, 'difficulty': 4}).status_code == 422


def test_all_local_levels_have_distinct_exercise_content(admin):
    department = admin.post('/api/departments', json={'name': 'Niveles sin historial'}).json()
    generated = []
    for level in [1, 2, 3]:
        response = admin.post('/api/templates/generate', json={'department_id': department['id'], 'difficulty': level, 'provider': 'local'})
        assert response.status_code == 200, response.text
        result = response.json()
        assert result['context']['resultados'] == 0
        assert result['template']['difficulty'] == level
        assert result['template']['source'] == 'local-rules'
        generated.append(result['template'])
    assert len({template['body'] for template in generated}) == 3
    assert len({template['subject'] for template in generated}) == 3
    assert 'suspendido HOY' in generated[0]['body'] and 'Estimado usuario' in generated[0]['body']
    assert 'procedimiento' in generated[1]['body'] and 'confirmará' in generated[1]['body']
    assert 'reunión' in generated[2]['body'] and 'calendario' in generated[2]['body']
    assert '1. Comprueba' not in generated[2]['body']


def test_history_support_keeps_the_advanced_scenario(admin, db):
    department = Department(name='Refuerzo del área')
    db.add(department); db.flush()
    person = Participant(name='Participante ficticio', email='nivel-test@example.test', department_id=department.id, consent=True)
    template = Template(name='Historia de prueba', subject='Aviso interno', body='Contenido ficticio de una práctica autorizada.', difficulty=3)
    db.add_all([person, template]); db.flush()
    campaign = Campaign(name='Antecedente aislado', template_id=template.id, department_id=department.id, difficulty=3, authorized=True)
    db.add(campaign); db.flush()
    db.add(Result(campaign_id=campaign.id, participant_id=person.id, token_hash='difficulty-history-only', sent_at=now(), clicked_at=now()))
    db.commit()
    response = admin.post('/api/templates/generate', json={'department_id': department.id, 'difficulty': 3, 'provider': 'local'})
    assert response.status_code == 200
    generated = response.json()
    assert generated['context']['apoyo_adicional'] is True
    assert 'práctica de concientización' not in generated['template']['body']
    assert 'reunión' in generated['template']['body']
    assert generated['template']['difficulty'] == 3


def test_sending_uses_the_selected_template_and_resolves_subject_markers(admin, db):
    department = admin.get('/api/departments').json()[0]
    template = admin.post('/api/templates', json={'name': 'Avanzado con asunto personalizado', 'subject': 'Aviso de {{area}}', 'body': 'Hola {{nombre}}, revisa el aviso ficticio del equipo de {{area}}.', 'difficulty': 3}).json()
    created = admin.post('/api/campaigns', json={'name': 'Envío avanzado enlazado', 'template_id': template['id'], 'department_id': department['id'], 'authorized': True})
    assert created.status_code == 200
    campaign_id = created.json()['id']
    delivered = []
    with patch('app.services.send_mail', side_effect=lambda recipient, subject, body, **kwargs: delivered.append((recipient, subject, body))):
        assert admin.post(f'/api/campaigns/{campaign_id}/run').status_code == 200
    assert delivered
    assert all(subject == 'Aviso de ' + department['name'] for _, subject, _ in delivered)
    assert all('{{nombre}}' not in body and '{{area}}' not in body for _, _, body in delivered)
    assert db.get(Campaign, campaign_id).difficulty == 3


def test_new_demo_campaigns_are_linked_to_matching_template_levels(db, client):
    campaigns = db.scalars(select(Campaign).where(Campaign.name.like('%Datos ficticios'))).all()
    assert len(campaigns) == 6
    assert all(campaign.difficulty == campaign.template.difficulty for campaign in campaigns)
