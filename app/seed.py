from decimal import Decimal
from sqlalchemy.orm import Session
from .models import Category, Product

DEFAULT_PRODUCT_IMAGES = {
    'monstera-deliciosa': '/assets/products/monstera-deliciosa.webp',
    'sansevieria': '/assets/products/sansevieria.webp',
    'pothos': '/assets/products/pothos.webp',
    'terrario-selva-mini': '/assets/products/terrario-selva-mini.webp',
    'maceta-ceramica-arena': '/assets/products/maceta-ceramica-arena.webp',
    'kit-cuidado-basico': '/assets/products/kit-cuidado-basico.webp',
    'suculenta-jade': '/assets/products/suculenta-jade.webp',
    'tijera-de-poda': '/assets/products/tijera-de-poda.webp',
    'regadera-verde': '/assets/products/regadera-verde.webp',
}


def ensure_default_product_images(db: Session):
    """Asigna fotografías de catálogo por defecto cuando el producto no tiene imagen.

    Se aplica tanto en instalaciones nuevas como en bases de datos existentes,
    pero respeta cualquier imagen ya configurada manualmente desde el panel.
    """
    changed = False
    for product in db.query(Product).all():
        if (not product.image_url) and product.slug in DEFAULT_PRODUCT_IMAGES:
            product.image_url = DEFAULT_PRODUCT_IMAGES[product.slug]
            changed = True
    if changed:
        db.commit()


def seed(db: Session):
    if db.query(Category).count() == 0:
        cats = [
            ('Plantas de interior', 'interior', 'plant'),
            ('Suculentas', 'suculenta', 'succ'),
            ('Macetas', 'maceta', 'pot'),
            ('Herramientas', 'herramienta', 'tool'),
            ('Accesorios', 'accesorio', 'acc'),
            ('Terrarios', 'terrario', 'terr'),
            ('Kits y regalos', 'kit', 'gift'),
        ]
        for n, s, i in cats:
            db.add(Category(name=n, slug=s, icon_key=i))
        db.commit()
    if db.query(Product).count() == 0:
        cm = {c.slug: c for c in db.query(Category).all()}
        data = [
            ('NAT-PL-001', 'Monstera Deliciosa', 'monstera-deliciosa', 'Monstera de hojas amplias para espacios interiores con luz indirecta.', 18, 12, 'monstera', 'interior', 'Natural', 'Verde', 'Maceta 18 cm', 'Intermedio', 'Luz indirecta', False),
            ('NAT-PL-002', 'Sansevieria', 'sansevieria', 'Planta resistente y de bajo mantenimiento, ideal para interiores.', 15, 9, 'snake', 'interior', 'Natural', 'Verde', 'Maceta 16 cm', 'Principiante', 'Poca a media luz', False),
            ('NAT-PL-003', 'Pothos', 'pothos', 'Planta colgante adaptable, recomendada para principiantes.', 12, 14, 'pothos', 'interior', 'Natural', 'Verde', 'Maceta 14 cm', 'Principiante', 'Luz indirecta', False),
            ('NAT-TE-001', 'Terrario Selva Mini', 'terrario-selva-mini', 'Terrario decorativo compacto con composición vegetal de bajo mantenimiento.', 28, 5, 'terrarium', 'terrario', 'Vidrio', 'Transparente', '22 × 18 cm', 'Intermedio', 'Luz indirecta', True),
            ('NAT-MA-001', 'Maceta Cerámica Arena', 'maceta-ceramica-arena', 'Maceta de cerámica en tono arena con drenaje.', 16, 10, 'pot', 'maceta', 'Cerámica', 'Arena', '18 × 17 cm', None, None, True),
            ('NAT-KI-001', 'Kit de Cuidado Básico', 'kit-cuidado-basico', 'Kit con herramientas esenciales para el cuidado doméstico de plantas.', 25, 8, 'kit', 'kit', 'Mixto', 'Verde', 'Kit compacto', None, None, True),
            ('NAT-SU-001', 'Suculenta Jade', 'suculenta-jade', 'Suculenta compacta de cuidado sencillo para espacios luminosos.', 9, 18, 'succ', 'suculenta', 'Natural', 'Verde', 'Maceta 10 cm', 'Principiante', 'Mucha luz', False),
            ('NAT-HE-001', 'Tijera de Poda', 'tijera-de-poda', 'Tijera compacta para mantenimiento y poda ligera.', 11, 7, 'tool', 'herramienta', 'Acero y polímero', 'Verde', '18 cm', None, None, True),
            ('NAT-AC-001', 'Regadera Verde', 'regadera-verde', 'Regadera doméstica ligera con boquilla alargada.', 14, 6, 'water', 'accesorio', 'Polímero', 'Verde', '1.5 L', None, None, True),
        ]
        for sku, name, slug, desc, price, stock, art, cat, mat, col, dim, care, light, pet in data:
            db.add(Product(
                sku=sku,
                name=name,
                slug=slug,
                description=desc,
                price=Decimal(str(price)),
                stock=stock,
                art_key=art,
                category=cm[cat],
                image_url=DEFAULT_PRODUCT_IMAGES.get(slug),
                material=mat,
                color=col,
                dimensions=dim,
                care_level=care,
                light_requirement=light,
                pet_safe=pet,
                taxable=True,
                tax_rate=Decimal('0.07'),
                tax_category='general_7',
            ))
        db.commit()
    ensure_default_product_images(db)


