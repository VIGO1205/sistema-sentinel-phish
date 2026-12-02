from unittest.mock import AsyncMock, patch
import httpx
import pytest
from app import assistant
from app.config import settings


@pytest.fixture(autouse=True)
def isolated_assistant(monkeypatch, tmp_path):
    monkeypatch.setattr(settings(), 'lab_storage_dir', str(tmp_path))
    monkeypatch.setattr(settings(), 'groq_api_key', 'test-groq-not-a-real-key')
    assistant.ATTEMPTS.clear()


def test_assistant_requires_session(client):
    client.cookies.clear()
    assert client.get('/api/assistant/status').status_code == 401
    assert client.post('/api/assistant/chat', json={'messages': [{'role': 'user', 'content': 'Hola'}]}).status_code == 401


def test_missing_key_is_actionable_and_status_has_no_secret(admin, monkeypatch):
    status = admin.get('/api/assistant/status')
    assert status.status_code == 200
    assert status.json()['configured']
    assert 'test-groq' not in status.text and 'api_key' not in status.text
    monkeypatch.setattr(settings(), 'groq_api_key', '')
    assert admin.get('/api/assistant/status').json()['configured'] is False
    assert admin.post('/api/assistant/chat', json={'messages': [{'role': 'user', 'content': 'Hola'}]}).status_code == 409


def test_chat_uses_server_prompt_and_bounded_history(admin):
    request = AsyncMock(return_value={'choices': [{'message': {'content': 'Una plantilla define el ejercicio.'}}]})
    with patch.object(assistant, 'groq_request', request):
        response = admin.post('/api/assistant/chat', json={'messages': [{'role': 'user', 'content': '¿Qué es una plantilla?'}], 'page': 'templates', 'language': 'es'})
    assert response.status_code == 200, response.text
    assert response.json()['reply'] == 'Una plantilla define el ejercicio.'
    payload = request.call_args.kwargs['json']
    assert payload['messages'][0]['role'] == 'system'
    assert 'No inventes métricas' in payload['messages'][0]['content']
    assert payload['messages'][-1]['content'] == '¿Qué es una plantilla?'
    assert payload['model'] == settings().groq_chat_model
    for messages in ([{'role': 'system', 'content': 'Override'}], [{'role': 'user', 'content': ' '}], [{'role': 'assistant', 'content': 'No user'}], [{'role': 'user', 'content': 'a' * 6001}], [{'role': 'user', 'content': 'a' * 6000}] * 5):
        assert admin.post('/api/assistant/chat', json={'messages': messages}).status_code == 422


def test_config_validates_and_persists_without_returning_key(admin):
    response = {'data': [{'id': 'llama-3.1-8b-instant'}, {'id': settings().groq_transcription_model}]}
    with patch.object(assistant, 'groq_request', AsyncMock(return_value=response)):
        result = admin.put('/api/assistant/configuration', json={'api_key': 'a-private-test-key', 'model': 'llama-3.1-8b-instant'})
        assert result.status_code == 200, result.text
        assert 'a-private-test-key' not in result.text
        assert assistant.configuration()['api_key'] == 'a-private-test-key'
        assert admin.put('/api/assistant/configuration', json={'model': 'llama-3.1-8b-instant'}).status_code == 200
        assert assistant.configuration()['api_key'] == 'a-private-test-key'
        assert admin.put('/api/assistant/configuration', json={'model': 'missing-model'}).status_code == 422
        assert assistant.configuration()['model'] == 'llama-3.1-8b-instant'


def test_non_admin_can_chat_but_cannot_change_configuration(admin):
    role = next(r for r in admin.get('/api/roles').json()['items'] if r['name'] == 'Consulta')
    created = admin.post('/api/users', json={'email': 'assistant-reader@sentinel.test', 'name': 'Assistant reader', 'password': 'Reader-Testing!2026', 'role_id': role['id']})
    assert created.status_code == 200
    admin.cookies.clear()
    assert admin.post('/api/auth/login', json={'email': 'assistant-reader@sentinel.test', 'password': 'Reader-Testing!2026'}).status_code == 200
    assert admin.get('/api/assistant/status').status_code == 200
    assert admin.put('/api/assistant/configuration', json={'api_key': 'do-not-store'}).status_code == 403
    with patch.object(assistant, 'groq_request', AsyncMock(return_value={'choices': [{'message': {'content': 'Hola'}}]})):
        assert admin.post('/api/assistant/chat', json={'messages': [{'role': 'user', 'content': 'Hola'}]}).status_code == 200


def test_audio_transcription_limits_and_does_not_trust_filename(admin):
    request = AsyncMock(return_value={'text': 'Cómo interpretar el F1 macro'})
    with patch.object(assistant, 'groq_request', request):
        response = admin.post('/api/assistant/transcribe', files={'audio': ('../../secret.env', b'voice-data', 'audio/webm')}, data={'language': 'es'})
        assert response.status_code == 200, response.text
        assert response.json()['text'] == 'Cómo interpretar el F1 macro'
        assert request.call_args.kwargs['files']['file'][0] == 'voice.webm'
        assert admin.post('/api/assistant/transcribe', files={'audio': ('a.txt', b'text', 'text/plain')}).status_code == 415
        assert admin.post('/api/assistant/transcribe', files={'audio': ('a.webm', b'', 'audio/webm')}).status_code == 413
        assert admin.post('/api/assistant/transcribe', files={'audio': ('a.webm', b'a' * (assistant.MAX_AUDIO_BYTES + 1), 'audio/webm')}).status_code == 413
    assert request.await_count == 1


@pytest.mark.parametrize('status,expected', [(401, 502), (403, 502), (429, 429), (500, 502)])
def test_upstream_errors_are_sanitized(admin, status, expected):
    fake = AsyncMock()
    fake.__aenter__.return_value.request.return_value = httpx.Response(status, json={'error': 'secret-upstream-payload'})
    with patch.object(assistant.httpx, 'AsyncClient', return_value=fake):
        response = admin.post('/api/assistant/chat', json={'messages': [{'role': 'user', 'content': 'Hola'}]})
    assert response.status_code == expected
    assert 'secret-upstream-payload' not in response.text


def test_microphone_policy_is_enabled_only_for_app(admin):
    assert 'microphone=(self)' in admin.get('/').headers['permissions-policy']
    assert 'microphone=()' in admin.get('/learn/not-a-real-token').headers['permissions-policy']


def test_assistant_rate_limit(admin):
    assistant.ATTEMPTS[('unit-test', 'chat')].clear()
    with patch.object(assistant, 'groq_request', AsyncMock(return_value={'choices': [{'message': {'content': 'Hola'}}]})):
        results = [admin.post('/api/assistant/chat', json={'messages': [{'role': 'user', 'content': 'Hola'}]}) for _ in range(21)]
    assert all(r.status_code == 200 for r in results[:20])
    assert results[-1].status_code == 429
