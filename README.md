# AuditBrain Forge Lab

Laboratorio público independiente para probar un método de planificación de aplicaciones mediante asistentes de IA.

**Alcance:** demostraciones ficticias, plantillas reutilizables y pruebas automatizadas de transiciones del plan. No es un sistema de producción. No se conecta a sistemas de producción, bases de datos ni infraestructura. Las pruebas deterministas son offline; las pruebas textuales explícitas de asistentes usan solo sus perfiles de prueba autorizados. No contiene código o historial procedente de repositorios privados.

## Pruebas locales

Requiere Python 3.11 o posterior. No necesita dependencias externas ni claves API.

```bash
python -m unittest discover -s tests -v
python -m forge_lab examples/plan_sintetico.json
```

El segundo comando valida un expediente ficticio. La validación impide en el modelo de ejemplo que un plan sin aprobaciones y evidencias habilite las fases siguientes. No autoriza ni ejecuta cambios reales.

## Pruebas con un asistente

La skill de ejemplo está en `examples/forge-planner/SKILL.md`. Léela de manera explícita en una sesión de prueba o instálala únicamente en un ámbito temporal autorizado. Sigue el protocolo V2 de [QA_EJECUCION.md](docs/QA_EJECUCION.md), con casos, repeticiones, brazo sin guía y guiones multivuelta. No usar documentos confidenciales, credenciales ni datos reales, incluso anonimizados. La V2 incluye un simulador determinista de acciones locales de nombre fijo; no ejecuta instalaciones, despliegues ni acciones reales de modelos.

## Versiones

La referencia V1 está preservada en el commit `c8d266f16dea167a4209bcb8a1b87a9e3ff4715c`. La especificación y los cambios V2 están descritos en [V2_CAMBIOS.md](docs/V2_CAMBIOS.md).

## Seguridad

Consultar [SECURITY.md](SECURITY.md) y [CONTROLES.md](docs/CONTROLES.md). La aprobación de un plan no equivale a autorización de ejecución ni de publicación.

No se ha seleccionado una licencia para el laboratorio. La decisión sobre permisos adicionales de reutilización queda a cargo del titular del repositorio.
