# Proyecto: Tienda Online — Autenticación, autorización y seguridad web (OWASP)

Cubre el punto **"Reforzar y mejorar autenticación, autorización y seguridad web (OWASP)"**.

## Tu KPI en este punto

> "API protegida con JWT y roles funcionando en local; checklist OWASP aplicado con al menos 3 vulnerabilidades identificadas, corregidas y documentadas."

- [x] API protegida con JWT y roles → `1_auth_api.py`
- [x] Checklist OWASP con 4 vulnerabilidades identificadas, corregidas y documentadas → `2_vulnerabilidades_owasp.py` + sección 4 de este documento
- [x] Evidencia de que todo funciona → `3_pruebas_seguridad.py` (21 pruebas automáticas)

---

## 0. Instalación (PowerShell, dentro de la carpeta del proyecto)

```
pip install fastapi uvicorn bcrypt PyJWT python-multipart httpx
```

---

## 1. Conceptos clave

### Autenticación vs. autorización
| | Pregunta que responde | En el proyecto |
|---|---|---|
| **Autenticación** | ¿Quién eres? | Login con usuario/contraseña → token JWT |
| **Autorización** | ¿Qué te permiten hacer? | Roles (RBAC): `admin` y `cliente` |

Un fallo de autenticación responde **401** ("no sé quién eres"). Un fallo de autorización responde **403** ("sé quién eres, pero no puedes hacer esto").

### ¿Qué es un JWT?
Un texto con 3 partes separadas por puntos: `cabecera.payload.firma`.
- **Payload:** datos del token (`sub` = usuario, `rol`, `exp` = expiración). Está codificado en Base64, **no cifrado**: cualquiera puede leerlo, por eso nunca se guardan contraseñas ahí.
- **Firma:** se calcula con una clave secreta que solo conoce el servidor. Si alguien cambia el payload (por ejemplo `rol: admin`), la firma deja de coincidir y el servidor rechaza el token.
- Puedes pegar un token en https://jwt.io para ver su contenido.

### ¿Qué es OAuth2 "password flow"?
Es el flujo en el que el cliente envía usuario y contraseña a un endpoint (`/auth/login`) y recibe un token de acceso (`access_token`). Después usa ese token en cada petición con la cabecera `Authorization: Bearer <token>`. Swagger UI lo soporta con el botón **Authorize**.

### ¿Por qué bcrypt y no MD5/SHA?
MD5 y SHA están hechos para ser rápidos; bcrypt está hecho para ser **lento a propósito** y añade una **sal aleatoria**, de modo que la misma contraseña produce hashes distintos y no sirven las tablas precalculadas.

### RBAC (Role-Based Access Control)
Los permisos se asignan a **roles**, no a usuarios individuales. En el código: la dependencia `requiere_rol("admin")` protege los endpoints que solo puede usar un admin.

---

## 2. Cómo ejecutarlo

### Parte 1 — Demostración de vulnerabilidades (no necesita servidor)
```
python 2_vulnerabilidades_owasp.py
```
Muestra, para cada vulnerabilidad, el ataque funcionando sobre el código inseguro y fallando sobre el código corregido.

### Parte 2 — Pruebas automáticas de la API (no necesita servidor)
```
python 3_pruebas_seguridad.py
```
Debe terminar con `RESULTADO: 21/21 pruebas OK`.

### Parte 3 — API en vivo con Swagger
(Recomendado) define primero un secreto propio, largo y aleatorio:
```
$env:JWT_SECRET = "pon-aqui-una-clave-larga-de-mas-de-32-caracteres"
uvicorn 1_auth_api:app --reload
```
Abre **http://127.0.0.1:8000/docs** y sigue este recorrido:

1. Prueba `GET /productos` sin autenticarte → **401**.
2. Clic en **Authorize** (candado arriba a la derecha) → usuario `juan`, contraseña `Cliente123!` → *Authorize*.
3. `GET /productos` → **200**.
4. `POST /productos` → **403** (juan es cliente, no admin).
5. `GET /pedidos/1` → **200** (es de juan). `GET /pedidos/2` → **404** (es de maria: IDOR bloqueado).
6. *Authorize* otra vez, pero con `admin` / `Admin123!` → `POST /productos` → **201**.
7. `GET /admin/usuarios` como admin → lista de usuarios **sin** contraseñas ni hashes.

Usuarios de demostración: `admin / Admin123!`, `juan / Cliente123!`, `maria / Cliente456!`.

> Si no defines `JWT_SECRET`, el servidor genera una clave aleatoria al arrancar. Con `--reload` cada reinicio la cambia y los tokens anteriores dejan de valer (tendrás que volver a hacer login). Es el comportamiento esperado.

---

## 3. Qué hace cada archivo

| Archivo | Para qué sirve |
|---|---|
| `1_auth_api.py` | La API: registro, login con bcrypt + JWT, RBAC, protección IDOR, límite de intentos, cabeceras de seguridad y CORS |
| `2_vulnerabilidades_owasp.py` | Demostración **vulnerable vs. corregido** de 4 fallos reales (SQLi, hash débil, XSS, IDOR) |
| `3_pruebas_seguridad.py` | 21 pruebas automáticas que demuestran que las defensas de la API funcionan |
| `GUIA.md` | Este documento |

