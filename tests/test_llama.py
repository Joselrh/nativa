import json
import httpx
import pytest
from fastapi.testclient import TestClient
from central import main as m
from central.contracts import AssistanceIn

P={'model':'llama','task':'describe','product':{'product_id':'test-1','name':'Maceta','attributes':{'material':'cerámica','dimensiones':'18 x 17 cm'}}}

@pytest.fixture
def c(monkeypatch):
    monkeypatch.setattr(m,'KEY','test')
    return TestClient(m.app,headers={'Authorization':'Bearer test'})

def mock(monkeypatch,handler):
    original=httpx.AsyncClient
    monkeypatch.setattr(httpx,'AsyncClient',lambda **kwargs:original(transport=httpx.MockTransport(handler)))

@pytest.mark.parametrize('product',[
 {},{'product_id':'x','name':'X','attributes':{}},
 {'product_id':'x','name':'X','attributes':{'stock':3}},
 {'product_id':'x','name':'X','attributes':{'dato':'a'*601}},
 {'product_id':'x','name':'X','attributes':{'dato':'ok'},'extra':True}])
def test_bad_product(c,product):
    assert c.post('/v1/assistance',json={**P,'product':product}).status_code==422

def test_input_contract(c):
    assert c.post('/v1/assistance',json={**P,'context':'conflicto'}).status_code==422
    assert c.post('/v1/assistance',json={'model':'llama','task':'describe','context':'x'}).status_code==422
    assert c.post('/v1/assistance',json={**P,'task':'forms'}).status_code==422
    assert AssistanceIn(**P).product.attributes['material']=='cerámica'

@pytest.mark.parametrize('task',['describe','explain','summarize'])
def test_llama_protocol(c,monkeypatch,task):
    def handler(req):
        body=json.loads(req.content)
        assert body['model']=='llama3.2:1b'
        assert 'cerámica' in body['prompt'] and '18 x 17 cm' in body['prompt']
        assert 'asistente de accesibilidad para un catálogo de comercio electrónico' in body['system']
        assert 'no constituye una recomendación de compra' in body['system']
        assert body['options']=={'temperature':0,'seed':42,'num_predict':220,'num_ctx':4096}
        return httpx.Response(200,json={'model':body['model'],'done':True,'response':'Salida controlada de prueba.'})
    mock(monkeypatch,handler)
    r=c.post('/v1/assistance',json={**P,'task':task})
    assert r.status_code==200
    assert r.json()['metadata']['product_id']=='test-1'
    assert r.json()['metadata']['quality_validated'] is False
    assert r.json()['metadata']['experimental_protocol_frozen'] is False
    assert r.json()['metadata']['prompt_version']=='products-structured-es-v2'

@pytest.mark.parametrize('code,expected',[(404,503),(500,502)])
def test_errors(c,monkeypatch,code,expected):
    mock(monkeypatch,lambda r:httpx.Response(code,json={}))
    assert c.post('/v1/assistance',json=P).status_code==expected
