from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timezone
from html import escape
import secrets, hmac
from sqlalchemy import update

from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import IntegrityError

from .db import Base, engine, get_db, SessionLocal
from .models import Category, Product, Cart, CartItem, NewsletterSubscriber, Order, OrderItem, User, UserSession, Favorite
from .schemas import CartItemIn, CartQtyIn, NewsletterIn, MatchIn, OrderIn, ProductAdminIn, RegisterIn, LoginIn, ProfileUpdateIn, OrderStatusIn
from .seed import seed, ensure_demo_catalog
from .config import BASE_DIR
from .security import hash_password, verify_password, new_session_token, hash_session_token
from .migrations import migrate_schema


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def startup():
    Base.metadata.create_all(engine)
    migrate_schema(engine)
    db = SessionLocal()
    try:
        seed(db)
        ensure_demo_catalog(db)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    startup()
    yield


app = FastAPI(
    title='Nativa Commerce API',
    version='6.3.0',
    description='Prototipo académico de comercio electrónico Nativa. Incluye recorridos de tienda y un puente servidor-a-servidor hacia una API central experimental de asistencia accesible; no constituye una tienda comercial ni una certificación de accesibilidad.',
    lifespan=lifespan,
)
FRONTEND = BASE_DIR / 'frontend'
app.mount('/assets', StaticFiles(directory=FRONTEND / 'assets'), name='assets')
CENT = Decimal('0.01')


