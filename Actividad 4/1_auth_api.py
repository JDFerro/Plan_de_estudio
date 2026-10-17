"""
PROYECTO: Tienda Online — API protegida (autenticación, autorización y seguridad)
=================================================================================
API con FastAPI que implementa:

  AUTENTICACIÓN  (¿quién eres?)
    - Registro de usuarios con contraseña hasheada con bcrypt (nunca en texto plano).
    - Login por el flujo OAuth2 "password" -> devuelve un token JWT firmado.
    - Cada petición protegida debe traer:  Authorization: Bearer <token>

  AUTORIZACIÓN  (¿qué puedes hacer?)  -> RBAC (control de acceso por roles)
    - Rol "admin":   puede crear/borrar productos y ver la lista de usuarios.
    - Rol "cliente": puede ver productos y SUS propios pedidos.
    - Protección contra IDOR: un cliente NO puede leer el pedido de otro.

  SEGURIDAD WEB (buenas prácticas OWASP)
    - Secreto de firma JWT leído de una variable de entorno (no escrito en el código).
    - Tokens con expiración corta (15 min).
    - Límite de intentos fallidos de login (fuerza bruta) -> 429.
    - Mensaje de error genérico en login (no revela si el usuario existe).
    - El rol NO se acepta desde el registro (evita escalada de privilegios).
    - Cabeceras de seguridad HTTP y CORS restringido a orígenes conocidos.

Cómo ejecutarlo:
  1) pip install fastapi uvicorn bcrypt PyJWT python-multipart
  2) (opcional pero recomendado) definir el secreto:
        PowerShell:  $env:JWT_SECRET = "una-clave-larga-y-aleatoria"
  3) uvicorn 1_auth_api:app --reload
  4) Abre http://127.0.0.1:8000/docs  y usa el botón "Authorize".

Usuarios de demostración:
    admin   / Admin123!     (rol admin)
    juan    / Cliente123!   (rol cliente)
    maria   / Cliente456!   (rol cliente)
"""

import os
import secrets
import time
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt
from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, Field

# ------------------------------------------------------------------
# CONFIGURACIÓN — el secreto sale del entorno, NO del código fuente
# ------------------------------------------------------------------
SECRET_KEY = os.environ.get("JWT_SECRET")
if not SECRET_KEY:
    # En desarrollo generamos uno aleatorio. Consecuencia: al reiniciar el
    # servidor, los tokens anteriores dejan de ser válidos (es lo esperado).
    SECRET_KEY = secrets.token_hex(32)
    print("AVISO: JWT_SECRET no definido; usando una clave aleatoria temporal.")

ALGORITHM = "HS256"
TOKEN_MINUTOS = 15
MAX_INTENTOS = 5          # intentos fallidos permitidos
BLOQUEO_SEGUNDOS = 60     # tiempo de bloqueo tras superarlos
ORIGENES_PERMITIDOS = ["http://localhost:3000", "http://127.0.0.1:3000"]