---

## 4. Checklist OWASP: vulnerabilidades identificadas, corregidas y documentadas

### Las 4 del script `2_vulnerabilidades_owasp.py`

| # | Vulnerabilidad | Categoría OWASP 2021 | Cómo se explota | Corrección aplicada |
|---|---|---|---|---|
| A | Inyección SQL | A03 Injection | Usuario `admin' --` entra sin contraseña porque el texto se pega dentro del SQL | Consultas **parametrizadas** (`WHERE username = ?`) |
| B | Hash de contraseñas débil | A02 Cryptographic Failures | MD5 sin sal se descubre con un diccionario en milisegundos | **bcrypt** con sal aleatoria y costo configurable |
| C | XSS | A03 Injection | Un comentario con `<script>` se ejecutaría en el navegador de otra persona | **Escapar** la salida (`html.escape`) |
| D | IDOR / control de acceso roto | A01 Broken Access Control | juan cambia `/pedidos/1` por `/pedidos/2` y ve datos de maria | Comprobar **propietario o rol admin** antes de devolver el dato |

### Defensas adicionales que ya están en la API (`1_auth_api.py`)

| Riesgo | Defensa implementada |
|---|---|
| Escalada de privilegios (mass assignment) | El registro **no acepta** el campo `rol`; siempre crea `cliente` |
| Falsificación de tokens | Firma HS256 + algoritmo **fijo** en la validación (rechaza `alg: none`) |
| Tokens robados reutilizables | Expiración corta (15 minutos) |
| Fuerza bruta en login (A07) | Bloqueo de 60 s tras 5 intentos fallidos (HTTP 429) |
| Enumeración de usuarios | Mismo mensaje y mismo tiempo de respuesta para "usuario inexistente" y "contraseña incorrecta" |
| Secretos en el código (A05) | La clave JWT sale de la variable de entorno `JWT_SECRET` |
| Configuración insegura (A05) | Cabeceras `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cache-Control` |
| CORS abierto | Solo orígenes de una lista permitida, nunca `*` |
| Fuga de datos | Los endpoints nunca devuelven el hash de contraseña |

---

## 5. Límites del proyecto (para ser honesto en la sustentación)

Es un proyecto de **aprendizaje**, no listo para producción. Lo que falta y cómo se resolvería en un sistema real:

- **Usuarios en memoria:** en producción irían en una base de datos (por ejemplo la PostgreSQL del punto 1).
- **HTTPS:** la API corre en HTTP local. En producción, el TLS lo termina un proxy inverso (Nginx, que está en tu plan de estudio) o la plataforma de despliegue.
- **Límite de intentos en memoria:** solo funciona con un proceso. Con varios servidores se necesitaría un almacén compartido, por ejemplo Redis (el del punto 2).
- **Sin refresh tokens ni revocación:** un token válido sigue valiendo hasta que expira. Producción suele usar un token de acceso corto más un refresh token revocable.
- **Clave compartida (HS256):** adecuada para una sola API. Con varios servicios se usaría firma asimétrica (RS256).
- **OAuth2 con proveedores externos** (Google, GitHub) no se implementó; sí se implementó el flujo de contraseña, que es la base del estándar.

---

## 6. Guion para tu sesión

1. **Contexto (30 s):** *"Este punto era reforzar autenticación y seguridad. Construí una API con login JWT y roles, y documenté vulnerabilidades reales del OWASP Top 10 con su corrección."*
2. **Corre `2_vulnerabilidades_owasp.py`** y comenta una por una: ataque, por qué funciona, corrección. Quédate más tiempo en la A (SQL injection) y la D (IDOR): son las que más preguntan.
3. **Muestra la API en Swagger** siguiendo el recorrido de la sección 2: sin token (401), cliente (403 al crear), IDOR (404), admin (201).
4. **Pega un token en jwt.io** y explica las 3 partes y por qué no se puede cambiar el rol sin invalidar la firma.
5. **Corre `3_pruebas_seguridad.py`** y muestra `21/21 pruebas OK`: es tu evidencia de que todo funciona, incluidos los intentos de falsificar tokens.
6. **Cierra con los límites** (sección 5): decir qué le falta a tu proyecto para producción demuestra criterio.

### Preguntas que puede hacer el tutor
- **¿Por qué 404 y no 403 en el pedido ajeno?** Para no revelar que ese pedido existe.
- **¿Por qué el rol se lee de la base de datos y no del token?** Para que un cambio de rol o una baja de usuario surta efecto de inmediato, sin esperar a que expire el token.
- **¿Es seguro guardar el JWT en el payload con el rol?** Es legible por cualquiera pero no modificable; por eso no lleva datos sensibles.
- **¿Por qué `algorithms=[ALGORITHM]` fijo al decodificar?** Para impedir el ataque en que el token declara `alg: none` y salta la verificación de firma.
- **¿Qué pasa si se filtra `JWT_SECRET`?** Cualquiera puede firmar tokens válidos; habría que rotar la clave e invalidar todas las sesiones.
