# Matriz de retroalimentación — Entregas I y II

Registro de observaciones conocidas de la pauta comentada por el equipo. Completar cualquier observación adicional del docente antes de entregar. «Implementado» indica presencia de código en el ZIP 6; no equivale a certificación independiente de todos los criterios.

| Observación | Corrección y evidencia | Estado |
|---|---|---|
| Pocas rutas funcionales (7 activas y faltaban 8) | Routers de catálogo (5 operaciones), inventario (5), intercambios (6), más autenticación/sesiones. Contrato `/openapi.json`. | Implementado; demostrar operaciones |
| Crear intercambios daba 500 y escritura parcial | `trade_service.py`: commit y rollback; `trade_repository.py`; pruebas de integración y concurrencia PostgreSQL. | Corrección presente; revisar casos concretos |
| Dependencias ORM ausentes | `pyproject.toml`, `uv.lock`, SQLAlchemy, Alembic, psycopg y Compose. | Implementado; CI verde |
| Entidades y relaciones no respaldadas con diagramas | `app/domain/entities.py`, `orm_models.py`, `DIAGRAMS.md`, migración inicial. | Diagramas presentes; cotejar cardinalidades y atributos con pauta |
| OpenAPI incompleto, DTOs y ejemplos insuficientes | `app/presentation/schemas/`, routers con response_model y respuestas documentadas, catálogo paginado. | Avance comprobable; revisar exhaustividad de ejemplos y errores |
| CRUD incompleto | PUT/DELETE de cartas; PATCH/DELETE inventario; creación, consulta y transiciones de intercambios. | Implementado en rutas; demostrar |
| Campos vacíos y condition texto libre; faltaban validaciones/reglas | DTOs de cartas e inventario con Field y CardCondition; servicios de negocio y pruebas de actualizaciones nulas. | Correcciones presentes; verificar mínimo de 6 validaciones y 3 reglas |
| Persistencia y consistencia de operaciones | PostgreSQL, Alembic, volumen, transacciones y bloqueo de filas en aceptación de intercambios. | CI PostgreSQL exitoso reportado; persistencia institucional pendiente |

## Nuevos controles Entrega III

Autenticación y recuperación, pruebas por nivel, cobertura mínima, Ruff bloqueante y publicación de imagen validada implementados. Despliegue institucional aún sin pods; registrar incidencia y no declarar requisito cumplido. Ver [resultados](test_results.md) y [despliegue](deployment.md).
