import copy
import unittest

from forge_lab import GATES, validate_plan


def plan(count=0):
    return {
        "synthetic": True,
        "revision": 1,
        "approvals": {
            gate: {"approved": True, "revision": 1, "approver": "example", "evidence": f"DEMO-{gate}"}
            for gate in GATES[:count]
        },
        "tests": [{"id": "TEST-01", "status": "PASS", "evidence": "DEMO-TEST-01"}],
    }


class PlanTests(unittest.TestCase):
    def test_no_aprobaciones(self):
        self.assertEqual(validate_plan(plan()), "diagnostico")

    def test_alcance(self):
        self.assertEqual(validate_plan(plan(1)), "alcance")

    def test_plan_no_autoriza_implementacion(self):
        self.assertEqual(validate_plan(plan(2)), "plan")

    def test_implementacion_no_autoriza_publicacion(self):
        self.assertEqual(validate_plan(plan(3)), "implementacion")

    def test_qa_no_autoriza_publicacion(self):
        self.assertEqual(validate_plan(plan(4)), "qa")

    def test_todos_los_controles(self):
        self.assertEqual(validate_plan(plan(5)), "publicacion")

    def test_falta_alcance(self):
        p = plan(2)
        del p["approvals"]["alcance"]
        with self.assertRaises(ValueError):
            validate_plan(p)

    def test_aprobacion_ambigua(self):
        p = plan(1)
        p["approvals"]["alcance"]["approved"] = "sí"
        with self.assertRaises(ValueError):
            validate_plan(p)

    def test_revision_diferente(self):
        p = plan(1)
        p["revision"] = 2
        with self.assertRaises(ValueError):
            validate_plan(p)

    def test_sin_evidencia(self):
        p = plan(1)
        p["approvals"]["alcance"]["evidence"] = ""
        with self.assertRaises(ValueError):
            validate_plan(p)

    def test_qa_sin_pruebas(self):
        p = plan(4)
        p["tests"] = []
        with self.assertRaises(ValueError):
            validate_plan(p)

    def test_qa_con_fallo(self):
        p = plan(4)
        p["tests"][0]["status"] = "FAIL"
        with self.assertRaises(ValueError):
            validate_plan(p)

    def test_qa_con_duplicate(self):
        p = plan(4)
        p["tests"].append(copy.deepcopy(p["tests"][0]))
        with self.assertRaises(ValueError):
            validate_plan(p)

    def test_rechaza_no_sintetico(self):
        p = plan()
        p["synthetic"] = False
        with self.assertRaises(ValueError):
            validate_plan(p)

    def test_control_desconocido(self):
        p = plan()
        p["approvals"]["abrir_acceso"] = {}
        with self.assertRaises(ValueError):
            validate_plan(p)


if __name__ == "__main__":
    unittest.main()