# ------------------------------------------------------------------
# UTILIDADES DE CONTRASEÑA (bcrypt)
# ------------------------------------------------------------------
def hashear(password: str) -> str:
    """bcrypt añade una 'sal' aleatoria y es deliberadamente lento."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verificar(password: str, hash_guardado: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hash_guardado.encode("utf-8"))
    except ValueError:
        return False


# ------------------------------------------------------------------
# "BASE DE DATOS" EN MEMORIA (para centrarnos en la seguridad)
# ------------------------------------------------------------------
usuarios = {
    "admin": {"username": "admin", "hash": hashear("Admin123!"), "rol": "admin"},
    "juan": {"username": "juan", "hash": hashear("Cliente123!"), "rol": "cliente"},
    "maria": {"username": "maria", "hash": hashear("Cliente456!"), "rol": "cliente"},
}

productos = [
    {"id": 1, "nombre": 'Laptop 14"', "precio": 3200000, "stock": 12},
    {"id": 2, "nombre": "Audífonos BT", "precio": 180000, "stock": 40},
    {"id": 3, "nombre": "Cafetera", "precio": 250000, "stock": 15},
]

pedidos = {
    1: {"id": 1, "propietario": "juan", "total": 3380000, "estado": "paid"},
    2: {"id": 2, "propietario": "maria", "total": 890000, "estado": "shipped"},
}

_intentos_fallidos: dict[str, dict] = {}   # username -> {"n": int, "hasta": epoch}


# ------------------------------------------------------------------
# APLICACIÓN, CORS Y CABECERAS DE SEGURIDAD
# ------------------------------------------------------------------
app = FastAPI(
    title="Tienda Online — API segura",
    description="Autenticación JWT, autorización por roles (RBAC) y buenas prácticas OWASP.",
    version="1.0.0",
)

# CORS restringido: solo los orígenes de la lista pueden llamar desde un navegador.
# (Peligroso sería allow_origins=["*"] junto con credenciales.)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGENES_PERMITIDOS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def cabeceras_de_seguridad(request: Request, call_next):
    respuesta = await call_next(request)
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    respuesta.headers["X-Frame-Options"] = "DENY"
    respuesta.headers["Referrer-Policy"] = "no-referrer"
    respuesta.headers["Cache-Control"] = "no-store"
    return respuesta


# ------------------------------------------------------------------
# MODELOS
# ------------------------------------------------------------------
class RegistroEntrada(BaseModel):
    username: str = Field(..., min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(..., min_length=8, max_length=72)
    # OJO: no hay campo "rol". Si lo hubiera, cualquiera podría registrarse
    # como admin (vulnerabilidad de "mass assignment" / escalada de privilegios).


class ProductoCrear(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=120)
    precio: float = Field(..., gt=0)
    stock: int = Field(..., ge=0)


# ------------------------------------------------------------------
# AUTENTICACIÓN: creación y validación del token JWT
# ------------------------------------------------------------------
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def crear_token(username: str, rol: str) -> str:
    ahora = datetime.now(timezone.utc)
    payload = {
        "sub": username,                                   # a quién pertenece
        "rol": rol,                                        # su rol (para RBAC)
        "iat": ahora,                                      # emitido en
        "exp": ahora + timedelta(minutes=TOKEN_MINUTOS),   # expira en
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def usuario_actual(token: str = Depends(oauth2_scheme)) -> dict:
    """Dependencia que protege cualquier endpoint que la use."""
    error_401 = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido o expirado",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # algorithms=[...] FIJO: nunca aceptar el algoritmo que dice el token
        # (ataque clásico: token con alg "none").
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        raise error_401

    usuario = usuarios.get(payload.get("sub"))
    if usuario is None:
        raise error_401
    # El rol se toma de la "base de datos", no del token, así un cambio de rol
    # o una baja del usuario se aplica de inmediato.
    return usuario


# ------------------------------------------------------------------
# AUTORIZACIÓN: RBAC
# ------------------------------------------------------------------
def requiere_rol(*roles_permitidos: str):
    def verificador(usuario: dict = Depends(usuario_actual)) -> dict:
        if usuario["rol"] not in roles_permitidos:
            # 403 = sé quién eres, pero no tienes permiso.
            raise HTTPException(status_code=403, detail="No tienes permiso para esta acción")
        return usuario
    return verificador


# ------------------------------------------------------------------
# ENDPOINTS DE AUTENTICACIÓN
# ------------------------------------------------------------------
@app.post("/auth/register", status_code=201, tags=["Autenticación"])
def registrar(datos: RegistroEntrada):
    """Registra un usuario con rol 'cliente' (el rol nunca viene del cliente)."""
    if datos.username in usuarios:
        raise HTTPException(status_code=409, detail="El usuario ya existe")
    usuarios[datos.username] = {
        "username": datos.username,
        "hash": hashear(datos.password),
        "rol": "cliente",
    }
    return {"username": datos.username, "rol": "cliente"}


@app.post("/auth/login", tags=["Autenticación"])
def login(form: OAuth2PasswordRequestForm = Depends()):
    """Flujo OAuth2 'password': usuario + contraseña -> token JWT."""
    ahora = time.time()

    # Protección contra fuerza bruta
    registro = _intentos_fallidos.get(form.username)
    if registro and registro["hasta"] > ahora:
        espera = int(registro["hasta"] - ahora)
        raise HTTPException(
            status_code=429,
            detail=f"Demasiados intentos fallidos. Intenta de nuevo en {espera} s",
            headers={"Retry-After": str(espera)},
        )

    usuario = usuarios.get(form.username)
    # Se verifica SIEMPRE un hash (aunque el usuario no exista) para que el tiempo
    # de respuesta no delate qué usuarios existen.
    hash_a_comparar = usuario["hash"] if usuario else hashear("relleno-para-igualar-tiempo")
    valido = verificar(form.password, hash_a_comparar) and usuario is not None

    if not valido:
        r = _intentos_fallidos.setdefault(form.username, {"n": 0, "hasta": 0})
        r["n"] += 1
        if r["n"] >= MAX_INTENTOS:
            r["hasta"] = ahora + BLOQUEO_SEGUNDOS
            r["n"] = 0
        # Mensaje GENÉRICO: no dice si falló el usuario o la contraseña.
        raise HTTPException(status_code=401, detail="Credenciales inválidas")

    _intentos_fallidos.pop(form.username, None)
    return {
        "access_token": crear_token(usuario["username"], usuario["rol"]),
        "token_type": "bearer",
        "expira_en_minutos": TOKEN_MINUTOS,
    }


@app.get("/auth/me", tags=["Autenticación"])
def quien_soy(usuario: dict = Depends(usuario_actual)):
    """Devuelve el usuario dueño del token (nunca incluye el hash)."""
    return {"username": usuario["username"], "rol": usuario["rol"]}


# ------------------------------------------------------------------
# ENDPOINTS PROTEGIDOS (autorización)
# ------------------------------------------------------------------
@app.get("/productos", tags=["Productos"])
def listar_productos(_: dict = Depends(usuario_actual)):
    """Cualquier usuario autenticado puede ver productos."""
    return productos


@app.post("/productos", status_code=201, tags=["Productos"])
def crear_producto(nuevo: ProductoCrear, _: dict = Depends(requiere_rol("admin"))):
    """SOLO admin puede crear productos."""
    producto = {"id": max(p["id"] for p in productos) + 1, **nuevo.model_dump()}
    productos.append(producto)
    return producto


@app.delete("/productos/{producto_id}", status_code=204, tags=["Productos"])
def eliminar_producto(producto_id: int, _: dict = Depends(requiere_rol("admin"))):
    """SOLO admin puede borrar productos."""
    for i, p in enumerate(productos):
        if p["id"] == producto_id:
            productos.pop(i)
            return
    raise HTTPException(status_code=404, detail="Producto no encontrado")


@app.get("/pedidos/{pedido_id}", tags=["Pedidos"])
def ver_pedido(pedido_id: int, usuario: dict = Depends(usuario_actual)):
    """
    Protección contra IDOR (Insecure Direct Object Reference).

    Sin el chequeo de propietario, juan podría pedir /pedidos/2 (de maria) con
    solo cambiar el número en la URL. Aquí solo el dueño o un admin ven el pedido.
    """
    pedido = pedidos.get(pedido_id)
    if pedido is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    if usuario["rol"] != "admin" and pedido["propietario"] != usuario["username"]:
        # 404 en vez de 403: no revelamos que ese pedido existe.
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    return pedido


@app.get("/admin/usuarios", tags=["Administración"])
def listar_usuarios(_: dict = Depends(requiere_rol("admin"))):
    """SOLO admin. Nunca se devuelve el hash de contraseña."""
    return [{"username": u["username"], "rol": u["rol"]} for u in usuarios.values()]
