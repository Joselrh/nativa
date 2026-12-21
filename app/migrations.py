from sqlalchemy import inspect, text


def _columns(conn, table):
    insp = inspect(conn)
    if table not in insp.get_table_names():
        return set()
    return {c['name'] for c in insp.get_columns(table)}


def migrate_schema(engine):
    """Migraciones pequeñas para conservar la base SQLite usada en desarrollo.
    Para un despliegue final se recomienda usar Alembic.
    """
    with engine.begin() as conn:
        dialect = engine.dialect.name
        product_cols = _columns(conn, 'products')
        order_cols = _columns(conn, 'orders')
        item_cols = _columns(conn, 'order_items')
        user_cols = _columns(conn, 'users')

        statements = []
        if 'image_url' not in product_cols:
            statements.append("ALTER TABLE products ADD COLUMN image_url VARCHAR(1000) NULL")
        if 'guest_token_hash' not in order_cols:
            statements.append("ALTER TABLE orders ADD COLUMN guest_token_hash VARCHAR(64) NULL")
        if 'default_address' not in user_cols:
            statements.append("ALTER TABLE users ADD COLUMN default_address TEXT NULL")
        if 'default_district' not in user_cols:
            statements.append("ALTER TABLE users ADD COLUMN default_district VARCHAR(120) NULL")
        if 'role' not in user_cols:
            statements.append("ALTER TABLE users ADD COLUMN role VARCHAR(20) NOT NULL DEFAULT 'customer'")

        if 'taxable' not in product_cols:
            statements.append("ALTER TABLE products ADD COLUMN taxable BOOLEAN NOT NULL DEFAULT 1")
        if 'tax_rate' not in product_cols:
            statements.append("ALTER TABLE products ADD COLUMN tax_rate NUMERIC(5,4) NOT NULL DEFAULT 0.07")
        if 'tax_category' not in product_cols:
            statements.append("ALTER TABLE products ADD COLUMN tax_category VARCHAR(40) NOT NULL DEFAULT 'general_7'")

        if 'user_id' not in order_cols:
            statements.append("ALTER TABLE orders ADD COLUMN user_id INTEGER NULL")
        if 'subtotal' not in order_cols:
            statements.append("ALTER TABLE orders ADD COLUMN subtotal NUMERIC(10,2) NOT NULL DEFAULT 0")
        if 'tax_total' not in order_cols:
            statements.append("ALTER TABLE orders ADD COLUMN tax_total NUMERIC(10,2) NOT NULL DEFAULT 0")

        if 'tax_rate' not in item_cols:
            statements.append("ALTER TABLE order_items ADD COLUMN tax_rate NUMERIC(5,4) NOT NULL DEFAULT 0")
        if 'tax_amount' not in item_cols:
            statements.append("ALTER TABLE order_items ADD COLUMN tax_amount NUMERIC(10,2) NOT NULL DEFAULT 0")

        for sql in statements:
            conn.execute(text(sql))

        # Normaliza cuentas existentes: cualquier rol vacío o nulo queda como cliente.
        try:
            conn.execute(text("UPDATE users SET role = 'customer' WHERE role IS NULL OR TRIM(role) = ''"))
        except Exception:
            pass

        # Pedidos históricos de v4: subtotal=total y sin impuesto, para no alterar compras ya registradas.
        if order_cols or statements:
            try:
                conn.execute(text("UPDATE orders SET subtotal = total WHERE subtotal = 0 AND total > 0"))
            except Exception:
                pass
