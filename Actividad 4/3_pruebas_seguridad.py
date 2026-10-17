"""
PROYECTO: Pruebas automáticas de la API segura
===============================================
Ejecuta contra 1_auth_api.py una batería de pruebas que demuestran que la
autenticación, la autorización (RBAC) y las defensas funcionan. NO necesita
levantar el servidor: usa el cliente de pruebas de FastAPI.

Cómo ejecutarlo:  python 3_pruebas_seguridad.py
(requiere:  pip install httpx)
"""

import importlib.util
import os
import sys
from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

# --- Cargar 1_auth_api.py (el nombre empieza por número, no se puede 'import' normal)
_ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "1_auth_api.py")
_spec = importlib.util.spec_from_file_location("auth_api", _ruta)
api = importlib.util.module_from_spec(_spec)
sys.modules["auth_api"] = api
_spec.loader.exec_module(api)

client = TestClient(api.app)
resultados = []


def comprobar(nombre: str, condicion: bool, detalle: str = ""):
    resultados.append(condicion)
    print(f"  [{'OK' if condicion else 'FALLÓ'}] {nombre}" + (f"  -> {detalle}" if detalle else ""))


def login(usuario: str, password: str):
    return client.post("/auth/login", data={"username": usuario, "password": password})


def cabecera(usuario: str, password: str) -> dict:
    token = login(usuario, password).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


print("\n1) AUTENTICACIÓN")
r = client.get("/productos")
comprobar("Sin token no se accede a recursos protegidos", r.status_code == 401, f"HTTP {r.status_code}")

r = login("juan", "Cliente123!")
comprobar("Login correcto devuelve un JWT", r.status_code == 200 and "access_token" in r.json())

r1 = login("juan", "mala-clave")
r2 = login("usuario-que-no-existe", "mala-clave")
comprobar("Login fallido -> 401", r1.status_code == 401 and r2.status_code == 401)
comprobar("Mensaje genérico (no revela si el usuario existe)", r1.json() == r2.json(), r1.json()["detail"])

h_juan = cabecera("juan", "Cliente123!")
r = client.get("/auth/me", headers=h_juan)
comprobar("/auth/me devuelve el usuario del token", r.json() == {"username": "juan", "rol": "cliente"})

print("\n2) AUTORIZACIÓN (RBAC)")
h_admin = cabecera("admin", "Admin123!")
r = client.get("/productos", headers=h_juan)
comprobar("cliente puede VER productos", r.status_code == 200, f"HTTP {r.status_code}")

nuevo = {"nombre": "Teclado", "precio": 120000, "stock": 5}
r = client.post("/productos", json=nuevo, headers=h_juan)
comprobar("cliente NO puede crear productos (403)", r.status_code == 403, f"HTTP {r.status_code}")

r = client.post("/productos", json=nuevo, headers=h_admin)
comprobar("admin SÍ puede crear productos (201)", r.status_code == 201, f"HTTP {r.status_code}")

r = client.get("/admin/usuarios", headers=h_juan)
comprobar("cliente NO accede a /admin/usuarios (403)", r.status_code == 403)
r = client.get("/admin/usuarios", headers=h_admin)
comprobar("admin ve usuarios SIN el hash de contraseña", r.status_code == 200 and all("hash" not in u for u in r.json()))

print("\n3) IDOR (acceso a datos de otros usuarios)")
r = client.get("/pedidos/1", headers=h_juan)
comprobar("juan ve SU pedido (1)", r.status_code == 200)
r = client.get("/pedidos/2", headers=h_juan)
comprobar("juan NO ve el pedido de maria (2)", r.status_code == 404, f"HTTP {r.status_code}")
r = client.get("/pedidos/2", headers=h_admin)
comprobar("admin sí puede ver cualquier pedido", r.status_code == 200)

print("\n4) ESCALADA DE PRIVILEGIOS Y TOKENS MANIPULADOS")
r = client.post("/auth/register", json={"username": "intruso", "password": "Clave12345", "rol": "admin"})
rol_real = client.get("/auth/me", headers=cabecera("intruso", "Clave12345")).json()["rol"]
comprobar("Registrarse enviando rol=admin NO da rol admin", r.status_code == 201 and rol_real == "cliente", f"rol real: {rol_real}")

token_valido = login("juan", "Cliente123!").json()["access_token"]
cabecera_b64, payload_b64, firma = token_valido.split(".")
falsificado = jwt.encode({"sub": "admin", "rol": "admin", "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
                         "otra-clave-falsa-de-mas-de-32-bytes-para-la-prueba", algorithm="HS256")
r = client.get("/admin/usuarios", headers={"Authorization": f"Bearer {falsificado}"})
comprobar("Token firmado con otra clave es rechazado", r.status_code == 401, f"HTTP {r.status_code}")

sin_firma = jwt.encode({"sub": "admin", "rol": "admin"}, key=None, algorithm="none")
r = client.get("/admin/usuarios", headers={"Authorization": f"Bearer {sin_firma}"})
comprobar("Token con algoritmo 'none' es rechazado", r.status_code == 401, f"HTTP {r.status_code}")

expirado = jwt.encode({"sub": "juan", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)}, api.SECRET_KEY, algorithm="HS256")
r = client.get("/auth/me", headers={"Authorization": f"Bearer {expirado}"})
comprobar("Token expirado es rechazado", r.status_code == 401, f"HTTP {r.status_code}")

print("\n5) FUERZA BRUTA, CABECERAS Y CORS")
for _ in range(api.MAX_INTENTOS):
    login("maria", "intento-incorrecto")
r = login("maria", "Cliente456!")   # incluso con la contraseña CORRECTA
comprobar(f"Tras {api.MAX_INTENTOS} fallos la cuenta se bloquea (429)", r.status_code == 429, f"HTTP {r.status_code}, {r.json()['detail']}")

r = client.get("/productos", headers=h_juan)
cabeceras_ok = (r.headers.get("x-content-type-options") == "nosniff"
                and r.headers.get("x-frame-options") == "DENY"
                and r.headers.get("cache-control") == "no-store")
comprobar("Cabeceras de seguridad HTTP presentes", cabeceras_ok)

r = client.get("/productos", headers={**h_juan, "Origin": "https://sitio-malicioso.example"})
comprobar("CORS: origen no permitido NO recibe autorización", "access-control-allow-origin" not in r.headers)
r = client.get("/productos", headers={**h_juan, "Origin": "http://localhost:3000"})
comprobar("CORS: origen permitido sí recibe autorización", r.headers.get("access-control-allow-origin") == "http://localhost:3000")

print(f"\nRESULTADO: {sum(resultados)}/{len(resultados)} pruebas OK")
sys.exit(0 if all(resultados) else 1)
