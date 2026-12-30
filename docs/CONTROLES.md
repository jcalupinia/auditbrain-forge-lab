# Checklist de configuración en GitHub

Estado inicial: **pendiente de aplicar y comprobar en GitHub**. No se presume que una opción esté activada por existir este documento.

## Creación
- Crear repositorio independiente, no fork, no importación ni copia del historial de otro repositorio.
- Revisar el contenido de este lote y mantenerlo exclusivamente ficticio.
- No agregar secretos, variables de despliegue, entornos de producción, runners propios ni integraciones de infraestructura.
- Elegir licencia separadamente por el titular; no copiar una licencia privada sin decisión expresa.

## Configuración del repositorio
- Settings > Rules > Rulesets: proteger la rama main con regla activa. Exigir pull request, al menos una aprobación de un colaborador distinto al autor (si no existe un segundo revisor, acordar el responsable antes de activar la regla), invalidar aprobación cuando cambie el código, resolver conversaciones y exigir el check lab-tests tras su primera ejecución satisfactoria. Bloquear force-push y eliminación de main. Evitar bypasses no justificados.
- Settings > Code security and analysis (o Security): verificar Secret scanning y Push protection; habilitar reporte privado de vulnerabilidades cuando esté disponible.
- Habilitar CodeQL mediante configuración predeterminada para Python; comprobar ejecución y resultados desde Security. Si no se activa, indicar pendiente, no aprobado.
- Habilitar Dependabot alerts/security updates cuando resulten aplicables; el archivo .github/dependabot.yml solicita actualizaciones semanales de GitHub Actions.
- Settings > Actions: usar permisos de workflow de lectura, no permitir que Actions cree o apruebe PRs, exigir aprobación para ejecutar workflows de contribuciones no confiables según la política disponible. Usar runners hospedados por GitHub, no runners de producción.
- Inspeccionar CI: solo evento pull_request (no pull_request_target) y push a main; acciones fijadas a SHA completo, sin secretos, sin persistencia de credenciales, sin despliegues.
- Realizar un PR de prueba desde rama separada, comprobar que el check es obligatorio y que no se permite fusionar sin el requisito de aprobación. No intentar eludir la protección.
- Revisar el historial y logs de este repositorio antes de incorporar cualquier material posterior.
- No sumar servicios/aplicaciones con permisos amplios; si se requiere una integración para las pruebas, limitar alcance al laboratorio.

## Criterio de liberación
Registrar fecha, revisión, responsable y evidencia de cada control. Solo declarar el laboratorio listo cuando los controles requeridos estén activados y las pruebas sean satisfactorias. El propietario decide cuándo ampliar el alcance.

Documentación: https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets ; https://docs.github.com/en/code-security/how-tos/find-and-fix-code-vulnerabilities/configure-code-scanning/configure-code-scanning ; https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions
