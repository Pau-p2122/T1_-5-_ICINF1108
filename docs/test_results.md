# Resultados y evidencias de validación

## Últimos resultados comunicados

- Ejecución local: 127 passed, 4 skipped, 23 warnings, 0 fallos. Las omisiones corresponden al entorno externo requerido; verificar resumen exacto con `-rs`.
- Integración de autenticación: 7 passed, 2 warnings.
- GitHub Actions tras merge a main: Code Quality, Automated Tests, PostgreSQL Integration Tests, Docker Build, End-to-End Tests y Publish Image to GHCR exitosos según captura. Deploy omitido intencionalmente.
- Cobertura: umbral 85% bloqueante; job exitoso. Porcentaje exacto final y conteos por nivel: extraer de logs, no inferir de una ejecución anterior.
- E2E: acceso/negocio/logout, recuperación mediante Mailpit y permisos. El workflow exige al menos tres casos y cero omisiones. Adjuntar resumen del job para acreditar conteos y aserciones.
- Seguridad local: UID/GID 10001, escritura en `/app` rechazada, capacidades y NoNewPrivs comprobados según reporte; `/health` HTTP 200 y SELECT 1 exitosos.
- Alembic local PostgreSQL: current y heads `0fea645cba8e`.
- Kubero: creado, sin pods; no se acredita operación institucional.

## Evidencias

Capturas en [evidencias/](evidencias/). Revisión publicada reportada: `9d7b6c3d49704d7be4bdf6594a0b126e6dfead77`. La captura previa de CI corresponde a la rama Paula; no atribuirla al merge. La evidencia de Kubero corresponde a la incidencia previa a la última corrección de configuración; añadir captura reciente si continúa el problema.

Para completar: guardar resumen de pytest/cobertura, resultados por nivel, digest de publicación, evidencia de fallo controlado y corrección, registros de incidencia y eventual demostración institucional. Ocultar credenciales, JWT, cookies y contenido de recuperación. GitHub Actions conserva logs; los artefactos Docker tienen retención limitada. No incluir exportaciones YAML con secretos.
