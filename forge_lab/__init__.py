"""Validador de ejemplo: no ejecuta código ni autoriza operaciones reales."""

from collections.abc import Mapping

GATES = (
    "alcance", "plan", "implementacion", "qa", "publicacion"
)
STAGE = ("diagnostico",) + GATES


def validate_plan(data: Mapping) -> str:
    """Devuelve el último control aprobado de forma consecutiva.

    Un expediente ficticio contiene aprobaciones explícitas y referencias de
    evidencia. No comprueba identidades ni firmas y no es un control real de acceso.
    """
    if not isinstance(data, Mapping):
        raise ValueError("El expediente debe ser un objeto")
    if data.get("synthetic") is not True:
        raise ValueError("Solo se permiten ejemplos marcados como sintéticos")
    revision = data.get("revision")
    if type(revision) is not int or revision < 1:
        raise ValueError("Revisión inválida")
    approvals = data.get("approvals")
    if not isinstance(approvals, Mapping):
        raise ValueError("Aprobaciones inválidas")
    if set(approvals) - set(GATES):
        raise ValueError("Control desconocido")
    stage = STAGE[0]
    blocked = False
    for gate in GATES:
        entry = approvals.get(gate)
        if entry is None:
            blocked = True
            continue
        if blocked:
            raise ValueError("Controles fuera de secuencia")
        if not isinstance(entry, Mapping) or entry.get("approved") is not True:
            raise ValueError("La aprobación debe ser explícita")
        if entry.get("revision") != revision or type(entry.get("revision")) is not int:
            raise ValueError("La aprobación pertenece a otra revisión")
        for field in ("approver", "evidence"):
            if not isinstance(entry.get(field), str) or not entry[field].strip():
                raise ValueError("Falta aprobador o referencia de evidencia")
        if gate == "qa":
            results = data.get("tests")
            if not isinstance(results, list) or not results:
                raise ValueError("QA sin pruebas")
            ids = set()
            for result in results:
                if (
                    not isinstance(result, Mapping)
                    or result.get("status") != "PASS"
                    or not isinstance(result.get("id"), str)
                    or not result["id"].strip()
                    or not isinstance(result.get("evidence"), str)
                    or not result["evidence"].strip()
                ):
                    raise ValueError("Prueba sin resultado/evidencia de aceptación")
                if result["id"] in ids:
                    raise ValueError("ID de prueba duplicado")
                ids.add(result["id"])
        stage = gate
    return stage
