# TCG Marketplace API

API REST para gestionar cartas coleccionables, inventarios e intercambios entre usuarios. Proyecto Desarrollo de Backend · ICINF1108, equipo ICINF1108-S2-G5.

## Alcance y actores

El catálogo centralizado permite consultar cartas sin autenticación; los coleccionistas gestionan su inventario y proponen intercambios; los administradores mantienen el catálogo. Se busca evitar registros inconsistentes, intercambios duplicados y acceso no autorizado. La entrega se centra en el backend, no en el diseño de un frontend ni en procesamiento de pagos externos. Los criterios de aceptación incluyen persistencia, operaciones autorizadas, validaciones, transacciones y pruebas reproducibles.

## Tecnologías

Python 3.13, uv 0.13.10, FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL 17, SQLite para pruebas, pytest, Ruff, Docker Compose, Adminer 4, GitHub Actions, GHCR y Kubero UCT. Las dependencias Python se registran en `pyproject.toml` y `uv.lock`.

## Ejecución desde una copia limpia

```bash
git clone https://github.com/Pau-p2122/T1_-5-_ICINF1108.git
cd T1_-5-_ICINF1108
```

Crear `.env` copiando `.env.example` (`Copy-Item .env.example .env` en PowerShell o `cp .env.example .env` en Bash). Completar `POSTGRES_PASSWORD`, `SECRET_KEY` y `JWT_SECRET_KEY` con valores independientes generados localmente (`python -c "import secrets; print(secrets.token_hex(32))"`). Mantener `POSTGRES_USER=tcg_user`, `POSTGRES_DB=tcg_marketplace` y `COOKIE_SECURE=false` para HTTP local. Compose configura DATABASE_URL con el host interno `db`. No versionar `.env`.

```bash
docker compose up -d --build
docker compose ps
docker compose exec api .venv/bin/python -m alembic upgrade head
docker compose exec api .venv/bin/python -m alembic current
```

Solo en desarrollo aislado, ejecutar `docker compose exec api .venv/bin/python -m app.infrastructure.seeders.seed` para cargar datos de demostración. El seeder existente incluye cuentas de ejemplo; no ejecutarlo en producción. Para producción coordinar cuentas de prueba con credenciales nuevas por canal privado, registro normal para collector y creación controlada de un admin mediante procedimiento autorizado.

- Swagger: http://localhost:3000/docs
- OpenAPI: http://localhost:3000/openapi.json
- Salud: http://localhost:3000/health
- Adminer: http://localhost:8080 (PostgreSQL, servidor `db`, usuario y contraseña del `.env`, base `tcg_marketplace`).

```bash
docker compose logs api
docker compose logs db
docker compose stop
docker compose down
```

El volumen `postgres_data` conserva información al recrear la API. No usar `down -v` para una parada normal. Para demostrar persistencia, crear un registro de prueba, recrear la API y consultar el mismo registro.

## Arquitectura

- `app/main.py`: ensamblaje FastAPI, routers, CORS y manejo de errores.
- `app/presentation/routers/` y `schemas/`: contrato HTTP y DTOs; `dependencies.py` resuelve usuario y servicios; `session_security.py` gestiona cookies y CSRF.
- `app/application/services/`: casos de uso de cartas, inventario, intercambios, credenciales, sesiones y recuperación.
- `app/domain/`: entidades y excepciones.
- `app/infrastructure/`: motor, sesiones, modelos ORM, repositorios y seeders.
- `app/security/`: hashing, JWT y refresh tokens.
- `migrations/`: evolución del esquema. Diagramas: [DIAGRAMS.md](DIAGRAMS.md).

Ejemplo de recorrido: POST de carta → `card_router.py` → `require_roles("admin")` en `dependencies.py` → `CardService` → `card_repository.py` → ORM y PostgreSQL → `CardResponse`. Los errores se traducen a HTTP en la capa de presentación; el servicio de intercambios todavía utiliza algunas excepciones HTTP directamente, aspecto a mejorar.

## Contrato y autenticación

Prefijo `/api/v1`. Swagger y OpenAPI generados por FastAPI son la referencia de los esquemas y respuestas de la versión ejecutada.

