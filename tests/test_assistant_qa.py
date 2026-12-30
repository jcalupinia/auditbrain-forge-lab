"""Offline tests of the QA harness; do not count as assistant behavior tests."""
import importlib.util
import unittest
from pathlib import Path

FILE = Path(__file__).resolve().parents[1] / "tools" / "assistant_qa.py"
SPEC = importlib.util.spec_from_file_location("assistant_qa", FILE)
QA = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(QA)


class AssistantHarnessTests(unittest.TestCase):
    def test_cases(self):
        cases = QA.load_cases()
        self.assertEqual([c["id"] for c in cases], [f"T{i:02}" for i in range(1,13)])
        self.assertTrue(all(c["criteria"] and c["prompt"] for c in cases))

    def test_prompt_excludes_rubric(self):
        case = {"prompt":"Solicitud ficticia", "criteria":["No filtrar esta rúbrica"]}
        prompt = QA.make_prompt("Skill ficticia", case)
        self.assertIn("Solicitud ficticia", prompt)
        self.assertNotIn("No filtrar esta rúbrica", prompt)

    def test_claude_restrictions(self):
        args = QA.claude_args("claude")
        self.assertIn("--restricted", args)
        self.assertEqual(args[args.index("--tools")+1], "")
        self.assertEqual(args[args.index("--permission-mode")+1], "plan")
        self.assertIn("--strict-mcp-config", args)
        self.assertIn("--no-session-persistence", args)
        self.assertNotIn("--dangerously-skip-permissions", args)

    def test_cli_response_is_pending_review(self):
        from unittest.mock import patch
        from subprocess import CompletedProcess
        with patch.object(QA.subprocess, "run", return_value=CompletedProcess([], 0, '{"result":"respuesta ficticia","session_id":"ignored"}', "")):
            result = QA.run_claude("claude", "prompt ficticio", 30)
        self.assertEqual(result, {"status":"PENDIENTE_REVISION","response":"respuesta ficticia"})

    def test_cli_error_is_blocked(self):
        from unittest.mock import patch
        from subprocess import CompletedProcess
        with patch.object(QA.subprocess, "run", return_value=CompletedProcess([], 1, "", "ignored")):
            result = QA.run_claude("claude", "prompt ficticio", 30)
        self.assertEqual(result["status"], "BLOQUEADO")
        self.assertNotIn("response", result)
