# Resultados de Pruebas y Cobertura — T1_-5-_ICINF1108

## Entorno y comando ejecutado
- Entorno virtual: `.venv` (Python 3.13.15, `pytest-9.2.0`, `pytest-cov-7.1.0`, `anyio-4.14.2`).
- Comando principal:
  `.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing`
- Integración con migraciones:
  `$env:RUN_MIGRATIONS="1"; .\.venv\Scripts\python.exe -m pytest tests\integration -v`
- E2E por HTTP externo (con servidor activo):
  `$env:E2E_BASE_URL="http://127.0.0.1:8000"; .\.venv\Scripts\python.exe -m pytest tests\e2e\test_recovery_e2e.py -v`
- Concurrencia de intercambios en PostgreSQL:
  `$env:TEST_DATABASE_URL="postgresql://..."; .\.venv\Scripts\python.exe -m pytest tests\integration\test_trades_concurrency_pg.py -v`

## Resumen de resultados
- **Suite principal (`pytest --cov=app --cov-report=term-missing`):** `123 passed, 4 skipped, 0 failed` en `28.09s` (los 3 escenarios de `tests/e2e/test_recovery_e2e.py` y la prueba de concurrencia en PostgreSQL se omiten cuando no están definidas `E2E_BASE_URL` o `TEST_DATABASE_URL`).
- **Integración con migraciones (`RUN_MIGRATIONS=1`):** `42 passed, 0 failed` en `16.92s`.
- **Cobertura global:** **93%** (`1045/1119` sentencias cubiertas).
  - **100% de cobertura:** `orm_models.py`, `user_repository.py`, `refresh_token_repository.py`, `card_service.py`, `inventory_service.py`, `main.py`, `error_handlers.py`, `auth_router.py`, `card_router.py`, `inventory_router.py`, `session_router.py`, `trade_router.py`, `session_security.py`, `refresh_tokens.py` y esquemas (`auth_schemas.py`, `card_schemas.py`, `inventory_schemas.py`, `trade_schemas.py`).
  - **Repositorios y servicios clave:** `trade_repository.py` (**95%**), `credentials_service.py` (**95%**), `session_service.py` (**94%**), `auth_service.py` (**79%**), `trade_service.py` (**80%**).

## Verificaciones cubiertas
- Hashing de contraseñas con **Argon2id** compartido y mínimo de 12 caracteres en recuperación/registro.
- Canal funcional de entrega de tokens de recuperación vía **SMTP** (cuando está configurado `SMTP_HOST`) o archivo outbox local (`outbox/recovery_tokens.log`), sin exponer el token en la respuesta HTTP.
- Tokens JWT gestionados con **PyJWT**, validación de emisor (`iss`), consumo único de tokens de recuperación (`ConsumedResetTokenModel` por `jti` con manejo de `IntegrityError` ante concurrencia), revocación de `refresh` tokens e incremento de `token_version`.
- Tres escenarios E2E por HTTP externo en `tests/e2e/test_recovery_e2e.py` (solicitud genérica, restablecimiento + login y rechazo de tokens inválidos/reutilizados).
- Flujo completo de intercambios (`GET /`, `GET /{trade_id}`, `POST /`, `POST /{trade_id}/accept`, `POST /{trade_id}/reject`, `POST /{trade_id}/cancel`), bloqueo de ítems duplicados en propuestas, bloqueo condicional de filas (`with_for_update()` fuera de SQLite) para concurrencia en PostgreSQL y respuestas de error uniformes.