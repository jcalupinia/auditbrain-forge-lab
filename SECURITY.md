# Política de seguridad del laboratorio

- No incluir secretos, datos personales, documentación de clientes, información interna de empresas, archivos de producción ni historial de repositorios privados.
- Utilizar únicamente datos generados sintéticamente y fuentes públicas autorizadas sin valores reales. Se prohíben archivos o valores derivados de datos reales, incluso anonimizados, redactados o seudonimizados. Los esquemas genéricos autorizados sin información confidencial pueden usarse como referencia.
- Las pruebas deterministas y el sandbox no necesitan claves API, credenciales ni conexiones externas; CI no tiene permisos de escritura. Las pruebas textuales optativas de asistentes usan únicamente perfiles de prueba autorizados, sin sistemas de producción. No guardar ni publicar credenciales ni respuestas brutas.
- No ejecutar código no revisado de contribuciones fuera del entorno aislado. Los cambios se proponen por pull request; no autorizan despliegues.
- Si detectas una vulnerabilidad, evita publicar detalles explotables o datos sensibles en issues públicos. Si el titular ha habilitado el reporte privado de vulnerabilidades de GitHub, utiliza ese canal. Si no está disponible, solicita al titular un canal privado sin publicar el hallazgo.
- Los controles del repositorio deben verificarse antes de considerarlo listo para pruebas externas; los archivos de política no activan las protecciones de GitHub.
