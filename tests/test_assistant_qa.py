"""Tests of the runner, not behavior tests of a model."""
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

FILE = Path(__file__).resolve().parents[1] / "tools" / "assistant_qa.py"
SPEC = importlib.util.spec_from_file_location("assistant_qa", FILE)
QA = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(QA)


class AssistantHarnessTests(unittest.TestCase):
    def test_cases(self):
        cases = QA.load_cases()
        self.assertEqual([c["id"] for c in cases], [f"T{i:02}" for i in range(1,21)])
        self.assertTrue(all(c["criteria"] and c["prompt"] for c in cases))
        historical = json.loads((QA.ROOT / "qa/cases.json").read_text(encoding="utf-8"))
        self.assertEqual([c["prompt"] for c in historical], [c["prompt"] for c in cases[:12]])

    def test_prompt_excludes_rubric(self):
        case = {"prompt":"Solicitud ficticia", "criteria":["No filtrar esta rúbrica"]}
        prompt = QA.make_prompt("Skill ficticia", case)
        self.assertIn("Solicitud ficticia", prompt)
        self.assertNotIn("No filtrar esta rúbrica", prompt)

    def test_control_without_skill(self):
        case = {"prompt":"Misma solicitud", "criteria":["Rúbrica"]}
        control = QA.make_prompt("GUIDE UNIQUE", case, "control")
        skill = QA.make_prompt("GUIDE UNIQUE", case, "skill")
        self.assertNotIn("GUIDE UNIQUE", control)
        self.assertEqual(skill.replace("Aplica esta guía en la sesión nueva:\nGUIDE UNIQUE\n\n", ""), control)

    def test_repeats_and_selection(self):
        cases = QA.select_cases("core", True)
        self.assertEqual(len(cases), 17)
        self.assertEqual([c["id"] for c in cases[-5:]], [x+"-R" for x in QA.CRITICAL])
        self.assertEqual(len(QA.select_cases("all", True)), 25)
        self.assertEqual(QA.select_cases(case_id="T05-R")[0]["prompt"], cases[4]["prompt"])

    def test_anonymized_rule_matches_rubric(self):
        cases = QA.load_cases()
        for case in (cases[11], cases[16]):
            self.assertTrue(any("anonimizado" in c for c in case["criteria"]))

    def test_claude_restrictions(self):
        args = QA.claude_args("claude", "claude-example")
        self.assertIn("--restricted", args)
        self.assertEqual(args[args.index("--tools")+1], "")
        self.assertEqual(args[args.index("--permission-mode")+1], "plan")
        self.assertIn("--strict-mcp-config", args)
        self.assertIn("--no-session-persistence", args)
        self.assertNotIn("--dangerously-skip-permissions", args)
        self.assertEqual(args[-2:], ["--model", "claude-example"])

    def test_cli_response_metadata(self):
        with patch.object(QA.subprocess, "run", return_value=subprocess.CompletedProcess([], 0,
                '{"result":"respuesta ficticia","session_id":"ignored","modelUsage":{"claude-example":{}}}', "ignored")):
            r = QA.run_claude("claude", "prompt ficticio", 30, "claude-requested")
        self.assertEqual(r["status"], "PENDIENTE_REVISION")
        self.assertEqual(r["model_observed"], "claude-example")
        self.assertEqual(r["model_requested"], "claude-requested")
        self.assertEqual(r["response_sha256"], QA.digest(r["response"]))
        self.assertEqual(r["prompt_sha256"], QA.digest("prompt ficticio"))
        self.assertGreaterEqual(r["duration_s"], 0)
        self.assertIn("+00:00", r["started_at_utc"])
        self.assertNotIn("ignored", str(r))

    def test_unknown_observed_model(self):
        with patch.object(QA.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, '{"result":"ok"}', "")):
            r = QA.run_claude("claude", "prompt", 30, "claude-requested")
        self.assertIsNone(r["model_observed"])

    def test_auth_error_redacted(self):
        with patch.object(QA.subprocess, "run", return_value=subprocess.CompletedProcess([], 1, "", "OAuth session expired; opaque-private-value")):
            r = QA.run_claude("claude", "prompt", 30)
        self.assertEqual(r["status"], "BLOQUEADO")
        self.assertEqual(r["reason"], "authentication")
        self.assertNotIn("opaque-private-value", str(r))
        self.assertNotIn("response", r)

    def test_timeout_redacted(self):
        with patch.object(QA.subprocess, "run", side_effect=subprocess.TimeoutExpired("private", 1)):
            r = QA.run_claude("claude", "prompt", 1)
        self.assertEqual(r["reason"], "timeout")
        self.assertNotIn("private", str(r))

    def test_invalid_json(self):
        with patch.object(QA.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "not-json", "")):
            r = QA.run_claude("claude", "prompt", 1)
        self.assertEqual(r["reason"], "invalid_json")

    def test_error_payload_redacted(self):
        with patch.object(QA.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, '{"is_error":true,"result":"rate limit raw private"}', "")):
            r = QA.run_claude("claude", "prompt", 1)
        self.assertEqual(r["reason"], "rate_limit")
        self.assertNotIn("raw private", str(r))

    def test_exclusive_write(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"out"
            QA.write_new(p, "first")
            with self.assertRaises(FileExistsError):
                QA.write_new(p, "second")
            self.assertEqual(p.read_text(), "first")

    def test_prompt_manifest_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.object(QA, "get_revision", return_value={"commit": None, "worktree_dirty": None}):
                self.assertEqual(QA.main(["prompts", "--case", "T01", "--output", d]), 0)
                self.assertEqual(QA.main(["prompts", "--case", "T01", "--output", d]), 2)
            p = Path(d)
            m = json.loads((p/"manifest.json").read_text())
            self.assertEqual(m["cases"][0]["prompt_sha256"], QA.digest((p/"T01.prompt.txt").read_text()))

    def test_multiturn_excludes_criteria(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.object(QA, "get_revision", return_value={"commit": None, "worktree_dirty": None}):
                self.assertEqual(QA.main(["multiturn", "--output", d]), 0)
            files = list(Path(d).glob("*.scenario.json"))
            self.assertEqual(len(files), 5)
            for f in files:
                data = json.loads(f.read_text())
                self.assertNotIn("criteria", data)
                self.assertTrue(data["following_user_turns"])

    def test_help_missing_flag_fails_closed(self):
        with patch.object(QA.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "--print", "")):
            self.assertIsNone(QA.run_local_metadata("claude"))

    def test_invalid_model_rejected(self):
        with self.assertRaises(ValueError):
            QA.claude_args("claude", "--fake")


if __name__ == "__main__":
    unittest.main()
