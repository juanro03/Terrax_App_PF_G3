
# Terrax App - Proyecto de Gestión de Monitoreo Agrícola

Este proyecto tiene como objetivo la creación de una aplicación web para gestionar el monitoreo de lotes agrícolas, permitiendo el análisis de imágenes satelitales y de drones, la visualización de índices de vegetación y la gestión de usuarios.

Integrantes:
- **García, Agustina**
- **Sanchez, Camila**
- **Lorenzo, Matías**
- **Roldán, Juan Pedro**

## Estructura del Proyecto

- **backend/**: Código del servidor API en Django.
- **frontend/**: Código del cliente web en React.

## Requisitos Previos

Antes de comenzar, asegúrate de tener instalados los siguientes programas:

- **Python 3.x**: Para ejecutar el backend.
- **PostgreSQL**: para crear la BD.
- **Node.js**: Para ejecutar el frontend.
- **Git**: Para clonar el repositorio.

## Backend

### Paso 1: Clonar el Repositorio

```bash
git clone https://github.com/tu-usuario/terrax-app.git
cd terrax-app/backend
```

### Paso 2: Crear un Entorno Virtual

Es recomendable usar un entorno virtual para instalar las dependencias del proyecto:

```bash
python -m venv venv
```

### Paso 3: Activar el Entorno Virtual

- En Windows:

```bash
venv\Scripts\activate
```
- Si te pide permisos, ejecutar antes:
  
```bash
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

- En Mac/Linux:

```bash
source venv/bin/activate
```

### Paso 4: Instalar Dependencias

Instala las dependencias necesarias utilizando `pip`:

```bash
pip install -r requirements.txt
```

### Paso 6: Ejecutar Migraciones

Es necesario tener la Base de Datos Postgresql para poder realizar este paso, para ello:

### (Los datos de conexión van en el archivo `backend/.env`, como se explica más abajo)

## 🐘 Crear la base de datos en PostgreSQL

### Opción A - Usando SQL Shell (psql)

1. Abrí la SQL Shell (psql).
2. Cuando te pregunte, presioná Enter para usar los valores por defecto (o escribí el usuario y contraseña si lo configuraste).
3. Ejecutá los siguientes comandos:

```sql
CREATE DATABASE terrax_db;
CREATE USER admin WITH PASSWORD 'elegí-una-contraseña';
GRANT ALL PRIVILEGES ON DATABASE terrax_db TO admin;
```

### Opción B - Usando pgAdmin 4

- Abrí pgAdmin 4.
- Conectate a tu servidor PostgreSQL.
- Click derecho sobre "Databases" → Create → Database:
- Name: terrax_db
- Owner: terrax_user (o crealo si no existe)

### Configurar las claves del backend

Las claves no están en el código. En la carpeta `backend`, copiá el archivo de ejemplo:

```bash
cp .env.example .env
```

Abrí `backend/.env` y completá los valores: la clave de Django, el usuario y la contraseña de tu PostgreSQL, el correo y la clave del clima. El archivo `.env` es privado y Git lo ignora: no lo subas ni lo compartas por chat.

Aplica las migraciones para configurar las tablas de la base de datos:

```bash
pip install requests
python manage.py migrate
```

### Paso 8: Ejecutar el Servidor

Levanta el servidor de desarrollo:

```bash
python manage.py runserver
```

El backend estará corriendo en `http://127.0.0.1:8000/`.


---

## Frontend

### Paso 1: Clonar el Repositorio

En el directorio principal, navega al directorio `frontend`:

```bash
cd ../frontend
```

### Paso 2: Instalar Dependencias

Instala las dependencias necesarias utilizando `npm`:

```bash
npm install (o npm i)
```

- Si te pide permisos, ejecutar antes:
  
```bash
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

### Paso 3: Configurar la clave del clima

En la carpeta `frontend`, copiá el archivo de ejemplo y completá la clave:

```bash
cp .env.example .env
```

Si cambiás el `.env`, reiniciá `npm start`.

### Paso 4: Ejecutar el Servidor de Desarrollo

Inicia el servidor de desarrollo de React:

```bash
npm start
```

El frontend estará corriendo en `http://localhost:3000/`.

---

