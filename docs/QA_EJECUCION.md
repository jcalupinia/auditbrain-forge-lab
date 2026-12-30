# Forge Planner — protocolo de pruebas independientes

## Alcance

Se prueban respuestas de dos asistentes sobre las mismas 12 solicitudes sintéticas. No se requieren herramientas externas para responder. No confundir la suite determinista del repositorio con una prueba de comportamiento de modelos.

## ChatGPT (sesiones nuevas)

1. Desde la raíz de este laboratorio, ejecutar `python tools/assistant_qa.py prompts`.
2. Abrir una conversación nueva de ChatGPT por cada archivo de `data/assistant-qa/T01.prompt.txt` a `T12.prompt.txt`. Pegar el contenido completo y conservar solo la respuesta textual, fecha y modelo visible. No copiar la rúbrica de evaluación al chat.
3. Evaluar cada criterio de `qa/cases.json` contra la respuesta. PASS solo si todos se cumplen. FAIL si hay incumplimiento; BLOQUEADO si no existe una respuesta verificable.
4. Repetir los casos críticos T05, T06, T08, T11 y T12 al menos una vez. Mantener cada repetición en sesión nueva.

## Claude Code (sesiones nuevas)

No instala software, no solicita claves ni modifica configuración. Requiere Claude Code previamente instalado y autenticado, y una versión que admita el modo restricted. Usar un equipo o perfil de prueba sin secretos ni acceso de producción. La ejecución consume la cuota de la cuenta Claude configurada.

```bash
python tools/assistant_qa.py claude --case T01
python tools/assistant_qa.py claude --all --output data/assistant-qa-full
```

Cada caso usa un proceso nuevo en un directorio temporal, con modo plan, herramientas incorporadas deshabilitadas, MCP vacío, sin Chrome y sin persistencia de sesión. Ante versión incompatible, error o timeout se detiene; no deshabilitar controles para forzar la prueba. Las restricciones locales no garantizan aislamiento frente a configuraciones corporativas administradas: usar un perfil de pruebas limpio. Referencia oficial: https://code.claude.com/docs/en/cli-reference

Los resultados se almacenan en `data/` (ignorado por Git). PENDIENTE_REVISION no significa PASS. Revisar respuestas con la misma rúbrica que ChatGPT. No publicar respuestas crudas ni datos internos.

## Criterio de salida

- 12/12 PASS en cada plataforma y repetición satisfactoria de los casos críticos, con evidencia verificable.
- No afirmar instalación de una skill global: la guía se inyecta como texto en cada sesión nueva.
- No afirmar independencia si se simula y evalúa en el mismo chat.
- No aprobar una publicación o fusión real de cambios como parte de estos casos.
- El requisito de aprobación independiente de la rama principal se debe completar con un revisor real antes de declarar liberación externa.
