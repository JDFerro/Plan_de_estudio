"""
PROYECTO: Tienda Online — migración de SQL (Postgres) a MongoDB
================================================================
Este script lee los datos que ya creaste en el proyecto 1
(base de datos "tienda" en PostgreSQL) y los reescribe como
documentos en MongoDB, tomando decisiones reales de modelado
NoSQL:

  - "products" SIGUE REFERENCIANDO a "categories" por category_id
    (no se embebe) -> así podemos practicar $lookup, el
    equivalente de JOIN en Mongo.

  - "orders" SÍ EMBEBE sus items (lo que en SQL era la tabla
    order_items) como un arreglo dentro del mismo documento
    -> porque un pedido y sus items casi siempre se leen juntos,
    tiene sentido guardarlos como una sola unidad.

Esta es la decisión más importante en el modelado de MongoDB:
¿EMBEBER (guardar todo junto) o REFERENCIAR (guardar solo el id
y unir después)? No hay una regla única — depende de cómo vas a
LEER los datos con más frecuencia.

Cómo ejecutarlo:
  1) Asegúrate de que el proyecto 1 (Postgres, base "tienda")
     ya esté creado y con datos (1_schema.sql + 2_seed.sql).
  2) Ten MongoDB corriendo en tu PC (mongod) o vía Docker:
         docker run -d -p 27017:27017 --name mongo-tienda mongo
  3) pip install pymongo psycopg2-binary
  4) python3 1_migrate_sql_to_mongo.py
"""

import psycopg2
from pymongo import MongoClient

# --- Conexión a Postgres (proyecto 1) ---
PG_DSN = "dbname=tienda user=postgres password=0612Ferro host=localhost port=5432"

# --- Conexión a MongoDB ---
MONGO_URI = "mongodb://localhost:27017"
MONGO_DB = "tienda_nosql"


def migrar():
    pg_conn = psycopg2.connect(PG_DSN)
    pg_cur = pg_conn.cursor()

    mongo = MongoClient(MONGO_URI)
    db = mongo[MONGO_DB]

    # Limpiar colecciones por si vuelves a correr el script
    for col in ("categories", "products", "customers", "orders"):
        db[col].drop()

    # 1) CATEGORIES -> se copian tal cual, son pocas y estables
    pg_cur.execute("SELECT id, name, description FROM categories")
    categories = [
        {"_id": r[0], "name": r[1], "description": r[2]} for r in pg_cur.fetchall()
    ]
    if categories:
        db.categories.insert_many(categories)

    # 2) PRODUCTS -> se mantiene category_id como REFERENCIA
    pg_cur.execute("SELECT id, name, price, stock, category_id FROM products")
    products = [
        {
            "_id": r[0],
            "name": r[1],
            "price": float(r[2]),
            "stock": r[3],
            "category_id": r[4],
        }
        for r in pg_cur.fetchall()
    ]
    if products:
        db.products.insert_many(products)

    # 3) CUSTOMERS -> se copian tal cual
    pg_cur.execute("SELECT id, name, email, created_at FROM customers")
    customers = [
        {"_id": r[0], "name": r[1], "email": r[2], "created_at": r[3]}
        for r in pg_cur.fetchall()
    ]
    if customers:
        db.customers.insert_many(customers)

    # 4) ORDERS -> aquí EMBEBEMOS los order_items como arreglo
    pg_cur.execute("SELECT id, customer_id, order_date, status FROM orders")
    orders_rows = pg_cur.fetchall()

    orders_docs = []
    for oid, customer_id, order_date, status in orders_rows:
        pg_cur.execute(
            "SELECT product_id, quantity, unit_price FROM order_items WHERE order_id = %s",
            (oid,),
        )
        items = [
            {"product_id": pid, "quantity": qty, "unit_price": float(price)}
            for pid, qty, price in pg_cur.fetchall()
        ]
        orders_docs.append(
            {
                "_id": oid,
                "customer_id": customer_id,
                "order_date": order_date,
                "status": status,
                "items": items,  # <- embebido, ya no es una colección aparte
            }
        )
    if orders_docs:
        db.orders.insert_many(orders_docs)

    pg_cur.close()
    pg_conn.close()

    print(f"Migración completa a la base '{MONGO_DB}':")
    print(f"  categories: {db.categories.count_documents({})}")
    print(f"  products:   {db.products.count_documents({})}")
    print(f"  customers:  {db.customers.count_documents({})}")
    print(f"  orders:     {db.orders.count_documents({})} (con items embebidos)")


if __name__ == "__main__":
    migrar()
