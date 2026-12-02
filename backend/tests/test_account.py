import uuid
import pytest
from sqlalchemy import select
from app.models import ResetToken, User, now
from app.security import digest
from datetime import timedelta


@pytest.fixture
def account(admin):
    roles = admin.get('/api/roles').json()['items']
    role = next(role for role in roles if role['name'] == 'Consulta')
    email = f'account-{uuid.uuid4().hex}@sentinel.test'
    password = 'Account-Original!2026'
    assert admin.post('/api/users', json={'email': email, 'name': 'Cuenta personal', 'password': password, 'role_id': role['id']}).status_code == 200
    admin.cookies.clear()
    assert admin.post('/api/auth/login', json={'email': email, 'password': password}).status_code == 200
    return admin, email, password


def test_account_routes_require_session(client):
    client.cookies.clear()
    assert client.put('/api/auth/profile', json={'first_name': 'Sin', 'last_name': 'Sesión'}).status_code == 401
    assert client.post('/api/auth/password', json={'current_password': 'old', 'password': 'Another-Password!2026'}).status_code == 401


def test_profile_updates_only_own_name_and_persists(account):
    client, email, _ = account
    previous = client.get('/api/auth/me').json()
    assert previous['first_name'] == 'Cuenta personal' and previous['last_name'] == ''
    response = client.put('/api/auth/profile', json={'first_name': '  Ana María  ', 'last_name': '  De la Cruz  '})
    assert response.status_code == 200
    assert response.json()['name'] == 'Ana María De la Cruz'
    me = client.get('/api/auth/me').json()
    assert me['name'] == 'Ana María De la Cruz' and me['email'] == email and me['role'] == 'Consulta'
    assert me['first_name'] == 'Ana María' and me['last_name'] == 'De la Cruz'
    assert client.post('/api/navigation', json={'module': 'profile', 'event': 'enter'}).status_code == 200
    assert client.get('/api/settings').status_code == 403
    assert client.put('/api/auth/profile', json={'first_name': 'Ana', 'last_name': 'Cruz', 'role_id': 'other'}).status_code == 422
    assert client.put('/api/auth/profile', json={'first_name': '  ', 'last_name': 'Cruz'}).status_code == 422
    assert client.put('/api/auth/profile', json={'first_name': 'A' * 60, 'last_name': 'B' * 60}).status_code == 422
    assert client.get('/api/auth/me').json()['role'] == 'Consulta'


def test_password_rejects_wrong_current_short_and_unchanged(account):
    client, _, password = account
    assert client.post('/api/auth/password', json={'current_password': 'incorrect', 'password': 'Replacement-Password!2026'}).status_code == 400
    assert client.post('/api/auth/password', json={'current_password': password, 'password': 'short'}).status_code == 422
    assert client.post('/api/auth/password', json={'current_password': password, 'password': password}).status_code == 422
    assert client.get('/api/auth/me').status_code == 200


def test_password_change_revokes_sessions_and_reset_links(account, db):
    client, email, password = account
    first_session = client.cookies.get('sentinel_session')
    assert client.post('/api/auth/login', json={'email': email, 'password': password}).status_code == 200
    second_session = client.cookies.get('sentinel_session')
    user = db.scalar(select(User).where(User.email == email))
    token = 'reset-link-issued-before-password-change'
    db.add(ResetToken(id=digest(token), user_id=user.id, expires_at=now() + timedelta(minutes=20)))
    db.commit()
    replacement = 'Replacement-Password!2026'
    changed = client.post('/api/auth/password', json={'current_password': password, 'password': replacement})
    assert changed.status_code == 200
    assert 'sentinel_session' not in client.cookies
    for session in (first_session, second_session):
        assert client.get('/api/auth/me', headers={'Cookie': 'sentinel_session=' + session}).status_code == 401
    assert client.post('/api/auth/reset', json={'token': token, 'password': 'Another-Password!2026'}).status_code == 400
    assert client.post('/api/auth/login', json={'email': email, 'password': password}).status_code == 401
    assert client.post('/api/auth/login', json={'email': email, 'password': replacement}).status_code == 200
