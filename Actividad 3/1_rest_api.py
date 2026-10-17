"""
PROYECTO: Tienda Online — API REST (FastAPI) con versionado, paginación
y documentación automática OpenAPI/Swagger

Cómo ejecutarlo:
  1) pip install fastapi uvicorn
  2) uvicorn 1_rest_api:app --reload
  3) Abre en el navegador:
       - http://127.0.0.1:8000/docs       -> Swagger UI (interactivo)
       - http://127.0.0.1:8000/redoc      -> ReDoc (documentación alterna)
       - http://127.0.0.1:8000/openapi.json -> el documento OpenAPI "crudo"

"""

from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

import importlib.util
import os

# Importar el almacén de datos compartido (0_data_store.py)
_spec = importlib.util.spec_from_file_location(
    "data_store", os.path.join(os.path.dirname(__file__), "0_data_store.py")
)
data_store = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(data_store)


app = FastAPI(
    title="Tienda Online API",
    description="API REST de ejemplo para practicar diseño de recursos, "
                 "versionado, paginación y documentación OpenAPI/Swagger.",
    version="1.0.0",
)


# MODELOS (Pydantic) — definen la "forma" de los datos. FastAPI los
# traduce automáticamente a los schemas que ves en Swagger UI.

class Producto(BaseModel):
    id: int
    nombre: str
    precio: float
    stock: int
    categoria_id: int


class ProductoCrear(BaseModel):
    nombre: str = Field(..., min_length=1, examples=["Teclado mecánico"])
    precio: float = Field(..., gt=0, examples=[150000])
    stock: int = Field(..., ge=0, examples=[10])
    categoria_id: int = Field(..., examples=[1])


class ProductoActualizar(BaseModel):
    nombre: Optional[str] = None
    precio: Optional[float] = Field(None, gt=0)
    stock: Optional[int] = Field(None, ge=0)
    categoria_id: Optional[int] = None


class Categoria(BaseModel):
    id: int
    nombre: str


class PaginaProductos(BaseModel):
    total: int
    pagina: int
    por_pagina: int
    total_paginas: int
    resultados: list[Producto]


 
# RECURSO: /api/v1/categorias
@app.get("/api/v1/categorias", response_model=list[Categoria], tags=["Categorías"])
def listar_categorias():
    """Lista todas las categorías disponibles."""
    return data_store.categorias


# RECURSO: /api/v1/productos  (versionado con el prefijo /v1)
@app.get("/api/v1/productos", response_model=PaginaProductos, tags=["Productos"])
def listar_productos(
    pagina: int = Query(1, ge=1, description="Número de página (empieza en 1)"),
    por_pagina: int = Query(5, ge=1, le=50, description="Resultados por página"),
    categoria_id: Optional[int] = Query(None, description="Filtra por categoría"),
):
    """
    Lista productos con PAGINACIÓN y un filtro opcional por categoría.

    La paginación evita devolver miles de productos en una sola respuesta:
    el cliente pide "página 2 de 5 resultados" en vez de "todo de una vez".
    """
    datos = data_store.productos
    if categoria_id is not None:
        datos = [p for p in datos if p["categoria_id"] == categoria_id]

    total = len(datos)
    total_paginas = max(1, (total + por_pagina - 1) // por_pagina)
    inicio = (pagina - 1) * por_pagina
    fin = inicio + por_pagina

    return PaginaProductos(
        total=total,
        pagina=pagina,
        por_pagina=por_pagina,
        total_paginas=total_paginas,
        resultados=datos[inicio:fin],
    )


@app.get("/api/v1/productos/{producto_id}", response_model=Producto, tags=["Productos"])
def obtener_producto(producto_id: int):
    """Obtiene UN producto por su id. 404 si no existe."""
    for p in data_store.productos:
        if p["id"] == producto_id:
            return p
    raise HTTPException(status_code=404, detail="Producto no encontrado")


@app.post("/api/v1/productos", response_model=Producto, status_code=201, tags=["Productos"])
def crear_producto(nuevo: ProductoCrear):
    """Crea un producto nuevo. Devuelve 201 Created con el recurso creado."""
    existe_categoria = any(c["id"] == nuevo.categoria_id for c in data_store.categorias)
    if not existe_categoria:
        raise HTTPException(status_code=400, detail="categoria_id no existe")

    producto = {"id": data_store.siguiente_id(), **nuevo.model_dump()}
    data_store.productos.append(producto)
    return producto


@app.put("/api/v1/productos/{producto_id}", response_model=Producto, tags=["Productos"])
def actualizar_producto(producto_id: int, cambios: ProductoActualizar):
    """Actualiza parcialmente un producto existente."""
    for p in data_store.productos:
        if p["id"] == producto_id:
            datos_nuevos = cambios.model_dump(exclude_unset=True)
            p.update(datos_nuevos)
            return p
    raise HTTPException(status_code=404, detail="Producto no encontrado")


@app.delete("/api/v1/productos/{producto_id}", status_code=204, tags=["Productos"])
def eliminar_producto(producto_id: int):
    """Elimina un producto. Devuelve 204 No Content si tuvo éxito."""
    for i, p in enumerate(data_store.productos):
        if p["id"] == producto_id:
            data_store.productos.pop(i)
            return
    raise HTTPException(status_code=404, detail="Producto no encontrado")
