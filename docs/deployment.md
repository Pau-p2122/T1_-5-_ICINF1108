# Operación y despliegue institucional

## Revisión publicada y estado

Equipo ICINF1108-S2-G5; aplicación `tcg-marketplace-api`. Imagen pública GHCR `ghcr.io/pau-p2122/tcg-marketplace-api`, tag `9d7b6c3d49704d7be4bdf6594a0b126e6dfead77` (revisión reportada por el equipo). Dominio previsto: `https://tcg-marketplace-g5.inf.uct.cl`; confirmar URL efectiva en Kubero. CI y publicación exitosos según ejecución compartida. La aplicación fue creada, pero no presenta pods ni eventos; causa no determinada. No se ha verificado disponibilidad institucional. Solicitar revisión del operador, permisos y aprovisionamiento al docente; adjuntar evidencia sin secretos. La pauta 5.9 establece que el docente determina comprobación equivalente o reprogramación en incidencias institucionales.

## Configuración prevista

Puerto 3000, una réplica web, cero workers, HTTPS y redirección SSL, PostgreSQL 17.6 con almacenamiento persistente 8 GiB `csi-cephfs-sc`, usuario `tcg_user`, base `tcg_marketplace`. No exponer PostgreSQL públicamente. Usuario/grupo 10001, no escalado, raíz de solo lectura, sin capacidades adicionales. Health check `/health` (disponibilidad HTTP, no prueba de conexión a DB). Verificar que todos los campos quedaron efectivamente guardados.

Variables: `DATABASE_URL` con host del addon `tcg-marketplace-api-postgres` y contraseña del usuario de aplicación; `SECRET_KEY` y `JWT_SECRET_KEY` independientes; `JWT_ALGORITHM=HS256`, `ACCESS_TOKEN_MINUTES=15`, `REFRESH_TOKEN_DAYS=7`, `COOKIE_SECURE=true`, `CORS_ORIGINS` según orígenes autorizados. SMTP: `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`, `SMTP_TLS=true`, `SMTP_USER`, `SMTP_FROM`, `SMTP_PASSWORD` de aplicación. No usar credenciales de CI ni outbox en producción. Guardar secretos en mecanismo institucional autorizado. La exportación YAML contiene valores sensibles: nunca subirla sin sanitizar. Se reportó renovación de credenciales tras detectar exposición.

## Procedimiento manual de promoción

1. Confirmar checks verdes de main, publicación GHCR y SHA exacto; registrar digest del job publish.
2. Obtener aprobación del responsable autorizado y registrar quién promovió la revisión. El job deploy permanece deshabilitado; no afirmar aprobación automática de GitHub para una acción manual.
3. Configurar imagen y tag en Kubero; conservar volumen, variables y recursos.
4. Verificar pods web y PostgreSQL, eventos y registros. Abrir consola del pod API (no Git Bash local).
5. Ejecutar `cd /app` y `.venv/bin/python -m alembic upgrade head`; verificar `.venv/bin/python -m alembic current` y `heads`. Revisión local comprobada: `0fea645cba8e`.
6. Verificar HTTPS, `/health`, `/docs`, consultas de negocio, 401/403, login y correo de recuperación con cuenta de prueba. No exponer tokens en evidencia.
7. Crear un dato de prueba autorizado, reiniciar solamente la API y comprobar que persiste. Registrar fecha, SHA, resultado y responsable.

## Rollback

Ante fallo funcional, registrar eventos/logs y detener la promoción. Seleccionar el SHA/digest de una imagen anterior validada y compatible con el esquema actual; actualizar únicamente el tag de API. Conservar el volumen y secretos compatibles. Antes de revertir comprobar revisiones Alembic, compatibilidad de esquema y respaldo recuperable. Si la migración es incompatible, coordinar restauración o migración correctiva autorizada; no ejecutar downgrade destructivo ni borrar PostgreSQL. Verificar salud, consultas, autenticación y persistencia tras el rollback. Actualmente no hay una revisión institucional anterior comprobada; este procedimiento es planificado, no ejecutado.

## Incidencia abierta

- Aplicación en estado Iniciando; consola sin pod y contenedor MISSING; registros/eventos sin información útil.
- Se revisaron imagen, tag, variables de conexión, nombre de base y credenciales; se realizó reinicio y actualización. Continúa sin pods según reporte del equipo.
- Pendiente: revisión docente/administrador, aprovisionamiento, migraciones, HTTPS, SMTP y persistencia. La demostración local no sustituye automáticamente el requisito institucional.
