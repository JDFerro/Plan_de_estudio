

-- 1) INNER JOIN simple: productos con el nombre de su categoría
SELECT p.name AS producto, p.price, c.name AS categoria
FROM products p
INNER JOIN categories c ON c.id = p.category_id
ORDER BY p.name;

-- 2) LEFT JOIN: TODOS los clientes, tengan o no pedidos
--    (Pedro Ríos debe aparecer con NULL en order_id)
SELECT cu.name AS cliente, o.id AS order_id, o.status
FROM customers cu
LEFT JOIN orders o ON o.customer_id = cu.id
ORDER BY cu.name;

-- 3) JOIN de 3 tablas: detalle de cada pedido con nombre de producto
SELECT o.id AS order_id, cu.name AS cliente, pr.name AS producto,
       oi.quantity, oi.unit_price,
       (oi.quantity * oi.unit_price) AS subtotal
FROM orders o
JOIN customers cu ON cu.id = o.customer_id
JOIN order_items oi ON oi.order_id = o.id
JOIN products pr ON pr.id = oi.product_id
ORDER BY o.id;

-- 4) JOIN + agregación: total gastado por cada cliente
--    (solo pedidos pagados o enviados)
SELECT cu.name AS cliente,
       SUM(oi.quantity * oi.unit_price) AS total_gastado
FROM customers cu
JOIN orders o ON o.customer_id = cu.id
JOIN order_items oi ON oi.order_id = o.id
WHERE o.status IN ('paid', 'shipped')
GROUP BY cu.name
ORDER BY total_gastado DESC;

-- 5) Subconsulta en WHERE: productos más caros que el precio promedio
SELECT name, price
FROM products
WHERE price > (SELECT AVG(price) FROM products)
ORDER BY price DESC;

-- 6) Subconsulta con EXISTS: clientes que SÍ tienen al menos un pedido pagado
SELECT cu.name
FROM customers cu
WHERE EXISTS (
    SELECT 1 FROM orders o
    WHERE o.customer_id = cu.id AND o.status = 'paid'
);

-- 7) Subconsulta en FROM (tabla derivada): ingresos totales por categoría
SELECT categoria, SUM(subtotal) AS ingresos
FROM (
    SELECT c.name AS categoria, oi.quantity * oi.unit_price AS subtotal
    FROM order_items oi
    JOIN products p ON p.id = oi.product_id
    JOIN categories c ON c.id = p.category_id
    JOIN orders o ON o.id = oi.order_id
    WHERE o.status <> 'cancelled'
) ventas
GROUP BY categoria
ORDER BY ingresos DESC;

-- 8) Subconsulta con NOT EXISTS: productos que NUNCA se han vendido
SELECT p.name
FROM products p
WHERE NOT EXISTS (
    SELECT 1 FROM order_items oi WHERE oi.product_id = p.id
);

-- 9) Subconsulta correlacionada: el pedido más reciente de cada cliente
SELECT cu.name AS cliente, o.id AS order_id, o.order_date
FROM customers cu
JOIN orders o ON o.customer_id = cu.id
WHERE o.order_date = (
    SELECT MAX(o2.order_date)
    FROM orders o2
    WHERE o2.customer_id = cu.id
);

-- 10) JOIN + HAVING: clientes cuyo valor promedio de pedido supera 200.000
SELECT cu.name AS cliente,
       AVG(oi.quantity * oi.unit_price) AS valor_promedio_item
FROM customers cu
JOIN orders o ON o.customer_id = cu.id
JOIN order_items oi ON oi.order_id = o.id
GROUP BY cu.name
HAVING AVG(oi.quantity * oi.unit_price) > 200000
ORDER BY valor_promedio_item DESC;


-- ============================================================
-- 3 EXPLAIN ANALYZE: cómo leer el plan de ejecución
-- ============================================================
-- Ejecuta cada uno y fíjate en:
--  · Seq Scan  -> recorre TODA la tabla (malo si la tabla crece)
--  · Index Scan / Index Only Scan -> usa un índice (rápido)
--  · cost=X..Y -> estimado de "trabajo" (arranque..total)
--  · actual time=X..Y -> tiempo real en milisegundos
--  · rows=N -> filas que el planificador esperaba vs. las reales

-- EXPLAIN #1: sobre la consulta 4 (JOIN + agregación).
-- Debería usar los índices idx_orders_customer_id e
-- idx_order_items_order_id que creamos en el schema.
EXPLAIN ANALYZE
SELECT cu.name AS cliente,
       SUM(oi.quantity * oi.unit_price) AS total_gastado
FROM customers cu
JOIN orders o ON o.customer_id = cu.id
JOIN order_items oi ON oi.order_id = o.id
WHERE o.status IN ('paid', 'shipped')
GROUP BY cu.name;

-- EXPLAIN #2: sobre la consulta 5 (subconsulta escalar en WHERE).
-- Con pocas filas Postgres probablemente haga Seq Scan de todas
-- formas (la tabla es muy pequeña) — es normal y esperado; el
-- optimizador solo usa índices cuando realmente conviene.
EXPLAIN ANALYZE
SELECT name, price
FROM products
WHERE price > (SELECT AVG(price) FROM products);

-- EXPLAIN #3: sobre la consulta 8 (NOT EXISTS).
-- Compara mentalmente qué pasaría con NOT IN en vez de NOT EXISTS:
-- con NULLs en la subconsulta, NOT IN puede devolver resultados
-- incorrectos; NOT EXISTS es la forma segura y suele planearse
-- como un "Anti Join".
EXPLAIN ANALYZE
SELECT p.name
FROM products p
WHERE NOT EXISTS (
    SELECT 1 FROM order_items oi WHERE oi.product_id = p.id
);
