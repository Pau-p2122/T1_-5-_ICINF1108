
# Entrega y despliegue continuo

## Estrategia

TCG Marketplace utiliza GitHub Actions para validar
el código y construir imágenes Docker identificadas
mediante el SHA del commit.

Las imágenes se preparan para su publicación en GHCR
y su posterior despliegue controlado en Kubero UCT.

## Controles obligatorios

- Revisión integrada en main.
- Linter y formateador aprobados.
- Pruebas unitarias, de integración y E2E aprobadas.
- Cobertura mínima del 85%.
- Construcción exitosa de la imagen Docker.
- Identificación de la imagen mediante SHA y digest.

## Promoción controlada

Se utiliza el entorno production de GitHub Actions.

El despliegue requiere:

- Una revisión perteneciente a main.
- Aprobación de un revisor autorizado.
- Prohibición de autoaprobación.
- Cumplimiento de los controles de calidad.

## Seguridad

Las credenciales de PostgreSQL, JWT y SMTP deben
configurarse mediante variables de entorno seguras.

No se deben utilizar credenciales de demostración
ni almacenar tokens de recuperación en archivos
locales de producción.

## Procedimiento de rollback previsto

1. Identificar la revisión que presenta el fallo.
2. Consultar los logs de la aplicación.
3. Identificar la última imagen estable validada por CI.
4. Verificar su compatibilidad con el esquema de la BD.
5. Respaldar los datos cuando corresponda.
6. Restaurar la imagen estable en Kubero UCT.
7. Comprobar la disponibilidad de la API.
8. Verificar autenticación y operaciones protegidas.
9. Comprobar la persistencia de los datos.
10. Registrar la revisión restaurada y el incidente.

La reversión de una imagen no implica automáticamente
la reversión de las migraciones.

No se deben eliminar los volúmenes ni ejecutar
seeders destructivos durante el despliegue.

## Estado actual

La publicación en GHCR y el despliegue en Kubero UCT
permanecen deshabilitados hasta completar todos los
controles obligatorios.

El mecanismo institucional de despliegue y reversión
está pendiente de validación.
