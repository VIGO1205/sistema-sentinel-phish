import random
import secrets
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from .config import settings
from .models import Role, Permission, User, Department, Participant, Template, Campaign, Result
from .security import PERMISSIONS, hash_password, digest
from .difficulty import LEVELS, local_content


def seed(db):
    if db.scalar(select(User).limit(1)):
        return
    if len(settings().admin_password) < 12:
        raise RuntimeError('Configura ADMIN_PASSWORD con al menos 12 caracteres antes de iniciar.')
    roles = {}
    for name, permissions in {
        'Superadministrador': PERMISSIONS,
        'Administrador de seguridad': [p for p in PERMISSIONS if p != 'users:manage'],
        'Auditor': ['dashboard:read', 'campaigns:read', 'participants:read', 'templates:read', 'reports:read', 'reports:export', 'audit:read'],
        'Consulta': ['dashboard:read', 'campaigns:read', 'reports:read'],
    }.items():
        role = Role(name=name, permissions=[Permission(code=p) for p in permissions])
        db.add(role)
        db.flush()
        roles[name] = role
    admin = User(email=settings().admin_email, name='Administrador del laboratorio', role_id=roles['Superadministrador'].id, password_hash=hash_password(settings().admin_password))
    db.add(admin)
    departments = [Department(name=n) for n in ['Finanzas', 'Tecnología', 'Recursos humanos', 'Operaciones', 'Comercial']]
    db.add_all(departments)
    db.flush()
    if not settings().seed_demo:
        db.commit()
        return
    names = ['Ana Torres', 'Luis Mendoza', 'Carla Rojas', 'Diego Flores', 'Valeria Ruiz', 'Mateo Castro', 'Lucía Vargas', 'Andrés León', 'Sofía Ramos', 'Gabriel Soto']
    people = []
    for i, dep in enumerate(departments):
        for j in range(10):
            people.append(Participant(name=f'{names[j]} · {i+1}', email=f'persona{i+1}{j+1}@example.test', department_id=dep.id, consent=True, profile='Analista' if j % 2 else 'Coordinador'))
    db.add_all(people)
    templates = {}
    for level, profile in LEVELS.items():
        subject, body = local_content('{{area}}', level)
        template = Template(name=f'{profile["title"]} · Formación', subject=subject, body=body, difficulty=level, experience_version=1, source='local-rules')
        db.add(template)
        templates[level] = template
    db.flush()
    rng = random.Random(13)
    today = datetime.now(timezone.utc).replace(tzinfo=None)
    for months_ago in range(5, -1, -1):
        month = (today.year * 12 + today.month - 1) - months_ago
        timestamp = datetime(month // 12, month % 12 + 1, 2, 9)
        level = 1 + (5-months_ago) // 2
        campaign = Campaign(name=['Avisos internos', 'Seguridad del equipo', 'Archivos compartidos', 'Calendario del área', 'Revisión de procesos', 'Formación de noviembre'][5-months_ago] + ' · Datos ficticios', template_id=templates[level].id, difficulty=level, status='completed', authorized=True, created_at=timestamp)
        db.add(campaign)
        db.flush()
        for person in people:
            clicked = rng.random() < (0.1 + months_ago * 0.055)
            reported = rng.random() < (0.8 - months_ago * 0.09)
            db.add(Result(campaign_id=campaign.id, participant_id=person.id, token_hash=digest(secrets.token_urlsafe(32)), sent_at=timestamp, clicked_at=timestamp + timedelta(hours=1) if clicked else None, reported_at=timestamp + timedelta(hours=2) if reported else None, created_at=timestamp))
    db.commit()
