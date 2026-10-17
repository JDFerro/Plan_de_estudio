"""
PROYECTO: Tienda Online — API GraphQL (Strawberry)

Cómo ejecutarlo:
  1) pip install "strawberry-graphql[fastapi]" uvicorn
  2) uvicorn 3_graphql_api:app --reload --port 8001
  3) Abre http://127.0.0.1:8001/graphql -> GraphiQL (consola interactiva)
"""

from typing import Optional, List
import importlib.util
import os

import strawberry
from strawberry.fastapi import GraphQLRouter
from fastapi import FastAPI

# Importar el almacén de datos compartido (0_data_store.py)
_spec = importlib.util.spec_from_file_location(
    "data_store", os.path.join(os.path.dirname(__file__), "0_data_store.py")
)
data_store = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(data_store)


# ------------------------------------------------------------------
# SCHEMA — tipos de GraphQL (equivalentes a los modelos Pydantic de REST)
# ------------------------------------------------------------------
@strawberry.type
class Categoria:
    id: int
    nombre: str


@strawberry.type
class Producto:
    id: int
    nombre: str
    precio: float
    stock: int
    categoria_id: int

    @strawberry.field
    def categoria(self) -> Optional[Categoria]:
        """
        Este es un RESOLVER anidado: cuando el cliente pide el campo
        "categoria" dentro de un producto, GraphQL ejecuta esta función
        para resolverlo — así el cliente puede pedir productos y sus
        categorías en UNA sola consulta, sin un segundo viaje al server
        (algo que en REST requeriría dos llamadas, o un $lookup en Mongo).
        """
        for c in data_store.categorias:
            if c["id"] == self.categoria_id:
                return Categoria(**c)
        return None


# ------------------------------------------------------------------
# QUERY — operaciones de LECTURA
# ------------------------------------------------------------------
@strawberry.type
class Query:
    @strawberry.field
    def productos(self, categoria_id: Optional[int] = None) -> List[Producto]:
        """Resolver de la query 'productos'. Equivale a GET /api/v1/productos."""
        datos = data_store.productos
        if categoria_id is not None:
            datos = [p for p in datos if p["categoria_id"] == categoria_id]
        return [Producto(**p) for p in datos]

    @strawberry.field
    def producto(self, id: int) -> Optional[Producto]:
        """Resolver de la query 'producto'. Equivale a GET /api/v1/productos/{id}."""
        for p in data_store.productos:
            if p["id"] == id:
                return Producto(**p)
        return None

    @strawberry.field
    def categorias(self) -> List[Categoria]:
        """Resolver de la query 'categorias'. Equivale a GET /api/v1/categorias."""
        return [Categoria(**c) for c in data_store.categorias]


# ------------------------------------------------------------------
# MUTATION — operaciones de ESCRITURA
# ------------------------------------------------------------------
@strawberry.type
class Mutation:
    @strawberry.mutation
    def crear_producto(
        self, nombre: str, precio: float, stock: int, categoria_id: int
    ) -> Producto:
        """Resolver de la mutation 'crearProducto'. Equivale a POST /api/v1/productos."""
        existe_categoria = any(c["id"] == categoria_id for c in data_store.categorias)
        if not existe_categoria:
            raise ValueError("categoria_id no existe")

        nuevo = {
            "id": data_store.siguiente_id(),
            "nombre": nombre,
            "precio": precio,
            "stock": stock,
            "categoria_id": categoria_id,
        }
        data_store.productos.append(nuevo)
        return Producto(**nuevo)

    @strawberry.mutation
    def actualizar_stock(self, id: int, nuevo_stock: int) -> Optional[Producto]:
        """Resolver de la mutation 'actualizarStock'. Equivale a PUT /api/v1/productos/{id}."""
        for p in data_store.productos:
            if p["id"] == id:
                p["stock"] = nuevo_stock
                return Producto(**p)
        return None


schema = strawberry.Schema(query=Query, mutation=Mutation)

app = FastAPI(title="Tienda Online — GraphQL")
graphql_app = GraphQLRouter(schema)
app.include_router(graphql_app, prefix="/graphql")
