from concurrent.futures import ThreadPoolExecutor
import io, json
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db import SessionLocal
from app.models import Product, User, Order, Cart


def account(c, email='owner@example.com', admin=False):
    token=c.post('/api/auth/register',json={'name':'Usuario Prueba','email':email,'password':'clave-segura-123'}).json()['token']
    if admin:
        with SessionLocal() as db:
            db.query(User).filter(User.email==email).first().role='admin';db.commit()
    return {'Authorization':'Bearer '+token}

def cart_payload(c, product=None):
    product=product or c.get('/api/products').json()[0]
    cart=c.post('/api/carts').json()
    assert c.post(f"/api/carts/{cart['id']}/items",json={'product_id':product['id'],'quantity':1}).status_code==200
    return {'cart_id':cart['id'],'customer_name':'Invitado Prueba','email':'guest@example.com','shipping_address':'Calle de prueba 123','district':'Panamá','phone':'60000000','payment_method':'tarjeta_prueba'}, product

def test_guest_order_and_invoice_private():
    with TestClient(app) as c:
        payload,_=cart_payload(c);o=c.post('/api/orders',json=payload).json();path='/api/orders/'+o['order_number']
        for suffix in ['', '/invoice']:
            assert c.get(path+suffix).status_code==404
            assert c.get(path+suffix,headers={'X-Order-Token':'incorrecta'}).status_code==404
            r=c.get(path+suffix,headers={'X-Order-Token':o['guest_token']});assert r.status_code==200
            assert r.headers['cache-control']=='no-store'
        fetched=c.get(path,headers={'X-Order-Token':o['guest_token']}).json()
        assert 'guest_token' not in fetched and 'guest_token_hash' not in fetched
        assert c.get(path,headers=account(c,admin=True)).status_code==200

def test_registered_order_only_owner_or_admin():
    with TestClient(app) as c:
        owner=account(c);other=account(c,'other@example.com')
        payload,_=cart_payload(c);o=c.post('/api/orders',json=payload,headers=owner).json();path='/api/orders/'+o['order_number']
        assert 'guest_token' not in o
        for suffix in ['', '/invoice']:
            assert c.get(path+suffix,headers=owner).status_code==200
            assert c.get(path+suffix,headers=other).status_code==404
            assert c.get(path+suffix).status_code==404

def test_duplicate_checkout_closed_cart_and_invalid_session():
    with TestClient(app) as c:
        payload,p=cart_payload(c)
        assert c.post('/api/orders',json=payload,headers={'Authorization':'Bearer expired'}).status_code==401
        assert c.post('/api/orders',json=payload).status_code==200
        assert c.post('/api/orders',json=payload).status_code==409
        assert c.get(f"/api/products/{p['id']}").json()['stock']==p['stock']-1
        path=f"/api/carts/{payload['cart_id']}/items/{p['id']}"
        assert c.patch(path,json={'quantity':2}).status_code==404
        assert c.delete(path).status_code==404

def test_failed_checkout_rolls_back_every_item():
    with TestClient(app) as c:
        payload,p=cart_payload(c);second=c.get('/api/products').json()[1]
        assert c.post(f"/api/carts/{payload['cart_id']}/items",json={'product_id':second['id'],'quantity':1}).status_code==200
        with SessionLocal() as db:
            db.get(Product,second['id']).is_active=False;db.commit()
        assert c.post('/api/orders',json=payload).status_code==409
        assert c.get(f"/api/products/{p['id']}").json()['stock']==p['stock']
        assert c.get(f"/api/carts/{payload['cart_id']}").status_code==200
        with SessionLocal() as db:assert db.query(Order).count()==0

@pytest.mark.parametrize('same_cart',[False,True])
def test_simultaneous_checkout_reserves_stock_once(same_cart):
    with TestClient(app) as c:
        p=c.get('/api/products').json()[0]
        with SessionLocal() as db:db.get(Product,p['id']).stock=1;db.commit()
        first,_=cart_payload(c,p);second=first if same_cart else cart_payload(c,p)[0]
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda payload:c.post('/api/orders',json=payload).status_code,[first,second]))
        assert sorted(results)==[200,409]
        assert c.get(f"/api/products/{p['id']}").json()['stock']==0
        with SessionLocal() as db:assert db.query(Order).count()==1

def test_admin_validation_and_final_status():
    with TestClient(app) as c:
        auth=account(c,admin=True);p=c.get('/api/products').json()[0]
        body={key:p[key] for key in ['sku','name','description','category_id','price','stock']}
        body['category_id']=9999
        assert c.put(f"/api/admin/products/{p['id']}",headers=auth,json=body).status_code==422
        body['category_id']=p['category_id'];body['image_url']='javascript:alert(1)'
        assert c.put(f"/api/admin/products/{p['id']}",headers=auth,json=body).status_code==422
        payload,_=cart_payload(c);o=c.post('/api/orders',json=payload).json();path='/api/admin/orders/'+o['order_number']+'/status'
        assert c.patch(path,headers=auth,json={'status':'delivered'}).status_code==409
        for status in ['preparing','shipped','delivered']:
            assert c.patch(path,headers=auth,json={'status':status}).status_code==200
        assert c.patch(path,headers=auth,json={'status':'cancelled'}).status_code==409

