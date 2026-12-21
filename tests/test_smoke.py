from fastapi.testclient import TestClient
from app.main import app
from app.db import SessionLocal
from app.models import User

def test_catalog_cart_checkout():
    with TestClient(app) as c:
        assert c.get('/api/health').status_code==200
        products=c.get('/api/products').json(); assert len(products)>=9
        cart=c.post('/api/carts',json={}).json()
        r=c.post(f"/api/carts/{cart['id']}/items",json={'product_id':products[0]['id'],'quantity':2}); assert r.status_code==200
        order=c.post('/api/orders',json={'cart_id':cart['id'],'customer_name':'Usuario Prueba','email':'prueba@example.com','shipping_address':'Calle de prueba 123','district':'Panamá','phone':'6000-0000','payment_method':'tarjeta_prueba'})
        assert order.status_code==200
        no=order.json()['order_number']; assert c.get(f'/api/orders/{no}',headers={'X-Order-Token':order.json()['guest_token']}).status_code==200

def test_admin_requires_role():
    with TestClient(app) as c:
        assert c.get('/api/admin/products').status_code==401
        reg=c.post('/api/auth/register',json={'name':'Cliente','email':'cliente@example.com','password':'clave-segura-123'})
        token=reg.json()['token']; auth={'Authorization':f'Bearer {token}'}
        assert c.get('/api/admin/products',headers=auth).status_code==403
        db=SessionLocal()
        try:
            u=db.query(User).filter(User.email=='cliente@example.com').first(); u.role='admin'; db.commit()
        finally:
            db.close()
        assert c.get('/api/admin/products',headers=auth).status_code==200