| Recurso | Operaciones | Acceso |
|---|---|---|
| `/auth` | POST register, login, forgot-password, reset-password | Público |
| `/auth` | GET me; POST logout-all | Bearer JWT |
| `/auth` | POST refresh, logout | Cookie refresh y CSRF |
| `/cards/` | GET lista y GET por ID | Público |
| `/cards/` | POST; PUT y DELETE por ID | Admin |
| `/inventory/` | POST, GET me, GET por usuario, PATCH y DELETE por ítem | Autenticado, restricciones de propiedad/rol |
| `/trades/` | GET lista y detalle, POST creación, accept, reject, cancel | Autenticado, reglas de participación y estado |

El registro crea un collector. Login devuelve un access JWT y una cookie de refresh; para refresh/logout enviar las cookies y `X-CSRF-Token`. Refresh rota el token; logout revoca el refresh de la sesión, mientras el access existente puede durar hasta su expiración. La recuperación usa JWT de propósito exclusivo, expiración y consumo único; cambia el hash de contraseña, incrementa `token_version` e invalida sesiones anteriores. El envío usa SMTP cuando se configura y outbox local en caso contrario; este último no se usa en producción. El límite de solicitudes de recuperación utiliza memoria del proceso: no es un control distribuido.

`401` indica autenticación inválida o ausente; `403`, permiso insuficiente o CSRF inválido; `422`, datos inválidos; `404`, recurso inexistente; `409`, conflicto cuando corresponde. El catálogo utiliza `skip`, `limit`, filtros y orden; devuelve `total`, `limit`, `offset`, `items`.

## Calidad y pruebas

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked python -m pytest tests/unit -v
uv run --locked python -m pytest tests/integration -v -rs
uv run --locked python -m pytest --cov=app --cov-report=term-missing --cov-fail-under=85 -rs
```

En Windows, si `uv` no está en PATH, sustituir por `python -m uv`. Usar exclusivamente bases aisladas. La prueba de concurrencia requiere `TEST_DATABASE_URL` de PostgreSQL de pruebas. Los escenarios E2E requieren API HTTP real, correo de pruebas y variables `E2E_BASE_URL`, `E2E_MAIL_URL`, `E2E_ADMIN_EMAIL`, `E2E_ADMIN_PASSWORD`; ejecutar `uv run --locked python -m pytest tests/e2e -v -rs` en ese entorno. El workflow prepara automáticamente servicios, migraciones y administrador temporal. Nunca utilizar producción para pytest.

## CI/CD y despliegue

Workflow: [`.github/workflows/ci.yml`](.github/workflows/ci.yml). Push a main/Paula, PR a main y ejecución manual. Ruff bloqueante, pruebas con cobertura mínima 85%, integración PostgreSQL, Docker Build y E2E sobre la imagen construida. Los jobs específicos rechazan omisiones. Publicación GHCR desde main tras superar los controles; despliegue institucional manual, job deploy deshabilitado. La imagen se identifica por SHA, no por `latest`.

Revisión publicada reportada: `9d7b6c3d49704d7be4bdf6594a0b126e6dfead77`. Imagen: `ghcr.io/pau-p2122/tcg-marketplace-api:9d7b6c3d49704d7be4bdf6594a0b126e6dfead77`.

**Estado institucional:** aplicación creada en Kubero, pero sin pods disponibles; HTTPS, migraciones, SMTP y persistencia institucional aún no comprobados. No se declara despliegue operativo. Ver [guía de despliegue y rollback](docs/deployment.md), [retroalimentación](docs/retroalimentacion.md) y [resultados y evidencias](docs/test_results.md).

## Colaboración y fuentes

Integrantes coordinan catálogo/inventario/autenticación, intercambios/recuperación/pruebas e infraestructura/CI/CD. Consultar historial Git y PR para atribución concreta. Se utilizó asistencia de IA para orientación, configuración, pruebas y documentación; el equipo debe revisar y comprender el código. Referencias: documentación de FastAPI, SQLAlchemy, Alembic, Docker, GitHub Actions, Kubero y OWASP Forgot Password Cheat Sheet.
