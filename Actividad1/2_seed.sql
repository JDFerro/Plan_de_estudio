

INSERT INTO categories (name, description) VALUES
('Electrónica', 'Dispositivos y gadgets'),
('Hogar', 'Artículos para el hogar'),
('Deportes', 'Equipo deportivo y ropa'),
('Libros', 'Libros físicos y digitales');

INSERT INTO products (name, price, stock, category_id) VALUES
('Laptop 14"',        3200000, 12, 1),
('Audífonos BT',        180000, 40, 1),
('Mouse inalámbrico',    65000, 60, 1),
('Cafetera',            250000, 15, 2),
('Set de sábanas',       90000, 25, 2),
('Balón de fútbol',      80000, 30, 3),
('Tenis running',       320000, 20, 3),
('Novela histórica',     55000, 50, 4),
('Libro de SQL',         70000, 35, 4),
('Smartwatch',          650000,  8, 1);

INSERT INTO customers (name, email) VALUES
('Juan Ferro',     'juan.ferro@example.com'),
('María López',    'maria.lopez@example.com'),
('Carlos Restrepo','carlos.restrepo@example.com'),
('Ana Gómez',      'ana.gomez@example.com'),
('Pedro Ríos',     'pedro.rios@example.com');
-- Nota: Pedro Ríos no tiene pedidos (útil para probar LEFT JOIN)

INSERT INTO orders (customer_id, order_date, status) VALUES
(1, NOW() - INTERVAL '10 days', 'paid'),
(1, NOW() - INTERVAL '2 days',  'pending'),
(2, NOW() - INTERVAL '5 days',  'shipped'),
(3, NOW() - INTERVAL '1 days',  'paid'),
(4, NOW() - INTERVAL '20 days', 'cancelled'),
(2, NOW() - INTERVAL '15 days', 'paid');

INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES
(1, 1, 1, 3200000),  -- Juan: 1 Laptop
(1, 2, 1,  180000),  -- Juan: 1 Audífonos
(2, 3, 2,   65000),  -- Juan: 2 Mouse
(3, 4, 1,  250000),  -- María: 1 Cafetera
(3, 5, 2,   90000),  -- María: 2 Set sábanas
(4, 6, 3,   80000),  -- Carlos: 3 Balones
(4, 7, 1,  320000),  -- Carlos: 1 Tenis
(5, 8, 1,   55000),  -- Ana: 1 Novela (pedido cancelado)
(6, 9, 4,   70000),  -- María: 4 Libros de SQL
(6, 2, 1,  180000);  -- María: 1 Audífonos
