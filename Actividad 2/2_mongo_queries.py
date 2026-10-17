"""
PROYECTO: Tienda Online — Consultas en MongoDB
================================================
Reescribe 6 de las 10 consultas SQL del proyecto 1 usando el
framework de agregación de MongoDB. Cada función indica a qué
consulta SQL equivale y qué "stage" de Mongo reemplaza al JOIN,
GROUP BY, etc. de SQL.

Ejecutar: python3 2_mongo_queries.py
(requiere que ya hayas corrido 1_migrate_sql_to_mongo.py)
"""

from pymongo import MongoClient

MONGO_URI = "mongodb://localhost:27017"
MONGO_DB = "tienda_nosql"


def query_1_productos_con_categoria(db):
    """
    Equivale a: SQL consulta 1 (INNER JOIN products + categories)
    En Mongo: $lookup es el equivalente directo de un JOIN, porque
    aquí SÍ dejamos category_id como referencia (no embebido).
    """
    pipeline = [
        {
            "$lookup": {
                "from": "categories",
                "localField": "category_id",
                "foreignField": "_id",
                "as": "categoria",
            }
        },
        {"$unwind": "$categoria"},  # $lookup devuelve un arreglo; lo "aplanamos"
        {"$project": {"_id": 0, "name": 1, "price": 1, "categoria": "$categoria.name"}},
        {"$sort": {"name": 1}},
    ]
    print("\n1) Productos con categoría ($lookup):")
    for doc in db.products.aggregate(pipeline):
        print(f"  {doc['name']:20s} ${doc['price']:>12,.2f}  {doc['categoria']}")


def query_2_clientes_con_o_sin_pedidos(db):
    """
    Equivale a: SQL consulta 2 (LEFT JOIN customers + orders)
    En Mongo, $lookup por sí solo YA se comporta como un LEFT JOIN:
    si un cliente no tiene pedidos, "pedidos" queda como arreglo
    vacío (no se pierde el documento del cliente, igual que en SQL).
    """
    pipeline = [
        {
            "$lookup": {
                "from": "orders",
                "localField": "_id",
                "foreignField": "customer_id",
                "as": "pedidos",
            }
        },
        {"$project": {"_id": 0, "name": 1, "num_pedidos": {"$size": "$pedidos"}}},
        {"$sort": {"name": 1}},
    ]
    print("\n2) Clientes con conteo de pedidos (LEFT JOIN-like):")
    for doc in db.customers.aggregate(pipeline):
        print(f"  {doc['name']:20s} pedidos: {doc['num_pedidos']}")


def query_3_detalle_pedidos_con_nombre_producto(db):
    """
    Equivale a: SQL consulta 3 (JOIN de 3 tablas: orders+customers+
    order_items+products)
    Aquí "items" ya viene embebido dentro de cada order (no hace
    falta unir con una tabla aparte para eso), pero SÍ necesitamos
    $lookup para traer el NOMBRE del producto, porque products
    sigue siendo una colección separada (referenciada).
    """
    pipeline = [
        {"$unwind": "$items"},  # una fila por cada item embebido
        {
            "$lookup": {
                "from": "products",
                "localField": "items.product_id",
                "foreignField": "_id",
                "as": "producto",
            }
        },
        {"$unwind": "$producto"},
        {
            "$project": {
                "_id": 0,
                "order_id": "$_id",
                "producto": "$producto.name",
                "quantity": "$items.quantity",
                "subtotal": {"$multiply": ["$items.quantity", "$items.unit_price"]},
            }
        },
        {"$sort": {"order_id": 1}},
    ]
    print("\n3) Detalle de pedidos con nombre de producto ($unwind + $lookup):")
    for doc in db.orders.aggregate(pipeline):
        print(f"  Pedido {doc['order_id']}: {doc['producto']:18s} x{doc['quantity']}  ${doc['subtotal']:,.2f}")


def query_4_total_gastado_por_cliente(db):
    """
    Equivale a: SQL consulta 4 (JOIN + SUM + GROUP BY)
    $group en Mongo es el equivalente de GROUP BY + funciones de
    agregación (SUM, AVG, COUNT...) de SQL.
    """
    pipeline = [
        {"$match": {"status": {"$in": ["paid", "shipped"]}}},
        {"$unwind": "$items"},
        {
            "$group": {
                "_id": "$customer_id",
                "total_gastado": {
                    "$sum": {"$multiply": ["$items.quantity", "$items.unit_price"]}
                },
            }
        },
        {
            "$lookup": {
                "from": "customers",
                "localField": "_id",
                "foreignField": "_id",
                "as": "cliente",
            }
        },
        {"$unwind": "$cliente"},
        {"$project": {"_id": 0, "cliente": "$cliente.name", "total_gastado": 1}},
        {"$sort": {"total_gastado": -1}},
    ]
    print("\n4) Total gastado por cliente ($group):")
    for doc in db.orders.aggregate(pipeline):
        print(f"  {doc['cliente']:20s} ${doc['total_gastado']:>12,.2f}")


def query_5_productos_sobre_precio_promedio(db):
    """
    Equivale a: SQL consulta 5 (subconsulta escalar: precio >
    promedio)
    MongoDB no tiene "subconsultas" como SQL. Lo más simple y
    legible es resolverlo en DOS pasos: 1) calculamos el promedio
    con una agregación, 2) lo usamos como filtro en la consulta
    siguiente. (También existe $facet para hacerlo en un solo
    pipeline, pero para este nivel dos pasos es más claro).
    """
    promedio = list(db.products.aggregate([
        {"$group": {"_id": None, "avg_price": {"$avg": "$price"}}}
    ]))[0]["avg_price"]

    print(f"\n5) Productos sobre el precio promedio (promedio=${promedio:,.2f}):")
    for doc in db.products.find({"price": {"$gt": promedio}}).sort("price", -1):
        print(f"  {doc['name']:20s} ${doc['price']:>12,.2f}")


def query_6_productos_nunca_vendidos(db):
    """
    Equivale a: SQL consulta 8 (NOT EXISTS: productos sin ventas)
    Estrategia: sacamos el set de product_id que SÍ aparecen en
    algún item de "orders", y luego buscamos productos cuyo _id
    NO esté en ese set ($nin).
    """
    vendidos = db.orders.aggregate([
        {"$unwind": "$items"},
        {"$group": {"_id": "$items.product_id"}},
    ])
    ids_vendidos = [d["_id"] for d in vendidos]

    print("\n6) Productos que nunca se han vendido ($nin):")
    for doc in db.products.find({"_id": {"$nin": ids_vendidos}}):
        print(f"  {doc['name']}")


if __name__ == "__main__":
    client = MongoClient(MONGO_URI)
    db = client[MONGO_DB]

    query_1_productos_con_categoria(db)
    query_2_clientes_con_o_sin_pedidos(db)
    query_3_detalle_pedidos_con_nombre_producto(db)
    query_4_total_gastado_por_cliente(db)
    query_5_productos_sobre_precio_promedio(db)
    query_6_productos_nunca_vendidos(db)
