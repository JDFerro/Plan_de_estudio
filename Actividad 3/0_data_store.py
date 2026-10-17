"""
PROYECTO: Tienda Online — almacén de datos compartido
"""

categorias = [
    {"id": 1, "nombre": "Electrónica"},
    {"id": 2, "nombre": "Hogar"},
    {"id": 3, "nombre": "Deportes"},
]

productos = [
    {"id": 1, "nombre": 'Laptop 14"', "precio": 3200000, "stock": 12, "categoria_id": 1},
    {"id": 2, "nombre": "Audífonos BT", "precio": 180000, "stock": 40, "categoria_id": 1},
    {"id": 3, "nombre": "Mouse inalámbrico", "precio": 65000, "stock": 60, "categoria_id": 1},
    {"id": 4, "nombre": "Cafetera", "precio": 250000, "stock": 15, "categoria_id": 2},
    {"id": 5, "nombre": "Set de sábanas", "precio": 90000, "stock": 25, "categoria_id": 2},
    {"id": 6, "nombre": "Balón de fútbol", "precio": 80000, "stock": 30, "categoria_id": 3},
    {"id": 7, "nombre": "Tenis running", "precio": 320000, "stock": 20, "categoria_id": 3},
]

_siguiente_id = [max(p["id"] for p in productos) + 1]


def siguiente_id():
    valor = _siguiente_id[0]
    _siguiente_id[0] += 1
    return valor
