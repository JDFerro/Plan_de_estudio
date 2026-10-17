"""
PROYECTO: Tienda Online — capa de cache con Redis (API propia)
================================================================
Expone un endpoint que calcula el "ranking de clientes por total
gastado" (la misma consulta 4 de 2_mongo_queries.py) y lo cachea
en Redis con el patrón CACHE-ASIDE:

  1) Al pedir el endpoint, primero pregunta a Redis si ya existe
     el resultado (cache HIT -> responde inmediato, sin tocar Mongo).
  2) Si no existe (cache MISS), corre la agregación en MongoDB
     (la parte "lenta"), guarda el resultado en Redis con un TTL
     (tiempo de vida) de 30 segundos, y responde.
  3) Pasados los 30 segundos, Redis descarta el dato solo (expira)
     y la próxima petición vuelve a ser un MISS.

Cómo ejecutarlo:
  1) MongoDB y Redis corriendo en tu PC (o Docker):
       docker run -d -p 27017:27017 --name mongo-tienda mongo
       docker run -d -p 6379:6379   --name redis-tienda redis
  2) pip install flask pymongo redis
  3) python3 3_redis_cache_api.py
  4) Abre http://localhost:5000/api/ranking-clientes varias veces
     seguidas y compara el campo "tiempo_ms" y "fuente" entre la
     primera llamada (mongo) y las siguientes (cache).
"""

import json
import time

from flask import Flask, jsonify
from pymongo import MongoClient
import redis

app = Flask(__name__)

mongo = MongoClient("mongodb://localhost:27017")
db = mongo["tienda_nosql"]

cache = redis.Redis(host="localhost", port=6379, db=0, decode_responses=True)

CACHE_KEY = "ranking_clientes"
CACHE_TTL_SEGUNDOS = 30


def calcular_ranking_desde_mongo():
    """Esta es la parte 'costosa': la misma agregación de la
    consulta 4 (total gastado por cliente), directo a MongoDB."""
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
    return list(db.orders.aggregate(pipeline))


@app.route("/api/ranking-clientes")
def ranking_clientes():
    inicio = time.perf_counter()

    cacheado = cache.get(CACHE_KEY)
    if cacheado is not None:
        datos = json.loads(cacheado)
        fuente = "cache (Redis)"
    else:
        datos = calcular_ranking_desde_mongo()
        # guarda en Redis como JSON, con expiración automática
        cache.set(CACHE_KEY, json.dumps(datos), ex=CACHE_TTL_SEGUNDOS)
        fuente = "MongoDB (cache MISS)"

    tiempo_ms = round((time.perf_counter() - inicio) * 1000, 2)
    return jsonify(
        {
            "fuente": fuente,
            "tiempo_ms": tiempo_ms,
            "ttl_cache_segundos": CACHE_TTL_SEGUNDOS,
            "ranking": datos,
        }
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
