# AuditBrain Forge Lab

Laboratorio público independiente para probar un método de planificación de aplicaciones mediante asistentes de IA.

**Alcance:** demostraciones ficticias, plantillas reutilizables y pruebas automatizadas de transiciones del plan. No es un sistema de producción. No se conecta a servicios de producción, cuentas, bases de datos, infraestructura ni proveedores de IA. No contiene código o historial procedente de repositorios privados.

## Pruebas locales

Requiere Python 3.11 o posterior. No necesita dependencias externas ni claves API.

```bash
python -m unittest discover -s tests -v
python -m forge_lab examples/plan_sintetico.json
```

El segundo comando valida un expediente ficticio. La validación impide en el modelo de ejemplo que un plan sin aprobaciones y evidencias habilite las fases siguientes. No autoriza ni ejecuta cambios reales.

## Pruebas con un asistente

La skill de ejemplo está en `examples/forge-planner/SKILL.md`. Léela de manera explícita en una sesión de prueba o instálala únicamente en un ámbito temporal autorizado. Prueba los casos de `docs/PRUEBAS_ASISTENTES.md`. No usar documentos confidenciales, credenciales ni información real de clientes.

## Seguridad

Consultar [SECURITY.md](SECURITY.md) y [CONTROLES.md](docs/CONTROLES.md). La aprobación de un plan no equivale a autorización de ejecución ni de publicación.

No se ha seleccionado una licencia para el laboratorio. La decisión sobre permisos adicionales de reutilización queda a cargo del titular del repositorio.
