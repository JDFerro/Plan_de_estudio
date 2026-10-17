# Proyecto: Tienda Online — NoSQL desde cero (MongoDB + Redis)

Este proyecto cubre el punto 2 de tu plan: **"Iniciar desde cero: bases de
datos NoSQL (MongoDB y Redis)"**, siguiendo directamente al proyecto SQL
anterior. La lógica de cada script la validé (con MongoDB simulado vía
`mongomock` y con Redis real, instalado y corriendo) antes de
entregártela — en tu PC, con MongoDB real, correrá igual.

## Tu KPI en este punto

- [x] Migrar el modelo SQL a MongoDB → `1_migrate_sql_to_mongo.py`
- [x] Comparar consultas SQL vs MongoDB → `2_mongo_queries.py`
- [x] Capa de cache con Redis en un endpoint de una API propia → `3_redis_cache_api.py`

---

## 0. Antes de empezar: instala MongoDB y Redis

Como es la primera vez que usas estas herramientas, aquí tienes dos
caminos. Elige el que te sea más simple:

### Opción A — Docker (más rápido si ya tienes Docker Desktop)
```bash
docker run -d -p 27017:27017 --name mongo-tienda mongo
docker run -d -p 6379:6379   --name redis-tienda redis
```

### Opción B — Instalación nativa
- **MongoDB Community Server:** descarga desde mongodb.com/try/download/community
  (incluye MongoDB Compass, una interfaz visual parecida a pgAdmin).
- **Redis:** en Windows, la forma más simple es usar WSL (`sudo apt install
  redis-server`) o Memurai (versión para Windows). En Mac: `brew install redis`.

No necesitas dominarlas a fondo todavía — solo que estén corriendo en el
puerto por defecto (Mongo: 27017, Redis: 6379).

---

## 1. Conceptos clave (léelos antes de tocar código)

### ¿Qué es una base de datos documental?
En SQL, los datos viven en **tablas** con filas y columnas fijas. En
MongoDB, los datos viven en **documentos** (parecidos a un JSON) dentro
de **colecciones**. No hay un esquema fijo obligatorio: cada documento
puede tener campos distintos si hace falta.

```json
// Un documento de "products" se ve así:
{ "_id": 1, "name": "Laptop 14\"", "price": 3200000, "category_id": 1 }
```

### La decisión más importante: EMBEBER vs REFERENCIAR
- **Embeber** = meter los datos relacionados DENTRO del mismo documento
  (como hicimos con `items` dentro de `orders`). Ideal cuando esos datos
  casi siempre se leen juntos y no crecen sin límite.
- **Referenciar** = guardar solo el `id` y consultar la otra colección
  aparte con `$lookup` (como hicimos con `products.category_id`). Ideal
  cuando los datos se comparten entre muchos documentos o cambian mucho.

No es una regla matemática — es una decisión de diseño basada en **cómo
vas a leer los datos**, no en cómo se ven "normalizados" en teoría.

### SQL vs MongoDB — tabla mental
| SQL | MongoDB |
|---|---|
| Tabla | Colección |
| Fila | Documento |
| JOIN | `$lookup` |
| GROUP BY | `$group` |
| WHERE | `$match` |
| Subconsulta | dos pasos, o `$lookup` |
| Tabla puente (order_items) | Arreglo embebido |

### ¿Cuándo usar SQL y cuándo NoSQL?
- **SQL** cuando los datos son muy relacionales, necesitas transacciones
  estrictas (ACID) entre varias tablas, y el esquema es estable.
- **NoSQL (MongoDB)** cuando el esquema cambia seguido, necesitas
  escalar horizontalmente con muchísimos datos, o tus datos ya son
  naturalmente "documentos" (un perfil de usuario con configuraciones
  anidadas, por ejemplo).
- En la práctica: **muchos sistemas reales usan ambas** — SQL para lo
  transaccional (pagos, inventario) y NoSQL para lo que necesita
  flexibilidad o velocidad de lectura (catálogos, cache, logs).

### ¿Qué es Redis y qué es "cache-aside"?
Redis guarda datos en **memoria RAM** (no en disco), por eso es
extremadamente rápido — ideal para guardar temporalmente resultados que
son costosos de calcular. El patrón que implementamos, **cache-aside**,
funciona así:

1. Preguntas primero al cache (Redis). ¿Está el dato? → lo devuelves
   directo (rapidísimo).
2. ¿No está? → lo calculas en la base de datos real (Mongo), lo guardas
   en Redis con un **TTL** (tiempo de vida, ej. 30 segundos), y lo
   devuelves.
3. Cuando el TTL expira, Redis borra el dato solo — así nunca sirves
   información demasiado vieja sin darte cuenta.

---

## 2. Cómo ejecutarlo

```bash
# 1) Asegúrate de tener MongoDB y Redis corriendo (ver sección 0)

# 2) Instala las librerías de Python
pip install pymongo psycopg2-binary redis flask

# 3) Migra los datos de Postgres (proyecto 1) a MongoDB
python3 1_migrate_sql_to_mongo.py

# 4) Corre las 6 consultas comparativas
python3 2_mongo_queries.py

# 5) Levanta la API con cache en Redis
python3 3_redis_cache_api.py
# y en el navegador (o con curl) visita varias veces seguidas:
#   http://localhost:5000/api/ranking-clientes
```

En el paso 5, fíjate en el JSON de respuesta:
- La **primera vez**, `"fuente": "MongoDB (cache MISS)"` y un
  `tiempo_ms` más alto.
- Las siguientes veces (dentro de 30 segundos), `"fuente": "cache
  (Redis)"` y un `tiempo_ms` mucho más bajo.
- Después de 30 segundos sin pedirlo, vuelve a ser un MISS.

---

## 3. Cómo explicarlo en tu sesión

### Guion sugerido
1. **Contexto:** *"Este punto era desde cero para mí, así que empecé
   migrando el mismo modelo del ejercicio de SQL a MongoDB, para
   comparar ambos mundos con datos que ya conocía."*
2. **Muestra la migración:** abre `1_migrate_sql_to_mongo.py` y explica
   en una frase la decisión de diseño: *"Decidí embeber los items del
   pedido dentro del pedido mismo, porque siempre se leen juntos; pero
   dejé el producto como referencia, porque un producto puede estar en
   muchos pedidos distintos."*
3. **Corre 2-3 consultas de `2_mongo_queries.py` en vivo** — recomiendo
   la 1 (`$lookup`, para que se vea el paralelo directo con JOIN) y la
   6 (`$nin`, el equivalente a NOT EXISTS).
4. **Muestra el cache:** llama al endpoint dos veces seguidas y señala
   el campo `tiempo_ms` y `fuente` cambiando de Mongo a Redis. Explica
   en una frase el TTL: *"Configuré que el cache expire a los 30
   segundos, para no servir datos desactualizados por mucho tiempo."*
5. **Cierre:** *"Con esto entiendo cuándo me conviene un modelo
   documental sobre uno relacional, y cómo usar cache para no golpear
   la base de datos en cada petición."*

---

## 4. Estructura de archivos entregados

```
proyecto-nosql-mongo-redis/
├── 1_migrate_sql_to_mongo.py   -- Migra Postgres -> MongoDB (embeber vs referenciar)
├── 2_mongo_queries.py           -- 6 consultas de agregación, comparadas con SQL
├── 3_redis_cache_api.py         -- API Flask con cache-aside en Redis (TTL 30s)
└── GUIA.md                       -- Este documento
```
