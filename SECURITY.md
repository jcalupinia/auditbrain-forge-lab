# Política de seguridad del laboratorio

- No incluir secretos, datos personales, documentación de clientes, información interna de empresas, archivos de producción ni historial de repositorios privados.
- Utilizar únicamente entradas sintéticas y fuentes públicas autorizadas.
- Las pruebas se ejecutan sin claves API, credenciales persistentes, conexiones de producción ni permisos de escritura de CI.
- No ejecutar código no revisado de contribuciones fuera del entorno aislado. Los cambios se proponen por pull request; no autorizan despliegues.
- Si detectas una vulnerabilidad, evita publicar detalles explotables o datos sensibles en issues públicos. Si el titular ha habilitado el reporte privado de vulnerabilidades de GitHub, utiliza ese canal. Si no está disponible, solicita al titular un canal privado sin publicar el hallazgo.
- Los controles del repositorio deben verificarse antes de considerarlo listo para pruebas externas; los archivos de política no activan las protecciones de GitHub.
