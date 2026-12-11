# EncuentraLoja — Sistema Web de Objetos Perdidos y Encontrados

Aplicación web completa desarrollada con **Python, Django, SQLite, HTML5, CSS3, JavaScript y Bootstrap 5** para gestionar reportes de objetos perdidos y encontrados, solicitudes de recuperación, verificación institucional, historial de entregas y notificaciones internas.

---

## 1. Requisitos e Instalación Local

```powershell
# 1. Crear y activar entorno virtual (si aún no existe)
python -m venv .venv
.venv\Scripts\activate

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Copiar configuración de entorno (opcional en desarrollo)
copy .env.example .env
```

---

## 2. Base de Datos y Migraciones (SQLite)

```powershell
# Crear y aplicar migraciones
python manage.py makemigrations
python manage.py migrate

# Cargar las 8 categorías iniciales
python manage.py ensure_categories

# Recolectar archivos estáticos
python manage.py collectstatic --noinput
```

---

## 3. Crear Administrador de Forma Segura

El sistema no permite registrarse como Administrador desde el formulario público. Utiliza el comando de gestión personalizado:

```powershell
python manage.py create_admin --username TU_USUARIO --email correo@institucion.edu.ec --password TU_CLAVE_SEGURA
```

El **Personal Institucional** se crea desde el Panel del Administrador (`Usuarios y roles -> Crear usuario`), seleccionando el rol **Personal Institucional**.

---

## 4. Ejecutar el Servidor de Desarrollo

```powershell
python manage.py runserver
```

Luego abre en tu navegador: `http://127.0.0.1:8000/`

---

## 5. Ejecutar Pruebas Automatizadas

```powershell
python manage.py test -v 2
```

---

## 6. Publicar en Internet (Producción)

El proyecto incluye `Procfile`, `render.yaml`, `WhiteNoise`, `dj-database-url` y configuración por variables de entorno en `encuentraloja/settings.py`.

### Opción recomendada: Render (con PostgreSQL)
1. Sube el proyecto a un repositorio en GitHub.
2. En **Render**, crea un *Blueprint* (detectará automáticamente `render.yaml`) o un *Web Service* con:
   - **Build Command:** `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate --noinput && python manage.py ensure_categories`
   - **Start Command:** `gunicorn encuentraloja.wsgi:application`
3. Configura las variables de entorno en el panel del hosting:
   - `DEBUG=False`
   - `SECRET_KEY=<clave-aleatoria-larga>`
   - `ALLOWED_HOSTS=tu-app.onrender.com`
   - `CSRF_TRUSTED_ORIGINS=https://tu-app.onrender.com`
   - `DATABASE_URL=<cadena-de-conexion-postgresql>`
4. Ejecuta una sola vez desde el *Shell* de Render:
   ```bash
   python manage.py create_admin --username admin --email admin@institucion.edu.ec --password TuClaveSegura
   ```

### Migrar datos desde SQLite a PostgreSQL sin perder información
1. Exporta tus datos actuales desde SQLite local:
   ```powershell
   python manage.py dumpdata --natural-foreign --natural-primary -e contenttypes -e auth.Permission --indent 2 -o respaldo.json
   ```
2. Configura `DATABASE_URL` apuntando a tu base PostgreSQL de producción y ejecuta:
   ```bash
   python manage.py migrate
   python manage.py loaddata respaldo.json
   ```
3. Para archivos multimedia (`media/`) en producción con disco efímero, configura un disco persistente montado en `/app/media` o conecta un bucket compatible con S3 mediante `django-storages`.
