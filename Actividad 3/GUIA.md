# Proyecto: Tienda Online — APIs REST, OpenAPI/Swagger y GraphQL

Cubre el punto **"Iniciar desde cero: APIs REST, documentación (OpenAPI)
y GraphQL"**. Probé cada pieza (REST y GraphQL) con pruebas automatizadas
antes de entregártela — ambas funcionan end-to-end.

## Tu KPI en este punto

- [x] Documentar con OpenAPI/Swagger una API existente (mínimo 5 endpoints) → `1_rest_api.py` tiene 6
- [x] Implementar y probar 1 query y 1 mutation en GraphQL → `3_graphql_api.py` tiene 3 queries y 2 mutations

---

## 0. Instala las librerías

```bash
pip install fastapi uvicorn "strawberry-graphql[fastapi]"
```

---

## 1. Conceptos clave (antes de tocar código)

### Diseño de recursos REST
Un "recurso" es un sustantivo (`/productos`), no un verbo (`/obtenerProductos`
está mal en REST). Las acciones las da el **método HTTP**:

| Método | Acción | Ejemplo en el proyecto |
|---|---|---|
| GET | Leer | `GET /api/v1/productos` |
| POST | Crear | `POST /api/v1/productos` |
| PUT | Actualizar | `PUT /api/v1/productos/5` |
| DELETE | Eliminar | `DELETE /api/v1/productos/5` |

### Versionado
El prefijo `/api/v1/...` dice: "esta es la versión 1 del contrato". Si
mañana cambias la forma de la respuesta de forma incompatible, publicas
`/api/v2/...` en vez de romper a los clientes que ya usan v1.

### Paginación
En vez de devolver 10.000 productos de una, el cliente pide
`?pagina=1&por_pagina=20`. La respuesta incluye metadatos (`total`,
`total_paginas`) para que el cliente sepa cuántas páginas más hay.

### OpenAPI vs Swagger — ¿son lo mismo?
No exactamente:
- **OpenAPI** es la ESPECIFICACIÓN (un estándar: cómo debe verse un
  documento JSON/YAML que describe una API).
- **Swagger** es el conjunto de HERRAMIENTAS (Swagger UI, Swagger Editor)
  que leen un documento OpenAPI y lo muestran de forma interactiva.
- Cuando FastAPI genera `/docs`, en realidad genera un documento OpenAPI
  y lo renderiza usando Swagger UI por debajo.

### GraphQL en una frase
En REST, el SERVIDOR decide qué forma tiene cada respuesta (endpoint por
endpoint). En GraphQL, el CLIENTE describe exactamente qué campos quiere
en cada consulta, y el servidor solo responde eso — ni más ni menos.

---

## 2. Cómo ejecutarlo

### Parte 1 — API REST + Swagger UI
```bash
uvicorn 1_rest_api:app --reload
```
Abre en el navegador:
- **http://127.0.0.1:8000/docs** → Swagger UI: prueba cada endpoint
  directo desde el navegador (botón "Try it out").
- **http://127.0.0.1:8000/redoc** → documentación alterna, más de lectura.

### Parte 2 — Exportar el documento OpenAPI
Con el servidor anterior detenido (Ctrl+C) o en otra terminal:
```bash
python 2_export_openapi.py
```
Esto genera `openapi.json` — el documento "crudo" que Swagger UI
consume. Puedes abrirlo en https://editor.swagger.io/ (pega el
contenido) para verlo en el Swagger Editor oficial.

### Parte 3 — API GraphQL
```bash
uvicorn 3_graphql_api:app --reload --port 8001
```
Abre **http://127.0.0.1:8001/graphql** → una consola interactiva
(GraphiQL) donde puedes escribir queries y mutations. Prueba, por
ejemplo:

```graphql
{
  productos(categoriaId: 1) {
    id
    nombre
    categoria { nombre }
  }
}
```

```graphql
mutation {
  productos(categoriaId: 3) {
    nombre
    precio
  }
}
```

---

## 3. Cómo explicarlo en tu sesión

1. **Contexto:** *"Este punto era desde cero. Construí dos interfaces
   distintas (REST y GraphQL) sobre el mismo catálogo de productos, para
   entender las diferencias de diseño entre ambas."*
2. **Muestra Swagger UI** (`/docs`): abre un endpoint, dale "Try it out",
   ejecuta un GET y un POST en vivo. Señala que FastAPI generó esa
   documentación automáticamente a partir del código.
3. **Explica versionado y paginación** señalando la URL (`/api/v1/...`)
   y los parámetros `pagina`/`por_pagina` en la respuesta.
4. **Muestra `openapi.json`** y explica la diferencia entre OpenAPI
   (el estándar) y Swagger (la herramienta que lo visualiza).
5. **Abre GraphiQL** (`:8001/graphql`) y corre la consulta anidada
   (`productos { categoria { nombre } }`). Señala que en UNA sola
   consulta trajiste productos Y su categoría — algo que en REST
   hubiera necesitado dos llamadas separadas.
6. **Corre la mutation** `crearProducto` en vivo.
7. **Cierre:** *"Cumplí el KPI: documenté más de 5 endpoints con
   OpenAPI/Swagger, y construí e implementé queries y mutations
   funcionales en GraphQL sobre el mismo dominio."*

---

## 4. Estructura de archivos entregados

```
proyecto-rest-openapi-graphql/
├── 0_data_store.py       -- Datos en memoria compartidos por REST y GraphQL
├── 1_rest_api.py           -- API REST (FastAPI): CRUD, versionado, paginación
├── 2_export_openapi.py     -- Exporta el documento OpenAPI a openapi.json
├── 3_graphql_api.py        -- API GraphQL (Strawberry): queries y mutations
└── GUIA.md                  -- Este documento
```
