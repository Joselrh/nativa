"""Pruebas con dobles HTTP de GPT, FLAN-T5, límites de cuota y caché. NO son inferencia real."""
import json
import httpx
import pytest
from fastapi.testclient import TestClient
from central import main as m, limits
from central.adapters import flan_t5 as flan_module

PRODUCT = {'product_id': 'test-1', 'name': 'Maceta', 'attributes': {'material': 'cerámica', 'dimensiones': '18 x 17 cm'}}


def req(model, task='describe'):
    return {'model': model, 'task': task, 'product': PRODUCT}


@pytest.fixture
def c(monkeypatch):
    monkeypatch.setattr(m, 'KEY', 'test')
    monkeypatch.setenv('OPENAI_API_KEY', 'sk-prueba')
    return TestClient(m.app, headers={'Authorization': 'Bearer test'})


def mock_http(monkeypatch, handler):
    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, 'AsyncClient', lambda **kw: original(transport=httpx.MockTransport(handler)))


def gpt_ok(request):
    body = json.loads(request.content)
    assert body['model'] == 'gpt-5.6-luna' and body['store'] is False
    assert 'cerámica' in body['input'] and 'asistente de accesibilidad' in body['instructions']
    assert request.headers['Authorization'] == 'Bearer sk-prueba'
    return httpx.Response(200, json={'model': 'gpt-5.6-luna-snapshot', 'status': 'completed',
        'output': [{'type': 'reasoning', 'summary': []}, {'type': 'message', 'content': [{'type': 'output_text', 'text': 'Maceta de cerámica de 18 x 17 cm.'}]}],
        'usage': {'input_tokens': 120, 'output_tokens': 30}})


def test_gpt_generation_and_metadata(c, monkeypatch):
    mock_http(monkeypatch, gpt_ok)
    r = c.post('/v1/assistance', json=req('gpt'))
    assert r.status_code == 200
    data = r.json()
    assert data['model'] == 'gpt' and data['text'] == 'Maceta de cerámica de 18 x 17 cm.'
    assert data['metadata']['provider'] == 'openai' and data['metadata']['cache_hit'] is False
    assert data['metadata']['input_tokens'] == 120
    assert limits.usage('gpt')['today'] == 1


def test_gpt_cache_does_not_consume_quota(c, monkeypatch):
    mock_http(monkeypatch, gpt_ok)
    assert c.post('/v1/assistance', json=req('gpt')).status_code == 200
    second = c.post('/v1/assistance', json=req('gpt'))
    assert second.status_code == 200 and second.json()['metadata']['cache_hit'] is True
    assert limits.usage('gpt')['today'] == 1


def test_gpt_daily_limit(c, monkeypatch):
    monkeypatch.setenv('GPT_DAILY_LIMIT', '2')
    monkeypatch.setenv('GPT_CACHE', 'false')
    mock_http(monkeypatch, gpt_ok)
    assert c.post('/v1/assistance', json=req('gpt')).status_code == 200
    assert c.post('/v1/assistance', json=req('gpt')).status_code == 200
    blocked = c.post('/v1/assistance', json=req('gpt'))
    assert blocked.status_code == 429 and 'límite diario' in blocked.json()['detail']
    # Los modelos locales no se ven afectados por el tope de GPT.
    assert limits.usage('gpt')['remaining_today'] == 0


def test_gpt_failed_attempt_is_refunded(c, monkeypatch):
    mock_http(monkeypatch, lambda r: httpx.Response(500, json={'error': {'message': 'fallo'}}))
    assert c.post('/v1/assistance', json=req('gpt')).status_code == 502
    assert limits.usage('gpt')['today'] == 0


@pytest.mark.parametrize('code,expected', [(401, 503), (404, 503), (429, 429), (500, 502)])
def test_gpt_provider_errors(c, monkeypatch, code, expected):
    mock_http(monkeypatch, lambda r: httpx.Response(code, json={'error': {'message': 'x'}}))
    assert c.post('/v1/assistance', json=req('gpt')).status_code == expected


