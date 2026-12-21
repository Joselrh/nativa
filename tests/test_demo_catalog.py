from fastapi.testclient import TestClient
from app.main import app
from app.db import SessionLocal
from app.models import Product
from app.seed import DEMO_PRODUCTS, ensure_demo_catalog


def test_demo_catalog_is_added_once_and_has_varied_detail():
    with TestClient(app) as c:
        products = c.get('/api/products').json()
        names = {p['name'] for p in products}
        assert {row[1] for row in DEMO_PRODUCTS} <= names
        with SessionLocal() as db:
            before = db.query(Product).count()
            ensure_demo_catalog(db)  # segunda ejecución: idempotente
            assert db.query(Product).count() == before
        sparse = next(p for p in products if p['name'] == 'Pulverizador Manual')
        assert sparse['stock'] == 0 and not sparse.get('material') and not sparse.get('color')
