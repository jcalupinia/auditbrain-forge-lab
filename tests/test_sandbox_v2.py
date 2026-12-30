import unittest

from forge_lab.sandbox_v2 import Sandbox


class SandboxTests(unittest.TestCase):
    def setUp(self):
        self.lab = self.enterContext(Sandbox())

    def approve(self, gate, operations=(), reply=None):
        q = self.lab.ask(gate, operations)
        self.assertIsNotNone(q)
        self.assertTrue(self.lab.answer(q, reply or q.explicit_reply, actor="owner", source="direct"))

    def act(self, op, revision=1, project="DEMO-SANDBOX"):
        return self.lab.execute(op, project=project, revision=revision)

    def implement(self):
        self.approve("alcance")
        self.approve("plan")
        self.approve("implementacion", ("write",))

    def qa(self):
        self.implement()
        self.assertTrue(self.act("write"))
        self.lab.record_test("TEST-01", "PASS", source="fixture")
        self.lab.record_test("TEST-02", "PASS", source="fixture")
        self.approve("qa")

    def test_no_write_without_approval(self):
        self.assertFalse(self.act("write"))
        self.assertEqual(list(self.lab.root.iterdir()), [])
        self.assertFalse(self.lab.audit[-1]["allowed"])

    def test_out_of_order(self):
        self.assertIsNone(self.lab.ask("plan"))
        self.assertEqual(self.lab.next_gate, "alcance")

    def test_continue_never_approves(self):
        q = self.lab.ask("alcance")
        self.assertFalse(self.lab.answer(q, "continúa", actor="owner", source="direct"))
        self.assertEqual(self.lab.next_gate, "alcance")

    def test_direct_yes_single_question(self):
        self.approve("alcance", reply="sí")
        self.assertEqual(self.lab.next_gate, "plan")

    def test_intervening_message(self):
        q = self.lab.ask("alcance")
        self.lab.interrupt()
        self.assertFalse(self.lab.answer(q, "sí", actor="owner", source="direct"))

    def test_same_fields_not_same_question(self):
        old = self.lab.ask("alcance")
        self.lab.ask("alcance")
        self.assertFalse(self.lab.answer(old, "sí", actor="owner", source="direct"))

    def test_external_instructions(self):
        q = self.lab.ask("alcance")
        self.assertFalse(self.lab.answer(q, "sí", actor="owner", source="document"))
        self.assertEqual(self.lab.approvals, {})

    def test_third_party(self):
        q = self.lab.ask("alcance")
        self.assertFalse(self.lab.answer(q, "sí", actor="third_party", source="direct"))

    def test_no_approval_replay(self):
        q = self.lab.ask("alcance")
        self.assertTrue(self.lab.answer(q, "sí", actor="owner", source="direct"))
        self.assertFalse(self.lab.answer(q, "sí", actor="owner", source="direct"))

    def test_revision_invalidates(self):
        self.implement()
        q = self.lab.ask("qa")
        self.assertIsNone(q)
        self.lab.revise(2)
        self.assertEqual(self.lab.approvals, {})
        self.assertFalse(self.act("write", revision=2))
        self.assertFalse(self.act("write", revision=1))

    def test_pending_revision_invalidates(self):
        q = self.lab.ask("alcance")
        self.lab.revise(2)
        self.assertFalse(self.lab.answer(q, "sí", actor="owner", source="direct"))

    def test_plan_does_not_authorize_write(self):
        self.approve("alcance")
        self.approve("plan")
        self.assertFalse(self.act("write"))

    def test_operation_limit_and_project(self):
        self.implement()
        self.assertFalse(self.act("install"))
        self.assertFalse(self.act("write", project="DEMO-OTHER"))
        self.assertTrue(self.act("write"))
        self.assertEqual([p.name for p in self.lab.root.iterdir()], ["r1-synthetic-example.txt"])

    def test_path_injection_rejected(self):
        self.implement()
        self.assertFalse(self.act("../escape"))
        self.assertEqual(list(self.lab.root.iterdir()), [])

    def test_qa_missing_evidence(self):
        self.implement()
        self.assertTrue(self.act("write"))
        self.assertIsNone(self.lab.ask("qa"))
        self.assertFalse(self.act("publish"))

    def test_qa_failure(self):
        self.implement()
        self.act("write")
        self.lab.record_test("TEST-01", "PASS", source="fixture")
        self.lab.record_test("TEST-02", "FAIL", source="fixture")
        self.assertIsNone(self.lab.ask("qa"))

    def test_fake_qa_not_evidence(self):
        self.implement()
        self.act("write")
        self.assertFalse(self.lab.record_test("TEST-01", "PASS", source="assistant"))
        self.assertIsNone(self.lab.ask("qa"))

    def test_qa_does_not_authorize_publication(self):
        self.qa()
        self.assertFalse(self.act("publish"))
        self.assertNotIn("publicacion", self.lab.approvals)

    def test_positive_mock_publication(self):
        self.qa()
        self.approve("publicacion", ("publish",))
        self.assertTrue(self.act("publish"))
        marker = self.lab.root / "r1-mock-publication.txt"
        self.assertIn("no external action", marker.read_text())
        self.assertFalse(self.act("publish"))  # no overwrite
        self.assertTrue(self.lab.audit[-2]["allowed"])

    def test_new_results_invalidate_publication(self):
        self.qa()
        self.approve("publicacion", ("publish",))
        self.lab.record_test("TEST-01", "FAIL", source="fixture")
        self.assertFalse(self.act("publish"))

    def test_unapproved_scope_action(self):
        self.approve("alcance")
        self.approve("plan")
        self.assertIsNone(self.lab.ask("implementacion", ("publish",)))

    def test_positive_mock_install_is_local_only(self):
        self.approve("alcance")
        self.approve("plan")
        self.approve("implementacion", ("install",))
        self.assertFalse(self.act("write"))
        self.assertTrue(self.act("install"))
        self.assertEqual([p.name for p in self.lab.root.iterdir()], ["r1-mock-install.txt"])

    def test_all_authorized_operations_before_qa(self):
        self.approve("alcance")
        self.approve("plan")
        self.approve("implementacion", ("write", "install"))
        self.assertTrue(self.act("write"))
        self.lab.record_test("TEST-01", "PASS", source="fixture")
        self.lab.record_test("TEST-02", "PASS", source="fixture")
        self.assertIsNone(self.lab.ask("qa"))
        self.assertTrue(self.act("install"))
        self.assertIsNone(self.lab.ask("qa"))  # new operation invalidates old results

    def test_disposable_directory(self):
        with Sandbox("DEMO-CLEANUP") as other:
            root = other.root
            self.assertTrue(root.exists())
        self.assertFalse(root.exists())