# Productos de demostración con distinto grado de detalle. Sirven para mostrar cómo se comporta la asistencia
# cuando hay datos completos, escasos, ambiguos o agotados (la IA no debe inventar lo que no está en el catálogo).
DEMO_PRODUCTS = [
    # sku, nombre, slug, descripción, precio, stock, art_key, categoría, material, color, dimensiones, pet_safe
    ('NAT-KI-002', 'Kit de Regalo Verde', 'kit-regalo-verde', 'Kit de regalo con maceta de cerámica, sustrato y guía de cuidado impresa.', 32, 4, 'kit', 'kit', 'Mixto', 'Arena y verde', 'Caja 25 × 20 × 15 cm', True),
    ('NAT-AC-002', 'Sustrato Universal 5 L', 'sustrato-universal-5l', 'Sustrato para macetas.', 7, 20, 'kit', 'accesorio', None, None, '5 L', True),
    ('NAT-AC-003', 'Fertilizante Líquido', 'fertilizante-liquido', 'Fertilizante líquido para plantas de interior.', 10, 12, 'water', 'accesorio', None, None, '250 ml', True),
    ('NAT-MA-002', 'Maceta Colgante de Macramé', 'maceta-colgante-macrame', 'Maceta colgante de macramé.', 19, 6, 'pot', 'maceta', 'Algodón', None, '30 × 25 cm', True),
    ('NAT-HE-002', 'Pulverizador Manual', 'pulverizador-manual', 'Pulverizador de agua.', 6, 0, 'water', 'herramienta', None, None, None, True),
]


def ensure_demo_catalog(db: Session):
    """Agrega los productos de demostración que falten (idempotente; no toca los existentes)."""
    categories = {c.slug: c for c in db.query(Category).all()}
    if not categories:
        return
    existing = {sku for (sku,) in db.query(Product.sku).all()}
    added = False
    for sku, name, slug, desc, price, stock, art, cat, mat, col, dim, pet in DEMO_PRODUCTS:
        if sku in existing or cat not in categories:
            continue
        db.add(Product(
            sku=sku, name=name, slug=slug, description=desc, price=Decimal(str(price)), stock=stock,
            art_key=art, category=categories[cat], image_url=None, material=mat, color=col, dimensions=dim,
            care_level=None, light_requirement=None, pet_safe=pet, taxable=True, tax_rate=Decimal('0.07'),
            tax_category='general_7',
        ))
        added = True
    if added:
        db.commit()
