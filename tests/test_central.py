"""Pruebas de contrato con dobles: NO son inferencia real."""
import httpx
import pytest
from fastapi.testclient import TestClient
from central import main as m

@pytest.fixture
def c(monkeypatch):
    monkeypatch.setattr(m, 'KEY', 'test-only')
    return TestClient(m.app, headers={'Authorization':'Bearer test-only'})

P = {'model':'local','task':'explain','context':'Maceta de cerámica. Precio 16 PAB.'}

def test_auth_and_validation(c):
    assert c.get('/health').status_code == 200
    assert c.post('/v1/assistance',json=P,headers={'Authorization':'wrong'}).status_code == 401
    for context in ['', '   ', 'a'*10001]:
        assert c.post('/v1/assistance',json={**P,'context':context}).status_code == 422
    assert c.post('/v1/assistance',json={**P,'secret':'x'}).status_code == 422
    assert c.post('/v1/assistance',json={**P,'task':'forms'}).status_code == 422
    # Los modelos de la tesis exigen product estructurado: con context el contrato los rechaza.
    for model in ['gpt','flan-t5','llama']:
        assert c.post('/v1/assistance',json={**P,'model':model}).status_code == 422

def mock_http(monkeypatch, handler):
    original = httpx.AsyncClient
    monkeypatch.setattr(m.httpx, 'AsyncClient', lambda **kw: original(transport=httpx.MockTransport(handler)))

def test_generation_contract(c, monkeypatch):
    def handler(request):
        import json
        b=json.loads(request.content)
        assert b['model']==m.MODEL and b['stream'] is False
        assert P['context'] in b['prompt']
        return httpx.Response(200,json={'model':m.MODEL,'response':'Salida controlada, no IA.', 'done':True})
    mock_http(monkeypatch,handler)
    r=c.post('/v1/assistance',json=P)
    assert r.status_code==200
    assert r.json()['metadata']['model_id']==m.MODEL
    assert r.json()['text']=='Salida controlada, no IA.'

@pytest.mark.parametrize('code,body,expected',[(404,{},503),(500,{},502),(200,{'response':''},502),(200,{'model':'otro','response':'x','done':True},502)])
def test_provider_errors(c,monkeypatch,code,body,expected):
    mock_http(monkeypatch,lambda _:httpx.Response(code,json=body))
    assert c.post('/v1/assistance',json=P).status_code==expected

@pytest.mark.parametrize('error,expected',[(httpx.ConnectError,503),(httpx.ReadTimeout,504)])
def test_network_errors(c,monkeypatch,error,expected):
    def handler(r): raise error('test',request=r)
    mock_http(monkeypatch,handler)
    assert c.post('/v1/assistance',json=P).status_code==expected

def test_readiness(c,monkeypatch):
    mock_http(monkeypatch,lambda _:httpx.Response(200,json={'models':[{'name':m.MODEL},{'name':m.THESIS_ADAPTERS['llama'].model_id}]}))
    assert c.get('/ready').status_code==200
    assert c.get('/v1/capabilities').json()['models']['gpt']['implemented'] is True

def test_busy(c,monkeypatch):
    class Busy:
        def locked(self):return True
    monkeypatch.setattr(m,'lock',Busy())
    assert c.post('/v1/assistance',json=P).status_code==429

def test_approved_scope_and_no_assumed_roles(c,monkeypatch):
    mock_http(monkeypatch,lambda _:httpx.Response(200,json={'models':[{'name':m.MODEL},{'name':m.THESIS_ADAPTERS['llama'].model_id}]}))
    caps=c.get('/v1/capabilities').json()
    assert set(m.THESIS_ADAPTERS)=={'gpt','flan-t5','llama'}
    assert caps['models']['local']['eligible_for_thesis_evaluation'] is False
    for name in ['gpt','flan-t5','llama']:
        assert caps['models'][name]['supported_tasks']==['describe','explain','summarize']
        assert caps['models'][name]['task_assignment']=='nonexclusive'
        assert caps['models'][name]['implemented'] is True
        assert caps['models'][name]['quality_validated'] is False
    assert {k for k,v in caps['planned_functions'].items() if v['priority']=='primary'}=={'describe','labels','navigation','forms'}
    assert caps['planned_functions']['summarize']['priority']=='complementary'

def test_evaluation_protocol_matches_scope():
    import json
    from pathlib import Path
    protocol=json.loads((Path(__file__).resolve().parents[1]/'evaluation/protocol.json').read_text())
    assert set(protocol['models'])==set(m.THESIS_ADAPTERS)
    assert protocol['exclusive_task_assignments']=={}
    assert protocol['common_task']=='describe'
    assert protocol['winner_selection'] is False and protocol['global_ranking'] is False
    assert protocol['dataset']['frozen'] is False
    assert protocol['status']=='planned_not_executed'
