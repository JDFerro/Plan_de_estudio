
-- Limpieza (por si vuelves a ejecutar el script)
DROP TABLE IF EXISTS order_items CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS categories CASCADE;
DROP TABLE IF EXISTS customers CASCADE;

-- 1) CATEGORIES: catálogo de categorías de producto
CREATE TABLE categories (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(80) NOT NULL UNIQUE,
    description TEXT
);

-- 2) PRODUCTS: productos, cada uno pertenece a una categoría
CREATE TABLE products (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(120) NOT NULL,
    price       NUMERIC(10,2) NOT NULL CHECK (price >= 0),
    stock       INTEGER NOT NULL DEFAULT 0 CHECK (stock >= 0),
    category_id INTEGER NOT NULL REFERENCES categories(id)
);

-- 3) CUSTOMERS: clientes de la tienda
CREATE TABLE customers (
    id         SERIAL PRIMARY KEY,
    name       VARCHAR(120) NOT NULL,
    email      VARCHAR(150) NOT NULL UNIQUE,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- 4) ORDERS: pedidos realizados por un cliente
CREATE TABLE orders (
    id          SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    order_date  TIMESTAMP NOT NULL DEFAULT NOW(),
    status      VARCHAR(20) NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending','paid','shipped','cancelled'))
);

-- 5) ORDER_ITEMS: detalle de cada pedido (tabla puente N:M
--    entre orders y products, con datos propios como cantidad)
CREATE TABLE order_items (
    id         SERIAL PRIMARY KEY,
    order_id   INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(10,2) NOT NULL  -- precio al momento de la compra
);

-- ------------------------------------------------------------
-- ÍNDICES: aceleran los JOINs y filtros más comunes.
-- Sin estos índices, Postgres tendría que recorrer tablas
-- completas (Seq Scan) cada vez que unimos por estas columnas.
-- ------------------------------------------------------------
CREATE INDEX idx_products_category_id   ON products(category_id);
CREATE INDEX idx_orders_customer_id     ON orders(customer_id);
CREATE INDEX idx_order_items_order_id   ON order_items(order_id);
CREATE INDEX idx_order_items_product_id ON order_items(product_id);
