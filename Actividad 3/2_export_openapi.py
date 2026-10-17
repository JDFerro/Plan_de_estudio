"""
PROYECTO: Tienda Online — exportar el documento OpenAPI


Cómo ejecutarlo:
  python3 2_export_openapi.py
  (genera openapi.json en esta misma carpeta)
"""

import json
import importlib.util
import os

_spec = importlib.util.spec_from_file_location(
    "rest_api", os.path.join(os.path.dirname(__file__), "1_rest_api.py")
)
rest_api = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rest_api)

schema = rest_api.app.openapi()

out_path = os.path.join(os.path.dirname(__file__), "openapi.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(schema, f, ensure_ascii=False, indent=2)

print(f"Documento OpenAPI exportado a: {out_path}")
print(f"Versión de OpenAPI: {schema['openapi']}")
print(f"Título: {schema['info']['title']}")
print(f"Rutas documentadas: {list(schema['paths'].keys())}")