def test_assistance_unconfigured_and_contract(monkeypatch):
    monkeypatch.delenv('ASSISTANCE_API_URL',raising=False)
    payload={'model':'gpt','task':'summarize','product':{'product_id':'p1','name':'Maceta','attributes':{'material':'cerámica'}}}
    with TestClient(app) as c:
        assert c.get('/api/assistance/capabilities').json()['configured'] is False
        assert c.post('/api/assistance',json=payload).status_code==503
        assert c.post('/api/assistance',json={**payload,'model':'inventado'}).status_code==422
        assert c.post('/api/assistance',json={**payload,'password':'secreto'}).status_code==422
        monkeypatch.setenv('ASSISTANCE_API_URL','http://127.0.0.1:9000/assist')
        def mock(request,timeout):
            assert json.loads(request.data)==payload
            assert timeout==150
            return io.BytesIO(json.dumps({'model':'gpt','task':'summarize','text':'Respuesta controlada de prueba'}).encode())
        monkeypatch.setattr('app.assistance.urlopen',mock)
        r=c.post('/api/assistance',json=payload)
        assert r.status_code==200 and r.json()['text']=='Respuesta controlada de prueba'
        monkeypatch.setattr('app.assistance.urlopen',lambda *a,**kw:io.BytesIO(b'{"model":"llama","task":"summarize","text":"incorrecto"}'))
        assert c.post('/api/assistance',json=payload).status_code==502
        def timeout(*a,**kw):raise TimeoutError()
        monkeypatch.setattr('app.assistance.urlopen',timeout)
        assert c.post('/api/assistance',json=payload).status_code==502

def test_match_never_substitutes_incompatible_product():
    with TestClient(app) as c:
        r=c.post('/api/match',json={'light':'medium','pets':'yes','experience':'new'})
        assert r.status_code==404  # No matching plant in the demo seed.
        assert c.post('/api/match',json={'light':'medium','pets':'no','experience':'mid'}).status_code==200

def test_legacy_schema_migration_preserves_data(tmp_path):
    from sqlalchemy import create_engine, text, inspect
    from app.db import Base
    from app.migrations import migrate_schema
    engine=create_engine('sqlite:///'+str(tmp_path/'legacy.db'))
    Base.metadata.create_all(engine)
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO categories(id,name,slug,icon_key,is_active) VALUES(1,'Categoría histórica','historica','plant',1)"))
        conn.execute(text("INSERT INTO products(id,sku,name,slug,description,price,stock,art_key,taxable,tax_rate,tax_category,is_active,category_id,created_at) VALUES(1,'OLD','Producto histórico','old','Original',12,7,'pot',1,0.07,'general_7',1,1,CURRENT_TIMESTAMP)"))
        conn.execute(text("ALTER TABLE products DROP COLUMN image_url"))
        conn.execute(text("ALTER TABLE orders DROP COLUMN guest_token_hash"))
    migrate_schema(engine);migrate_schema(engine)
    with engine.connect() as conn:
        assert conn.execute(text('SELECT name,stock,image_url FROM products WHERE id=1')).one()==('Producto histórico',7,None)
        assert 'guest_token_hash' in {x['name'] for x in inspect(conn).get_columns('orders')}
    engine.dispose()

def test_assistance_capabilities_checks_central(monkeypatch):
    monkeypatch.setenv('ASSISTANCE_API_URL','http://127.0.0.1:8010/v1/assistance')
    monkeypatch.setenv('ASSISTANCE_API_KEY','test-key')
    central_caps={
        'models':{'llama':{'implemented':True,'available':True,'quality_validated':False}},
        'tasks':['describe','explain','summarize'],
        'planned_functions':{},
        'provider':{'name':'ollama','reachable':True},
        'status':'llama_installed',
    }
    def mock(request,timeout):
        assert request.full_url=='http://127.0.0.1:8010/v1/capabilities'
        assert request.get_header('Authorization')=='Bearer test-key'
        assert timeout==5
        return io.BytesIO(json.dumps(central_caps).encode())
    monkeypatch.setattr('app.assistance.urlopen',mock)
    with TestClient(app) as c:
        result=c.get('/api/assistance/capabilities').json()
    assert result['configured'] is True
    assert result['status']=='ready'
    assert result['central']['models']['llama']['available'] is True