def q2(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def admin_guard(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    """Protege operaciones administrativas mediante una sesión autenticada con rol admin."""
    user = auth_user(authorization, db, required=True)
    if user.role != 'admin':
        raise HTTPException(status_code=403, detail='Esta cuenta no tiene permisos de administrador.')
    return user


def auth_user(authorization: str | None, db: Session, required: bool = False):
    if not authorization or not authorization.lower().startswith('bearer '):
        if required:
            raise HTTPException(401, 'Debes iniciar sesión.')
        return None
    raw = authorization.split(' ', 1)[1].strip()
    if not raw:
        if required:
            raise HTTPException(401, 'Sesión inválida.')
        return None
    token_hash = hash_session_token(raw)
    session = db.query(UserSession).options(joinedload(UserSession.user)).filter(UserSession.token_hash == token_hash).first()
    if not session or session.expires_at < utc_now() or not session.user.is_active:
        if session:
            db.delete(session); db.commit()
        if required:
            raise HTTPException(401, 'La sesión expiró o no es válida.')
        return None
    return session.user


def user_dict(u: User):
    return {'id': u.id, 'name': u.name, 'email': u.email, 'phone': u.phone, 'default_address': u.default_address, 'default_district': u.default_district, 'role': u.role, 'created_at': u.created_at.isoformat()}


def product_dict(p: Product):
    return {
        'id': p.id, 'sku': p.sku, 'name': p.name, 'slug': p.slug, 'description': p.description,
        'image_url': p.image_url, 'price': float(p.price), 'stock': p.stock, 'art_key': p.art_key, 'material': p.material,
        'color': p.color, 'dimensions': p.dimensions, 'care_level': p.care_level,
        'light_requirement': p.light_requirement, 'pet_safe': p.pet_safe,
        'taxable': bool(p.taxable), 'tax_rate': float(p.tax_rate or 0), 'tax_category': p.tax_category,
        'category_id': p.category_id, 'category_name': p.category.name, 'category_slug': p.category.slug,
        'is_active': bool(p.is_active)
    }


def calc_line(product: Product, quantity: int):
    subtotal = q2(product.price * quantity)
    rate = Decimal(str(product.tax_rate or 0)) if product.taxable else Decimal('0.00')
    tax = q2(subtotal * rate)
    return subtotal, rate, tax


def cart_dict(c: Cart):
    items = []
    subtotal = Decimal('0.00'); tax_total = Decimal('0.00')
    for x in c.items:
        sub, rate, tax = calc_line(x.product, x.quantity)
        subtotal += sub; tax_total += tax
        items.append({
            'product_id': x.product_id, 'sku': x.product.sku, 'name': x.product.name,
            'unit_price': float(x.product.price), 'quantity': x.quantity, 'subtotal': float(sub),
            'taxable': bool(x.product.taxable), 'tax_rate': float(rate), 'tax_amount': float(tax),
            'stock': x.product.stock
        })
    subtotal = q2(subtotal); tax_total = q2(tax_total); total = q2(subtotal + tax_total)
    return {'id': c.id, 'status': c.status, 'items': items, 'subtotal': float(subtotal), 'tax_total': float(tax_total), 'total': float(total)}


def order_dict(o: Order):
    return {
        'order_number': o.order_number, 'user_id': o.user_id, 'customer_name': o.customer_name,
        'email': o.email, 'phone': o.phone, 'shipping_address': o.shipping_address,
        'district': o.district, 'payment_method': o.payment_method, 'status': o.status,
        'subtotal': float(o.subtotal or 0), 'tax_total': float(o.tax_total or 0), 'total': float(o.total),
        'created_at': o.created_at.isoformat(),
        'items': [{
            'product_id': x.product_id, 'sku': x.sku, 'name': x.name, 'unit_price': float(x.unit_price),
            'quantity': x.quantity, 'subtotal': float(x.subtotal), 'tax_rate': float(x.tax_rate or 0),
            'tax_amount': float(x.tax_amount or 0)
        } for x in o.items]
    }


@app.get('/api/health')
def health():
    return {'status': 'ok', 'service': 'nativa-commerce', 'version': '6.3.0'}


# ---------- Auth ----------
@app.post('/api/auth/register')
def register(data: RegisterIn, db: Session = Depends(get_db)):
    email = str(data.email).lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(409, 'Ya existe una cuenta con este correo.')
    u = User(name=data.name.strip(), email=email, phone=(data.phone or '').strip() or None, password_hash=hash_password(data.password), role='customer')
    db.add(u); db.flush()
    raw, token_hash, expires = new_session_token()
    db.add(UserSession(user_id=u.id, token_hash=token_hash, expires_at=expires))
    db.commit(); db.refresh(u)
    return {'token': raw, 'user': user_dict(u)}


@app.post('/api/auth/login')
def login(data: LoginIn, db: Session = Depends(get_db)):
    email = str(data.email).lower().strip()
    u = db.query(User).filter(User.email == email, User.is_active == True).first()
    if not u or not verify_password(data.password, u.password_hash):
        raise HTTPException(401, 'Correo o contraseña incorrectos.')
    raw, token_hash, expires = new_session_token()
    db.add(UserSession(user_id=u.id, token_hash=token_hash, expires_at=expires)); db.commit()
    return {'token': raw, 'user': user_dict(u)}


@app.get('/api/auth/me')
def me(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    return user_dict(auth_user(authorization, db, required=True))


@app.post('/api/auth/logout')
def logout(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    if authorization and authorization.lower().startswith('bearer '):
        token_hash = hash_session_token(authorization.split(' ', 1)[1].strip())
        session = db.query(UserSession).filter(UserSession.token_hash == token_hash).first()
        if session:
            db.delete(session); db.commit()
    return {'status': 'logged_out'}


@app.get('/api/auth/orders')
def my_orders(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    u = auth_user(authorization, db, required=True)
    orders = db.query(Order).options(joinedload(Order.items)).filter(Order.user_id == u.id).order_by(Order.created_at.desc()).all()
    return [order_dict(o) for o in orders]


@app.patch('/api/auth/me')
def update_me(data: ProfileUpdateIn, authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    u = auth_user(authorization, db, required=True)
    changes = data.model_dump(exclude_unset=True) if hasattr(data, 'model_dump') else data.dict(exclude_unset=True)
    if 'name' in changes and changes['name'] is not None:
        u.name = changes['name'].strip()
    if 'phone' in changes:
        u.phone = (changes['phone'] or '').strip() or None
    if 'default_address' in changes:
        u.default_address = (changes['default_address'] or '').strip() or None
    if 'default_district' in changes:
        u.default_district = (changes['default_district'] or '').strip() or None
    db.commit(); db.refresh(u)
    return user_dict(u)


@app.get('/api/auth/favorites')
def my_favorites(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    u = auth_user(authorization, db, required=True)
    favs = (db.query(Favorite).options(joinedload(Favorite.product).joinedload(Product.category))
            .filter(Favorite.user_id == u.id).order_by(Favorite.created_at.desc()).all())
    return [product_dict(f.product) for f in favs if f.product and f.product.is_active]


@app.post('/api/auth/favorites/{product_id}')
def add_favorite(product_id: int, authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    u = auth_user(authorization, db, required=True)
    p = db.query(Product).filter(Product.id == product_id, Product.is_active == True).first()
    if not p:
        raise HTTPException(404, 'Producto no encontrado.')
    exists = db.query(Favorite).filter(Favorite.user_id == u.id, Favorite.product_id == product_id).first()
    if not exists:
        db.add(Favorite(user_id=u.id, product_id=product_id))
        try: db.commit()
        except IntegrityError: db.rollback()
    return {'status': 'saved', 'product_id': product_id}


@app.delete('/api/auth/favorites/{product_id}')
def remove_favorite(product_id: int, authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    u = auth_user(authorization, db, required=True)
    fav = db.query(Favorite).filter(Favorite.user_id == u.id, Favorite.product_id == product_id).first()
    if fav:
        db.delete(fav); db.commit()
    return {'status': 'removed', 'product_id': product_id}


# ---------- Catalog ----------
@app.get('/api/categories')
def categories(db: Session = Depends(get_db)):
    return [{'id': c.id, 'name': c.name, 'slug': c.slug, 'icon_key': c.icon_key} for c in db.query(Category).filter(Category.is_active == True).order_by(Category.id).all()]


@app.get('/api/products')
def products(db: Session = Depends(get_db)):
    ps = db.query(Product).options(joinedload(Product.category)).filter(Product.is_active == True).order_by(Product.id).all()
    return [product_dict(p) for p in ps]


@app.get('/api/products/{product_id}')
def product(product_id: int, db: Session = Depends(get_db)):
    p = db.query(Product).options(joinedload(Product.category)).filter(Product.id == product_id, Product.is_active == True).first()
    if not p:
        raise HTTPException(404, 'Producto no encontrado.')
    return product_dict(p)


# ---------- Cart ----------
@app.post('/api/carts')
def create_cart(db: Session = Depends(get_db)):
    c = Cart(id=str(uuid4())); db.add(c); db.commit(); db.refresh(c); return cart_dict(c)


@app.get('/api/carts/{cart_id}')
def get_cart(cart_id: str, db: Session = Depends(get_db)):
    c = db.query(Cart).options(joinedload(Cart.items).joinedload(CartItem.product)).filter(Cart.id == cart_id, Cart.status == 'active').first()
    if not c:
        raise HTTPException(404, 'Carrito no encontrado o cerrado.')
    return cart_dict(c)


@app.post('/api/carts/{cart_id}/items')
def add_item(cart_id: str, data: CartItemIn, db: Session = Depends(get_db)):
    locked = db.execute(update(Cart).where(Cart.id == cart_id, Cart.status == 'active').values(status='active')).rowcount
    if locked != 1:
        db.rollback(); raise HTTPException(404, 'Carrito no encontrado.')
    c = db.query(Cart).filter(Cart.id == cart_id, Cart.status == 'active').first()
    p = db.query(Product).filter(Product.id == data.product_id, Product.is_active == True).first()
    if not c: raise HTTPException(404, 'Carrito no encontrado.')
    if not p: raise HTTPException(404, 'Producto no encontrado.')
    item = db.query(CartItem).filter(CartItem.cart_id == cart_id, CartItem.product_id == p.id).first()
    newq = (item.quantity if item else 0) + data.quantity
    if newq > p.stock: raise HTTPException(409, f'Solo hay {p.stock} unidades disponibles.')
    if item: item.quantity = newq
    else: db.add(CartItem(cart_id=cart_id, product_id=p.id, quantity=data.quantity))
    db.commit(); return get_cart(cart_id, db)


@app.patch('/api/carts/{cart_id}/items/{product_id}')
def update_item(cart_id: str, product_id: int, data: CartQtyIn, db: Session = Depends(get_db)):
    locked = db.execute(update(Cart).where(Cart.id == cart_id, Cart.status == 'active').values(status='active')).rowcount
    if locked != 1:
        db.rollback(); raise HTTPException(404, 'Carrito no encontrado.')
    get_cart(cart_id, db)
    item = db.query(CartItem).filter(CartItem.cart_id == cart_id, CartItem.product_id == product_id).first()
    if not item: raise HTTPException(404, 'Producto no encontrado en el carrito.')
    p = db.query(Product).filter(Product.id == product_id).first()
    if data.quantity > p.stock: raise HTTPException(409, f'Solo hay {p.stock} unidades disponibles.')
    item.quantity = data.quantity; db.commit(); return get_cart(cart_id, db)


@app.delete('/api/carts/{cart_id}/items/{product_id}')
def delete_item(cart_id: str, product_id: int, db: Session = Depends(get_db)):
    locked = db.execute(update(Cart).where(Cart.id == cart_id, Cart.status == 'active').values(status='active')).rowcount
    if locked != 1:
        db.rollback(); raise HTTPException(404, 'Carrito no encontrado.')
    get_cart(cart_id, db)
    item = db.query(CartItem).filter(CartItem.cart_id == cart_id, CartItem.product_id == product_id).first()
    if not item: raise HTTPException(404, 'Producto no encontrado en el carrito.')
    db.delete(item); db.commit(); return get_cart(cart_id, db)


@app.post('/api/newsletter')
def newsletter(data: NewsletterIn, db: Session = Depends(get_db)):
    email = str(data.email).lower(); exists = db.query(NewsletterSubscriber).filter(NewsletterSubscriber.email == email).first()
    if exists: return {'status': 'already_subscribed'}
    db.add(NewsletterSubscriber(email=email)); db.commit(); return {'status': 'subscribed'}


@app.post('/api/match')
def match(data: MatchIn, db: Session = Depends(get_db)):
    target = 'Calathea Orbifolia' if data.pets == 'yes' else 'Sansevieria' if data.light == 'low' else 'Suculenta Jade' if data.light == 'high' else 'Pothos' if data.experience == 'new' else 'Monstera Deliciosa'
    p = db.query(Product).filter(Product.name == target, Product.is_active == True, Product.stock > 0).first()
    if not p:
        raise HTTPException(404, 'No hay una planta disponible que coincida con estas preferencias. Revisa el catálogo o cambia las opciones.')
    return {'product_id': p.id, 'product_name': p.name, 'reason': 'La recomendación se calcula con reglas de luz, mascotas y experiencia. Esta función comercial se mantiene separada de la IA de accesibilidad.'}


# ---------- Orders / checkout ----------
@app.post('/api/orders')
def create_order(data: OrderIn, authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    if data.payment_method not in {'tarjeta_prueba', 'contra_entrega'}:
        raise HTTPException(422, 'Método de pago no permitido.')
    u = auth_user(authorization, db, required=bool(authorization))
    claimed = db.execute(update(Cart).where(Cart.id == data.cart_id, Cart.status == 'active').values(status='processing')).rowcount
    if claimed != 1:
        db.rollback(); raise HTTPException(409, 'Este carrito ya fue procesado o no existe.')
    c = db.query(Cart).options(joinedload(Cart.items).joinedload(CartItem.product)).filter(Cart.id == data.cart_id).first()
    if not c or not c.items:
        db.rollback(); raise HTTPException(409, 'El carrito está vacío.')
    subtotal = Decimal('0.00'); tax_total = Decimal('0.00')
    lines = []
    for x in c.items:
        reserved = db.execute(update(Product).where(Product.id == x.product_id, Product.is_active == True, Product.stock >= x.quantity).values(stock=Product.stock-x.quantity).execution_options(synchronize_session=False)).rowcount
        if reserved != 1:
            db.rollback(); raise HTTPException(409, 'Producto agotado, desactivado o con stock insuficiente.')
        sub, rate, tax = calc_line(x.product, x.quantity)
        subtotal += sub; tax_total += tax; lines.append((x, sub, rate, tax))
    subtotal = q2(subtotal); tax_total = q2(tax_total); total = q2(subtotal + tax_total)

    no = 'NAT-' + utc_now().strftime('%Y%m%d') + '-' + uuid4().hex[:12].upper()
    guest_key = secrets.token_urlsafe(32) if u is None else None
    o = Order(
        guest_token_hash=hash_session_token(guest_key) if guest_key else None,
        order_number=no, user_id=(u.id if u else None), customer_name=data.customer_name,
        email=str(data.email).lower(), phone=data.phone, shipping_address=data.shipping_address,
        district=data.district, payment_method=data.payment_method, subtotal=subtotal,
        tax_total=tax_total, total=total
    )
    db.add(o); db.flush()
    for x, sub, rate, tax in lines:
        db.add(OrderItem(order_id=o.id, product_id=x.product.id, sku=x.product.sku, name=x.product.name,
                         unit_price=x.product.price, quantity=x.quantity, subtotal=sub, tax_rate=rate, tax_amount=tax))
    c.status = 'ordered'; db.commit(); db.refresh(o)
    result = order_dict(o)
    if guest_key: result['guest_token'] = guest_key
    return result


def authorized_order(order_number, authorization, guest_token, db):
    o = db.query(Order).options(joinedload(Order.items)).filter(Order.order_number == order_number).first()
    user = auth_user(authorization, db)
    permitted = o and user and (user.role == 'admin' or o.user_id == user.id)
    if o and o.user_id is None and o.guest_token_hash and guest_token:
        permitted = permitted or hmac.compare_digest(o.guest_token_hash, hash_session_token(guest_token))
    if not permitted: raise HTTPException(404, 'Pedido no disponible con este acceso.')
    return o

@app.get('/api/orders/{order_number}')
def get_order(order_number: str, authorization: str | None = Header(default=None), x_order_token: str | None = Header(default=None), db: Session = Depends(get_db)):
    return order_dict(authorized_order(order_number, authorization, x_order_token, db))

@app.get('/api/orders/{order_number}/invoice', response_class=HTMLResponse)
def invoice(order_number: str, authorization: str | None = Header(default=None), x_order_token: str | None = Header(default=None), db: Session = Depends(get_db)):
    o = authorized_order(order_number, authorization, x_order_token, db)
    rows = ''.join(
        f'<tr><td>{escape(i.name)}</td><td>{i.quantity}</td><td>B/. {float(i.unit_price):.2f}</td>'
        f'<td>B/. {float(i.subtotal):.2f}</td><td>{float(i.tax_rate or 0)*100:.0f}%</td><td>B/. {float(i.tax_amount or 0):.2f}</td></tr>'
        for i in o.items
    )
    return f"""<!doctype html><html lang='es'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Comprobante {escape(o.order_number)}</title><style>body{{font-family:Arial;max-width:900px;margin:40px auto;padding:20px;color:#182019}}table{{width:100%;border-collapse:collapse}}th,td{{padding:9px;border-bottom:1px solid #ddd;text-align:left}}.totals{{margin-left:auto;max-width:330px}}.totals p{{display:flex;justify-content:space-between;gap:20px}}.total{{font-size:1.2rem;font-weight:bold}}@media(max-width:650px){{body{{margin:10px auto}}table{{font-size:.78rem}}th,td{{padding:6px}}}}</style></head><body><h1>Nativa</h1><h2>Comprobante de pedido</h2><p><strong>Pedido:</strong> {escape(o.order_number)}<br><strong>Cliente:</strong> {escape(o.customer_name)}<br><strong>Correo:</strong> {escape(o.email)}<br><strong>Entrega:</strong> {escape(o.shipping_address)}, {escape(o.district)}<br><strong>Pago:</strong> {escape(o.payment_method)} (simulado)</p><table><thead><tr><th>Producto</th><th>Cant.</th><th>Precio</th><th>Subtotal</th><th>ITBMS</th><th>Impuesto</th></tr></thead><tbody>{rows}</tbody></table><div class='totals'><p><span>Subtotal</span><strong>B/. {float(o.subtotal or 0):.2f}</strong></p><p><span>ITBMS</span><strong>B/. {float(o.tax_total or 0):.2f}</strong></p><p class='total'><span>Total</span><span>B/. {float(o.total):.2f}</span></p></div><p>Documento generado para fines académicos. No constituye comprobante fiscal. La clasificación tributaria es configurable por producto y debe validarse antes de un uso comercial real.</p></body></html>"""


# ---------- Admin ----------
@app.get('/api/admin/products', dependencies=[Depends(admin_guard)])
def admin_products(db: Session = Depends(get_db)):
    return [product_dict(p) for p in db.query(Product).options(joinedload(Product.category)).order_by(Product.id).all()]


@app.get('/api/admin/orders', dependencies=[Depends(admin_guard)])
def admin_orders(db: Session = Depends(get_db)):
    orders = db.query(Order).options(joinedload(Order.items)).order_by(Order.created_at.desc()).limit(200).all()
    return [order_dict(o) for o in orders]


@app.patch('/api/admin/orders/{order_number}/status', dependencies=[Depends(admin_guard)])
def admin_order_status(order_number: str, data: OrderStatusIn, db: Session = Depends(get_db)):
    allowed = {'confirmed','preparing','shipped','delivered','cancelled'}
    status = data.status.strip().lower()
    if status not in allowed:
        raise HTTPException(422, 'Estado de pedido no permitido.')
    o = db.query(Order).options(joinedload(Order.items)).filter(Order.order_number == order_number).first()
    if not o:
        raise HTTPException(404, 'Pedido no encontrado.')
    transitions = {'confirmed': {'preparing','cancelled'}, 'preparing': {'shipped','cancelled'}, 'shipped': {'delivered'}, 'delivered': set(), 'cancelled': set()}
    if status == o.status: return order_dict(o)
    if status not in transitions.get(o.status, set()):
        raise HTTPException(409, 'Transición de estado no permitida.')
    previous = o.status
    changed = db.execute(update(Order).where(Order.id == o.id, Order.status == previous).values(status=status).execution_options(synchronize_session=False)).rowcount
    if changed != 1:
        db.rollback(); raise HTTPException(409, 'El pedido cambió. Actualiza la página.')
    if status == 'cancelled':
        for item in o.items:
            db.execute(update(Product).where(Product.id == item.product_id).values(stock=Product.stock+item.quantity))
    db.commit(); db.refresh(o)
    return order_dict(o)


def slugify(s: str):
    import unicodedata, re
    s = ''.join(c for c in unicodedata.normalize('NFKD', s) if not unicodedata.combining(c)).lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


@app.post('/api/admin/products', dependencies=[Depends(admin_guard)])
def admin_create(data: ProductAdminIn, db: Session = Depends(get_db)):
    cat = db.query(Category).filter(Category.id == data.category_id).first()
    if not cat: raise HTTPException(422, 'Categoría inválida.')
    p = Product(sku=data.sku, name=data.name, slug=slugify(data.name) + '-' + str(uuid4())[:5], description=data.description,
                image_url=data.image_url, category_id=data.category_id, price=Decimal(str(data.price)), stock=data.stock, art_key=data.art_key,
                material=data.material, color=data.color, dimensions=data.dimensions, taxable=data.taxable,
                tax_rate=Decimal(str(data.tax_rate)), tax_category=data.tax_category)
    db.add(p)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409, 'El SKU ya existe.')
    db.refresh(p); return product_dict(db.query(Product).options(joinedload(Product.category)).filter(Product.id == p.id).first())


@app.put('/api/admin/products/{product_id}', dependencies=[Depends(admin_guard)])
def admin_update(product_id: int, data: ProductAdminIn, db: Session = Depends(get_db)):
    p = db.query(Product).filter(Product.id == product_id).first()
    if not p: raise HTTPException(404, 'Producto no encontrado.')
    if not db.query(Category).filter(Category.id == data.category_id).first(): raise HTTPException(422, 'Categoría inválida.')
    p.image_url=data.image_url
    p.sku=data.sku; p.name=data.name; p.description=data.description; p.category_id=data.category_id
    p.price=Decimal(str(data.price)); p.stock=data.stock; p.art_key=data.art_key; p.material=data.material
    p.color=data.color; p.dimensions=data.dimensions; p.taxable=data.taxable; p.tax_rate=Decimal(str(data.tax_rate)); p.tax_category=data.tax_category
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409, 'El SKU ya existe.')
    return product_dict(db.query(Product).options(joinedload(Product.category)).filter(Product.id == product_id).first())


@app.delete('/api/admin/products/{product_id}', dependencies=[Depends(admin_guard)])
def admin_delete(product_id: int, db: Session = Depends(get_db)):
    p = db.query(Product).filter(Product.id == product_id).first()
    if not p: raise HTTPException(404, 'Producto no encontrado.')
    p.is_active = False
    db.commit()
    return {'status': 'deactivated', 'product_id': p.id, 'is_active': False}


@app.patch('/api/admin/products/{product_id}/activate', dependencies=[Depends(admin_guard)])
def admin_activate(product_id: int, db: Session = Depends(get_db)):
    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(404, 'Producto no encontrado.')
    p.is_active = True
    db.commit()
    db.refresh(p)
    return {'status': 'activated', 'product_id': p.id, 'is_active': True}


# ---------- Frontend routes ----------
@app.get('/', include_in_schema=False)
def index(): return FileResponse(FRONTEND/'index.html')
@app.get('/producto.html', include_in_schema=False)
def product_page(): return FileResponse(FRONTEND/'producto.html')
@app.get('/checkout.html', include_in_schema=False)
def checkout_page(): return FileResponse(FRONTEND/'checkout.html')
@app.get('/pedido.html', include_in_schema=False)
def order_page(): return FileResponse(FRONTEND/'pedido.html')
@app.get('/admin.html', include_in_schema=False)
def admin_page(): return FileResponse(FRONTEND/'admin.html')
@app.get('/acceso.html', include_in_schema=False)
def access_page(): return FileResponse(FRONTEND/'acceso.html')
@app.get('/cuenta.html', include_in_schema=False)
def account_page(): return FileResponse(FRONTEND/'cuenta.html')

@app.get('/informacion.html', include_in_schema=False)
def information_page(): return FileResponse(FRONTEND/'informacion.html')

from .assistance import router as assistance_router
app.include_router(assistance_router)

@app.middleware('http')
async def response_headers(request, call_next):
    response = await call_next(request)
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'same-origin'
    response.headers['X-Frame-Options'] = 'DENY'
    if request.url.path.startswith('/api/'):
        response.headers['Cache-Control'] = 'no-store'
    return response
