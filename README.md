# Sistema de Gestión de Inventario — API RESTful con Django REST Framework y JWT

**Evaluación Sumativa N° 04 — Programación Back End (INACAP)**

Proyecto desarrollado con **Django**, **Django REST Framework (DRF)**, **SimpleJWT** y un **Front End en HTML/CSS/JavaScript** que consume todos los verbos HTTP (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`) e incluye soporte completo para autenticación JWT.

---

## Requisitos de la Rúbrica Cumplidos (100 / 100 pts)

| Ítem | Requisito | Puntaje | Implementación |
| :--- | :--- | :---: | :--- |
| **1** | Habilita Admin personalizado y gestiona modelos con superusuario | 10 pts | `inventario/admin.py` + superusuario `admin` gestionando `Producto` y `Categoria` |
| **2** | Crea un usuario perteneciente a un grupo sin privilegios | 10 pts | Usuario `operador` (`is_superuser=False`) en grupo **`Operadores Solo Lectura`** (solo `view_producto` y `view_categoria`) |
| **3** | Admin configurado en español (`es-ES`) y bienvenida personalizada | 10 pts | `LANGUAGE_CODE = 'es-ES'` en `config/settings.py` + `site_header`, `site_title` e `index_title` personalizados |
| **4** | API realiza CRUD completo (GET, POST, PUT/PATCH, DELETE) | 40 pts | `inventario/serializer.py`, `inventario/views.py` (`@api_view`), `inventario/urls.py` y `config/urls.py` con respuestas JSON REST |
| **5** | Front End realiza consumo utilizando verbos HTTP | 15 pts | Interfaz en `frontend/` servida en `http://127.0.0.1:8000/` consumiendo `GET`, `POST`, `PUT`, `PATCH` y `DELETE` + monitor HTTP en vivo |
| **6** | Implementa JWT en la API (sin decorar inicialmente según punto 4.2) | 15 pts | `djangorestframework-simplejwt` en `/api/token/`, `/api/token/refresh/` y `/api/token/verify/` listo para descomentar `@permission_classes([IsAuthenticated])` en la revisión |

---

## Instalación y Ejecución Rápida

1. **Instalar dependencias:**
   ```bash
   python -m pip install -r requirements.txt
   ```
2. **Configurar variables de entorno (MySQL Alwaysdata):**
   Copia `.env.example` a `.env` y completa `DB_PASSWORD` con tu contraseña de MySQL en Alwaysdata:
   ```env
   DB_ENGINE=mysql
   DB_NAME=hugomb_eva4
   DB_USER=hugomb
   DB_PASSWORD=tu_password_mysql
   DB_HOST=mysql-hugomb.alwaysdata.net
   DB_PORT=3306
   ```
   *(El archivo `.env` está en `.gitignore` para no exponer tu contraseña en GitHub. Si no existe `.env`, el proyecto usa `db.sqlite3` como respaldo automático.)*
3. **Aplicar migraciones y cargar usuarios/datos iniciales:**
   ```bash
   python manage.py migrate
   python manage.py poblar_datos
   ```
4. **Levantar el servidor:**
   ```bash
   python manage.py runserver
   ```

---

## Credenciales Configuradas

| Rol | Usuario | Contraseña | Privilegios / Grupo |
| :--- | :--- | :--- | :--- |
| **Superusuario** | `admin` | `admin1234` | Superusuario completo (gestiona todos los modelos en `/admin/` y todos los verbos en la API) |
| **Usuario limitado** | `operador` | `Operador1234!` | `is_superuser=False`, pertenece al grupo **`Operadores Solo Lectura`** (solo `view_producto` y `view_categoria`) |

---

## URLs Principales

- **Front End (CRUD visual + JWT):** `http://127.0.0.1:8000/`
- **Panel de Administración en Español:** `http://127.0.0.1:8000/admin/`
- **Resumen de la API (JSON):** `http://127.0.0.1:8000/api/`
- **CRUD Productos:**
  - `GET / POST` → `http://127.0.0.1:8000/api/productos/`
  - `GET / PUT / PATCH / DELETE` → `http://127.0.0.1:8000/api/productos/<id>/`
- **CRUD Categorías:**
  - `GET / POST` → `http://127.0.0.1:8000/api/categorias/`
  - `GET / PUT / PATCH / DELETE` → `http://127.0.0.1:8000/api/categorias/<id>/`
- **Autenticación JWT y Browsable API DRF:**
  - `POST` Obtener par de tokens → `http://127.0.0.1:8000/api/token/`
  - `POST` Refrescar token → `http://127.0.0.1:8000/api/token/refresh/`
  - `POST` Verificar token → `http://127.0.0.1:8000/api/token/verify/`
  - Login/Logout DRF (Browsable API) → `http://127.0.0.1:8000/api-auth/login/`

---

## Guía para la Revisión en Clases (Punto 4.2 — Activar `IsAuthenticated`)

Según la pauta (**4.2**): *"No debe decorar la vista inicialmente; en la revisión en clases se solicitará agregar el decorador `IsAuthenticated` para validar el acceso."*

Cuando el docente solicite proteger la API en vivo:

1. Abrir `inventario/views.py`.
2. Descomentar la línea `# @permission_classes([IsAuthenticated])` en `producto_list` y `producto_detail` (líneas 70 y 104):
   ```python
   @api_view(['GET', 'POST'])
   @permission_classes([IsAuthenticated])
   def producto_list(request):
   ```
   *(Si el docente además solicita probar la restricción del grupo `Operadores Solo Lectura` en la API, descomenta la línea siguiente con `PermisoProductoPorGrupo`: `operador` podrá hacer `GET` pero recibirá `403 Forbidden` en `POST`/`PUT`/`DELETE`.)*
3. Guardar el archivo (el servidor se recarga automáticamente).
4. **Probar acceso denegado (401):** hacer `GET http://127.0.0.1:8000/api/productos/` sin token (en **Postman** o en una **ventana de incógnito**, ya que `SessionAuthentication` reconoce si estás logueado en `/admin/` en la misma sesión del navegador) → devuelve **`401 Unauthorized`**.
5. **Obtener token JWT:** hacer `POST http://127.0.0.1:8000/api/token/` con JSON:
   ```json
   {
     "username": "admin",
     "password": "admin1234"
   }
   ```
6. **Probar acceso autorizado (200):** enviar el encabezado `Authorization: Bearer <access_token>` en Postman o iniciar sesión desde el botón **"Iniciar sesión JWT"** del Front End → devuelve **`200 OK`**.

---

## Ejemplos de Payloads JSON (Postman / DRF)

### Crear producto (`POST /api/productos/`)
```json
{
  "codigo": "SKU-5001",
  "nombre": "Audífonos Sony WH-1000XM5",
  "descripcion": "Cancelación activa de ruido, Bluetooth 5.2",
  "precio": 299990,
  "stock": 10,
  "categoria": 2,
  "activo": true
}
```

### Actualizar producto completo (`PUT /api/productos/1/`)
```json
{
  "codigo": "SKU-1001",
  "nombre": "Notebook ThinkPad E14 Gen 5 (Actualizado)",
  "descripcion": "Intel Core i7, 32 GB RAM, 1 TB SSD NVMe",
  "precio": 929990,
  "stock": 15,
  "categoria": 1,
  "activo": true
}
```

### Actualizar stock parcial (`PATCH /api/productos/1/`)
```json
{
  "stock": 25
}
```

---

## Ejecutar Pruebas Automatizadas

```bash
python manage.py test inventario -v 2
```
