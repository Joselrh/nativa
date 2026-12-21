from fastapi.testclient import TestClient
from app.main import app
from app.db import SessionLocal
from app.models import User


def test_profile_favorites_and_admin_order_status():
    with TestClient(app) as c:
        reg=c.post('/api/auth/register',json={'name':'Eva Demo','email':'eva@example.com','phone':'6000-1000','password':'clave-segura-123'})
        assert reg.status_code==200
        token=reg.json()['token']; auth={'Authorization':f'Bearer {token}'}
        upd=c.patch('/api/auth/me',headers=auth,json={'name':'Eva Actualizada','phone':'6000-2222','default_address':'Calle 50','default_district':'Panamá'})
        assert upd.status_code==200 and upd.json()['default_address']=='Calle 50'
        products=c.get('/api/products').json(); pid=products[0]['id']
        assert c.post(f'/api/auth/favorites/{pid}',headers=auth).status_code==200
        favs=c.get('/api/auth/favorites',headers=auth).json(); assert len(favs)==1 and favs[0]['id']==pid
        cart=c.post('/api/carts').json(); c.post(f"/api/carts/{cart['id']}/items",json={'product_id':pid,'quantity':1})
        order=c.post('/api/orders',headers=auth,json={'cart_id':cart['id'],'customer_name':'Eva Actualizada','email':'eva@example.com','shipping_address':'Calle 50','district':'Panamá','phone':'6000-2222','payment_method':'tarjeta_prueba'}).json()
        # La misma cuenta se promueve a admin para validar control de acceso por rol.
        db=SessionLocal()
        try:
            u=db.query(User).filter(User.email=='eva@example.com').first(); u.role='admin'; db.commit()
        finally:
            db.close()
        admin=auth
        rows=c.get('/api/admin/orders',headers=admin); assert rows.status_code==200 and len(rows.json())>=1
        admin_products=c.get('/api/admin/products',headers=admin).json(); assert admin_products[0]['is_active'] is True
        assert c.delete(f'/api/admin/products/{pid}',headers=admin).status_code==200
        admin_products=c.get('/api/admin/products',headers=admin).json(); assert admin_products[0]['is_active'] is False
        assert c.get(f'/api/products/{pid}').status_code==404
        assert c.patch(f'/api/admin/products/{pid}/activate',headers=admin).status_code==200
        admin_products=c.get('/api/admin/products',headers=admin).json(); assert admin_products[0]['is_active'] is True
        assert c.get(f'/api/products/{pid}').status_code==200
        r=c.patch(f"/api/admin/orders/{order['order_number']}/status",headers=admin,json={'status':'preparing'}); assert r.status_code==200 and r.json()['status']=='preparing'
        before=c.get(f'/api/products/{pid}').json()['stock']
        r=c.patch(f"/api/admin/orders/{order['order_number']}/status",headers=admin,json={'status':'cancelled'}); assert r.status_code==200
        after=c.get(f'/api/products/{pid}').json()['stock']; assert after==before+1
        r=c.patch(f"/api/admin/orders/{order['order_number']}/status",headers=admin,json={'status':'cancelled'}); assert r.status_code==200
        after_again=c.get(f'/api/products/{pid}').json()['stock']; assert after_again==after
        other=c.post('/api/auth/register',json={'name':'Cliente Dos','email':'cliente2@example.com','password':'clave-segura-123'}).json()['token']
        assert c.get('/api/admin/products',headers={'Authorization':f'Bearer {other}'}).status_code==403
        assert c.delete(f'/api/auth/favorites/{pid}',headers=auth).status_code==200
        assert c.get('/api/auth/favorites',headers=auth).json()==[]
