import os
import sys
import tempfile
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
temp = tempfile.TemporaryDirectory(prefix='sentinel-tests-', ignore_cleanup_errors=True)
os.environ['DATABASE_URL'] = os.environ.get('TEST_DATABASE_URL', 'sqlite:///' + str(Path(temp.name) / 'test.db'))
os.environ['ADMIN_PASSWORD'] = 'Test-Sentinel-Only!2026'
os.environ['ADMIN_EMAIL'] = 'admin@sentinel.test'
os.environ['AUTOMATION_KEY'] = 'automated-testing-secret'
os.environ['APP_URL'] = 'http://testserver'
os.environ['SEED_DEMO'] = 'true'

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from app.main import app, attempts
from app.db import SessionLocal, engine


@pytest.fixture(scope='session')
def client():
    command.upgrade(Config('alembic.ini'), 'head')
    with TestClient(app) as c:
        yield c
    engine.dispose()


@pytest.fixture
def admin(client):
    attempts.clear()
    r = client.post('/api/auth/login', json={'email': 'admin@sentinel.test', 'password': 'Test-Sentinel-Only!2026'})
    assert r.status_code == 200, r.text
    return client


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session
