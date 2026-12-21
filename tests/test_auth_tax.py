from fastapi.testclient import TestClient
from app.main import app


def test_register_login_guest_and_taxed_order():
    with TestClient(app) as c:
        reg=c.post('/api/auth/register',json={'name':'Ana Prueba','email':'ana@example.com','phone':'6000-1111','password':'clave-segura-123'})
        assert reg.status_code==200
        token=reg.json()['token']
        assert c.get('/api/auth/me',headers={'Authorization':f'Bearer {token}'}).status_code==200

        products=c.get('/api/products').json()
        assert products[0]['taxable'] is True
        assert round(products[0]['tax_rate'],2)==0.07
        cart=c.post('/api/carts').json()
        c.post(f"/api/carts/{cart['id']}/items",json={'product_id':products[0]['id'],'quantity':1})
        preview=c.get(f"/api/carts/{cart['id']}").json()
        assert preview['tax_total']>0
        order=c.post('/api/orders',headers={'Authorization':f'Bearer {token}'},json={'cart_id':cart['id'],'customer_name':'Ana Prueba','email':'ana@example.com','shipping_address':'Calle 50, Panamá','district':'Panamá','phone':'6000-1111','payment_method':'tarjeta_prueba'})
        assert order.status_code==200
        data=order.json()
        assert data['user_id'] is not None
        assert round(data['total'],2)==round(data['subtotal']+data['tax_total'],2)
        history=c.get('/api/auth/orders',headers={'Authorization':f'Bearer {token}'})
        assert history.status_code==200 and len(history.json())==1

        # Guest checkout remains intentionally supported.
        cart2=c.post('/api/carts').json()
        c.post(f"/api/carts/{cart2['id']}/items",json={'product_id':products[1]['id'],'quantity':1})
        guest=c.post('/api/orders',json={'cart_id':cart2['id'],'customer_name':'Invitado','email':'guest@example.com','shipping_address':'Vía España, Panamá','district':'Panamá','phone':'6000-2222','payment_method':'contra_entrega'})
        assert guest.status_code==200
        assert guest.json()['user_id'] is None