def test_gpt_unavailable_without_key_or_when_disabled(c, monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY')
    assert c.post('/v1/assistance', json=req('gpt')).status_code == 503
    monkeypatch.setenv('OPENAI_API_KEY', 'sk-prueba')
    monkeypatch.setenv('GPT_ENABLED', 'false')
    assert c.post('/v1/assistance', json=req('gpt')).status_code == 503
    caps = c.get('/v1/capabilities').json()
    assert caps['models']['gpt']['available'] is False


def test_gpt_incomplete_without_text(c, monkeypatch):
    mock_http(monkeypatch, lambda r: httpx.Response(200, json={'status': 'incomplete', 'output': []}))
    r = c.post('/v1/assistance', json=req('gpt'))
    assert r.status_code == 502 and 'GPT_MAX_OUTPUT_TOKENS' in r.json()['detail']


def test_rate_limit_per_minute(c, monkeypatch):
    monkeypatch.setenv('RATE_LIMIT_PER_MINUTE', '2')
    mock_http(monkeypatch, lambda r: httpx.Response(200, json={'model': 'llama3.2:1b', 'done': True, 'response': 'ok'}))
    assert c.post('/v1/assistance', json=req('llama')).status_code == 200
    assert c.post('/v1/assistance', json=req('llama')).status_code == 200
    assert c.post('/v1/assistance', json=req('llama')).status_code == 429


def test_flan_without_dependencies_is_explicit_503(c, monkeypatch):
    monkeypatch.setattr(flan_module, '_deps_present', lambda: False)
    r = c.post('/v1/assistance', json=req('flan-t5'))
    assert r.status_code == 503 and 'requirements-flan' in r.json()['detail']
    assert c.get('/v1/capabilities').json()['models']['flan-t5']['available'] is False


def test_flan_generation_with_stubbed_model(c, monkeypatch):
    monkeypatch.setattr(flan_module, '_deps_present', lambda: True)
    monkeypatch.setattr(flan_module.FlanT5Adapter, '_run', lambda self, system, prompt: ('Maceta de cerámica.', 'cpu', 80, 12, 160))
    r = c.post('/v1/assistance', json=req('flan-t5', 'summarize'))
    assert r.status_code == 200
    data = r.json()
    assert data['model'] == 'flan-t5' and data['text'] == 'Maceta de cerámica.'
    assert data['metadata']['provider'] == 'transformers-local' and data['metadata']['device'] == 'cpu'


def test_models_do_not_substitute_each_other(c, monkeypatch):
    """Cada solicitud ejecuta únicamente el modelo pedido."""
    called = []
    monkeypatch.setattr(flan_module, '_deps_present', lambda: True)
    monkeypatch.setattr(flan_module.FlanT5Adapter, '_run', lambda self, s, p: (called.append('flan') or 'texto', 'cpu', 1, 1, 1))
    def handler(request):
        called.append('http:' + request.url.host)
        return httpx.Response(200, json={'model': 'llama3.2:1b', 'done': True, 'response': 'texto'})
    mock_http(monkeypatch, handler)
    assert c.post('/v1/assistance', json=req('flan-t5')).status_code == 200
    assert called == ['flan']


def test_llama_name_without_tag_matches_latest(c, monkeypatch):
    monkeypatch.setenv('LLAMA_MODEL', 'llama3.2')
    mock_http(monkeypatch, lambda r: httpx.Response(200, json={'models': [{'name': 'llama3.2:latest'}, {'name': m.MODEL}]}))
    assert c.get('/v1/capabilities').json()['models']['llama']['available'] is True


def test_placeholder_key_is_rejected(monkeypatch):
    monkeypatch.setattr(m, 'KEY', 'reemplaza-por-una-clave-aleatoria')
    client = TestClient(m.app, headers={'Authorization': 'Bearer reemplaza-por-una-clave-aleatoria'})
    assert client.get('/v1/capabilities').status_code == 503


def test_usage_endpoint(c, monkeypatch):
    mock_http(monkeypatch, gpt_ok)
    c.post('/v1/assistance', json=req('gpt'))
    data = c.get('/v1/usage').json()
    assert data['gpt']['today'] == 1 and data['gpt']['daily_limit'] == 40 and data['cache_enabled'] is True
