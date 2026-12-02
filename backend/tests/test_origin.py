import pytest
from app.config import settings
from app.security import is_allowed_origin


@pytest.mark.parametrize('origin', ['http://localhost:8000', 'http://127.0.0.1:8000', 'http://[::1]:8000'])
def test_local_browser_addresses_are_allowed(admin, monkeypatch, origin):
    monkeypatch.setattr(settings(), 'app_url', 'http://localhost:8000')
    response = admin.post('/api/navigation', json={'module': 'dashboard', 'event': 'enter'}, headers={'Origin': origin})
    assert response.status_code == 200


@pytest.mark.parametrize('origin', [
    'https://untrusted.test',
    'http://localhost:8001',
    'https://localhost:8000',
    'http://localhost.evil.test:8000',
    'http://127.0.0.2:8000',
    'null',
    'file://',
    'http://evil.test@localhost:8000',
    'http://localhost:bad',
    'http://localhost:8000/unexpected-path',
])
def test_untrusted_origins_remain_blocked(admin, monkeypatch, origin):
    monkeypatch.setattr(settings(), 'app_url', 'http://localhost:8000')
    response = admin.post('/api/navigation', json={'module': 'dashboard', 'event': 'enter'}, headers={'Origin': origin})
    assert response.status_code == 403
    assert response.json()['detail']
    assert response.headers['X-Frame-Options'] == 'DENY'


def test_loopback_aliases_do_not_apply_to_remote_deployments():
    assert not is_allowed_origin('http://localhost:8000', 'https://sentinel.example.test')
    assert not is_allowed_origin('http://127.0.0.1:8000', 'https://sentinel.example.test')
    assert is_allowed_origin('https://sentinel.example.test:443', 'https://sentinel.example.test')
    assert is_allowed_origin('http://LOCALHOST:80', 'http://localhost')
    assert not is_allowed_origin('http://localhost:0', 'http://localhost')
