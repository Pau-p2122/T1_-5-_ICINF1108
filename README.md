# CRUD Students & Pets (FastAPI)

Proyecto FastAPI que implementa un **CRUD en memoria** para la entidad `Student` y sus mascotas (`Pet`). No requiere base de datos ni contenedores: los datos viven en un diccionario dentro del servicio y se pierden al reiniciar la aplicación.

## Requerimientos

- Python 3.13+ (gestionado automáticamente por [uv](https://docs.astral.sh/uv/))
- uv

## Resumen funcional

La API expone operaciones CRUD completas:

- **Estudiantes** bajo `/api/students`:
    - **Crear**: `POST /api/students`
    - **Listar**: `GET /api/students`
    - **Buscar por id**: `GET /api/students/:id`
    - **Actualizar**: `PATCH /api/students/:id`
    - **Eliminar**: `DELETE /api/students/:id` (también elimina sus mascotas)
- **Mascotas** anidadas bajo `/api/students/:studentId/pets`:
    - **Listar**: `GET /api/students/:studentId/pets`
    - **Crear**: `POST /api/students/:studentId/pets`
    - **Actualizar**: `PATCH /api/students/:studentId/pets/:petId`
    - **Eliminar**: `DELETE /api/students/:studentId/pets/:petId`

Cada estudiante tiene `id` (UUID), `name`, `email`, `age`, `createdAt` y `updatedAt`. El `email` es único: se rechaza con `409 Conflict` si ya existe.

Cada mascota tiene `id` (UUID), `studentId`, `name`, `species`, `age` (opcional), `createdAt` y `updatedAt`. Solo puede operar sobre su estudiante dueño.

Las respuestas devuelven los datos crudos, sin envoltorios. Los errores de validación usan el formato nativo de FastAPI (`422`) y las excepciones HTTP los códigos estándar (`404`, `409`).

## Contexto técnico

- **Backend**: FastAPI
- **Almacenamiento**: en memoria (sin persistencia)
- **Validación**: Pydantic v2
- **Gestor de dependencias**: uv
- **Documentación**: Swagger en `/docs`

## Ejecución local

1. Instalar dependencias:

    ```bash
    make install
    ```

    O directamente con uv:

    ```bash
    uv sync
    ```

2. Levantar el servidor en modo desarrollo:

    ```bash
    make dev
    ```

    O usando uv:

    ```bash
    uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 3000
    ```

La aplicación queda disponible en:

- `http://localhost:3000`
- `http://localhost:3000/docs`

## Comandos útiles

- `make install` — sincroniza dependencias con uv
- `make dev` — arranca uvicorn en modo reload
- `make lint` — ejecuta Ruff (con autocorrección)
- `make format` — formatea el código con Ruff
- `make format-check` — verifica el formato
- `make clean` — elimina `.venv`, cachés y artefactos

## Pruebas automatizadas y cobertura

Para ejecutar la suite completa de pruebas (unitarias, integración, E2E y regresión) con reporte de cobertura:

```bash
uv run python -m pytest --cov=app --cov-report=term-missing -W ignore


## Ejecución con Docker Compose

### Requisitos

- Docker Desktop.
- Docker Compose.
- Archivo `.env` configurado a partir de `.env.example`.

### Construir e iniciar los servicios

docker compose up -d --build

### Consultar el estado de los servicios

docker compose ps

### Ejecutar las migraciones

docker compose exec api .venv/bin/alembic upgrade head

### Ejecutar los seeders de desarrollo

docker compose exec api .venv/bin/python -m app.infrastructure.seeders.seed

### Acceso a los servicios

- Swagger: http://localhost:3000/docs
- Adminer: http://localhost:8080
- PostgreSQL: db:5432 (red interna de Docker)

### Consultar registros

docker compose logs api
docker compose logs db
docker compose logs adminer

### Detener los servicios

docker compose stop

### Eliminar los contenedores conservando los datos

docker compose down

### Persistencia

PostgreSQL utiliza el volumen nombrado `postgres_data`,
que permite conservar los datos al eliminar y recrear
los contenedores.

No ejecutar `docker compose down -v` a menos que se
desee eliminar también los datos almacenados.

### Seguridad

Las credenciales se configuran mediante variables de entorno.
El archivo `.env` no debe incorporarse al repositorio ni
a la imagen Docker.

Los seeders con credenciales de demostración deben utilizarse
exclusivamente en entornos de desarrollo.
