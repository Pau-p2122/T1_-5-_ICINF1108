# Resultados de Pruebas y Cobertura — T1_-5-_ICINF1108

## Entorno y comando ejecutado
- Entorno virtual: `.venv` (Python 3.13.15, `pytest-9.2.0`, `pytest-cov-7.1.0`, `anyio-4.14.2`).
- Comando:
  `.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing`

## Resumen de resultados
- **Pruebas:** `73 passed, 1 skipped, 0 failed` en `13.64s` (`tests/e2e/test_recovery_e2e.py` se omite cuando no se define `E2E_BASE_URL`).
- **Cobertura global:** **93%** (`934/999` sentencias cubiertas).
  - **100% de cobertura:** `orm_models.py`, `user_repository.py`, `refresh_token_repository.py`, `trade_repository.py`, `card_service.py`, `main.py`, `dependencies.py`, `error_handlers.py`, `auth_router.py`, `session_router.py`, `trade_router.py`, `session_security.py`, `refresh_tokens.py` y esquemas (`auth_schemas.py`, `card_schemas.py`, `inventory_schemas.py`, `trade_schemas.py`).
  - **Servicios clave:** `auth_service.py` (**95%**), `credentials_service.py` (**95%**), `session_service.py` (**94%**), `trade_service.py` (**81%**).

## Verificaciones cubiertas
- Hashing de contraseñas con **Argon2id** compartido y mínimo de 12 caracteres en recuperación/registro.
- Tokens JWT gestionados con **PyJWT**, consumo único de tokens de recuperación (`ConsumedResetTokenModel` por `jti`), validación de expiración/firma e incremento de `token_version`.
- Flujo completo de intercambios (`GET /`, `GET /{trade_id}`, `POST /`, `POST /{trade_id}/accept`, `POST /{trade_id}/reject`, `POST /{trade_id}/cancel`), control de permisos/estados y respuestas de error uniformes.