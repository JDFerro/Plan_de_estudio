# Proyecto: Tienda Online — Refuerzo de SQL (modelado, consultas y ORM)

Este proyecto cubre el punto 1 de tu plan de estudio: **"Reforzar y recordar
bases de datos SQL: modelado, consultas avanzadas y ORMs"**, y está probado
de punta a punta (yo mismo lo ejecuté en una instancia de PostgreSQL 16
antes de entregártelo — todos los archivos corren sin errores).

## Qué vas a entregar / demostrar (tu KPI)

- [x] Modelo con 5 tablas relacionadas → `categories`, `products`, `customers`, `orders`, `order_items`
- [x] 10 consultas con JOIN/subconsultas sin errores → `3_queries.sql`
- [x] Plan de ejecución (EXPLAIN) de 3 queries explicado → al final de `3_queries.sql` + sección de abajo
- [x] Las mismas consultas reescritas con un ORM → `4_orm_sqlalchemy.py`

---

## 1. Cómo ejecutarlo en tu PC

### Requisitos
- PostgreSQL instalado (ya lo tienes) y el servicio corriendo.
- Python 3 y pip.

### Pasos

```bash
# 1) Crea la base de datos
createdb tienda

# 2) Crea las tablas
psql -d tienda -f 1_schema.sql

# 3) Inserta los datos de ejemplo
psql -d tienda -f 2_seed.sql

# 4) Corre las 10 consultas + los 3 EXPLAIN ANALYZE
psql -d tienda -f 3_queries.sql

# 5) Instala las librerías de Python para el ORM
pip install sqlalchemy psycopg2-binary

# 6) Corre el script de ORM (ajusta usuario/clave dentro del archivo si
#    tu Postgres local no usa "postgres/postgres")
python3 4_orm_sqlalchemy.py
```

Si prefieres ir consulta por consulta en vez de correr todo el archivo,
abre `psql -d tienda` y pega cada SELECT de `3_queries.sql` uno a la vez.

---

## 2. Cómo explicarlo (guion para tu sustentación)

### a) Modelado relacional
Explica el esquema como una historia: *"Un cliente hace pedidos; cada
pedido tiene varios productos (por eso existe `order_items`, que es la
tabla puente); y cada producto pertenece a una categoría."*

Puntos clave para mencionar:
- **Clave primaria (PK):** identifica de forma única cada fila (`id`).
- **Clave foránea (FK):** conecta una tabla con otra (`orders.customer_id`
  apunta a `customers.id`). Así se evita duplicar datos del cliente en
  cada pedido — esto es **normalización**.
- **`order_items` como tabla puente:** un pedido puede tener muchos
  productos y un producto puede estar en muchos pedidos (relación N:M);
  eso se modela con una tabla intermedia.

### b) Tipos de JOIN usados
- **INNER JOIN** (consulta 1, 3, 4, 10): solo trae filas que coinciden en
  ambas tablas.
- **LEFT JOIN** (consulta 2): trae TODAS las filas de la tabla izquierda,
  aunque no tengan coincidencia (por eso Pedro Ríos aparece con `NULL`
  aunque no tenga pedidos — útil para detectar clientes inactivos).

### c) Subconsultas
- **Escalar en WHERE** (consulta 5): la subconsulta devuelve un solo
  valor (el promedio) y se compara contra cada fila.
- **EXISTS / NOT EXISTS** (consultas 6 y 8): preguntan "¿existe al menos
  una fila que cumpla esto?" sin traer los datos — son más eficientes
  que `IN` cuando hay NULLs de por medio.
- **Tabla derivada en FROM** (consulta 7): tratas el resultado de una
  consulta como si fuera una tabla más, para agregarlo después.
- **Correlacionada** (consulta 9): la subconsulta usa una columna de la
  consulta externa (`o2.customer_id = cu.id`), por lo que se ejecuta una
  vez por cada fila externa.

### d) Índices y EXPLAIN ANALYZE
Explica que un índice es como el índice de un libro: en vez de leer
página por página (**Seq Scan**), Postgres salta directo a lo que busca
(**Index Scan**). Con esta base de datos tan pequeña (10-14 filas por
tabla), Postgres a veces elige Seq Scan de todas formas porque es más
rápido que usar el índice — **eso es correcto y esperado**: el
optimizador decide según el tamaño real de los datos, no por dogma.

Para el EXPLAIN #1 (consulta 4), señala en el plan:
- `Hash Join` — cómo combina las tablas.
- `cost=59.61..59.96` — estimado de costo (arranque..total).
- `actual time=0.038..0.043` — tiempo real en milisegundos.
- `rows=8` vs `rows=3` — cuántas filas esperaba el planificador vs.
  cuántas hubo realmente.

Para el EXPLAIN #3 (consulta 8, NOT EXISTS), señala el `Hash Right Anti
Join`: así es como Postgres ejecuta un NOT EXISTS por debajo — busca las
filas de `products` que **no** tienen coincidencia en `order_items`.

### e) ORM (SQLAlchemy)
Explica el trade-off con tus propias palabras:
- **Ventaja:** escribes Python, no strings de SQL; los modelos son
  reutilizables y el código es más fácil de mantener y de testear.
- **Desventaja:** para consultas muy complejas (varias subconsultas
  anidadas) el SQL puro sigue siendo más claro y a veces más rápido de
  optimizar a mano.
- Muestra que las 3 consultas reescritas (`4_orm_sqlalchemy.py`) dan
  **exactamente los mismos resultados** que el SQL puro — eso demuestra
  que entiendes que el ORM al final genera el mismo tipo de SQL por
  debajo.

---

## 3. Estructura de archivos entregados

```
proyecto-sql-ecommerce/
├── 1_schema.sql            -- Crea las 5 tablas + índices
├── 2_seed.sql               -- Datos de ejemplo
├── 3_queries.sql             -- 10 consultas + 3 EXPLAIN ANALYZE
├── 4_orm_sqlalchemy.py     -- Modelos ORM + 3 consultas reescritas
└── GUIA.md                   -- Este documento
```
