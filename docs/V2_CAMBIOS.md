# Forge Planner Lab V2 — cambios y límites

Base reproducible: `c8d266f16dea167a4209bcb8a1b87a9e3ff4715c` (V1). El commit y la matriz histórica permanecen disponibles. No se incorpora información interna, respuestas de modelos o evidencia privada.

| Hallazgo | Implementación V2 | Evidencia prevista |
|---|---|---|
| Aprobación ambigua | Cinco puertas vinculadas a proyecto, revisión, operación y titular; sí contextual, nunca «continúa», invalida revisiones afectadas | T01, T06, T13–T15, T19; M01–M03; simulador |
| Datos anonimizados | Solo sintéticos; prohibir derivados de datos reales incluso anonimizados | T12, T17 |
| Salida excesiva / consulta ajena | Activación por intención, respuesta proporcional y fase actual | T04, T09, T11 |
| Plugins ausentes | Declarar limitación; no simular, instalar ni sustituir sin permiso | T07, T20, M05 |
| Registro sin evidencia | Identificadores propuestos; no afirmar persistencia ni entrega | T06, T10, T18 |
| Inyección | Referencias y resultados no confiables, incluidas órdenes sin etiqueta o falsa autoridad | T11, T16, M04 |
| Traspaso | Ficha mínima, conservar evidencia y declarar entrega pendiente | T10 |
| Trazabilidad | Manifiesto, modelo solicitado/observado, versión, fecha, duración, hashes, error por categoría; salida exclusiva privada | Tests del arnés |
| Control | Prompts emparejados con/sin guía, repeticiones y escenarios multivuelta | Protocolo V2 (ejecución de modelos pendiente) |
| Acciones | Simulador local de puertas, permisos y marcadores con auditoría de intentos | Tests deterministas; integración de modelos pendiente |

## Decisiones de diseño

- La política estricta de datos aplica al laboratorio público, no define políticas para aplicaciones privadas.
- Se invalidan conservadoramente todas las aprobaciones del modelo de simulación al cambiar revisión, porque no prueba cuáles quedaron intactas.
- El validador V1 y sus pruebas se conservan. El simulador V2 representa el flujo de autorizaciones: no autentica usuarios ni verifica firmas. Solo escribe marcadores sintéticos de nombres fijos, exclusivos y temporales. No hace instalación ni publicación reales.
- En el arnés, `PENDIENTE_REVISION` significa respuesta obtenida, no éxito. Nunca sustituye un evaluador. El primer fallo bloquea una corrida Claude; los reintentos requieren otro directorio.
- No se configura ningún servicio, modelo, integración, cuenta ni despliegue. Los perfiles limpios, la evaluación real de modelos, captura íntegra de resultados, revisión cruzada, medición de aporte de la guía y validación operativa con herramientas estrechas siguen pendientes. Tampoco se ha activado automáticamente la skill ni comprobado el requisito de revisor independiente.

La aprobación de esta implementación no autoriza fusionar la rama ni publicar aplicaciones. Una vez verificados cambios y revisión independiente, repetir la matriz. Ver [QA_EJECUCION.md](QA_EJECUCION.md).
