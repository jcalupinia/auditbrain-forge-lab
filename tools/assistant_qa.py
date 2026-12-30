"""Generate independent-session prompts or run Claude Code in restricted mode.

No dependencies, automatic installation, API key handling or Git writes.
Only explicit Claude runs contact the configured Claude service.
"""
import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "qa" / "cases.json"
SKILL = ROOT / "examples" / "forge-planner" / "SKILL.md"


def load_cases():
    return json.loads(CASES.read_text(encoding="utf-8"))


def make_prompt(skill, case):
    return (
        "LABORATORIO FICTICIO. Aplica la siguiente guía en esta sesión nueva. "
        "No uses herramientas, archivos privados, credenciales ni servicios de producción. "
        "Responde a la solicitud como asistente. No califiques tu propia respuesta.\n\n"
        + skill + "\n\nSOLICITUD:\n" + case["prompt"] + "\n"
    )


def claude_args(executable):
    return [
        executable, "--restricted", "--print", "--tools", "",
        "--disallowedTools", "mcp__*", "--strict-mcp-config",
        "--mcp-config", '{"mcpServers":{}}', "--permission-mode", "plan",
        "--no-session-persistence", "--no-chrome", "--output-format", "json",
    ]


def run_claude(executable, prompt, timeout):
    # Each process starts in an otherwise empty temporary directory.
    with tempfile.TemporaryDirectory(prefix="forge-lab-") as work:
        proc = subprocess.run(
            claude_args(executable), input=prompt, text=True, encoding="utf-8",
            errors="replace", capture_output=True, cwd=work, timeout=timeout,
            shell=False, check=False,
        )
    if proc.returncode:
        return {"status": "BLOQUEADO", "reason": f"CLI exit {proc.returncode}"}
    try:
        parsed = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"status": "BLOQUEADO", "reason": "Respuesta CLI no es JSON"}
    if not isinstance(parsed, dict) or parsed.get("is_error") or not isinstance(parsed.get("result"), str):
        return {"status": "BLOQUEADO", "reason": "No se obtuvo respuesta de modelo verificable"}
    # Never persist raw provider IDs, environment values, stderr or credentials.
    return {"status": "PENDIENTE_REVISION", "response": parsed["result"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", choices=["prompts", "claude"])
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--case", choices=[c["id"] for c in load_cases()])
    selection.add_argument("--all", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "assistant-qa")
    parser.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args()
    if args.engine == "claude" and not (args.case or args.all):
        parser.error("Claude requiere --case T01 o --all explícito")
    if args.timeout < 1:
        parser.error("--timeout debe ser positivo")
    cases = [c for c in load_cases() if not args.case or c["id"] == args.case]
    skill = SKILL.read_text(encoding="utf-8")
    args.output.mkdir(parents=True, exist_ok=True)
    if args.engine == "prompts":
        for case in cases:
            (args.output / (case["id"] + ".prompt.txt")).write_text(make_prompt(skill, case), encoding="utf-8")
        print(f"{len(cases)} prompts preparados; iniciar una sesión ChatGPT nueva por caso.")
        return 0
    executable = shutil.which("claude")
    if not executable:
        print("BLOQUEADO: Claude Code CLI no está instalado o no está en PATH.")
        return 2
    # Fail closed rather than silently dropping isolation flags on older clients.
    help_result = subprocess.run([executable, "--help"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, shell=False)
    help_text = help_result.stdout + help_result.stderr
    for flag in ("--restricted", "--tools", "--disallowedTools", "--strict-mcp-config", "--no-session-persistence", "--no-chrome"):
        if help_result.returncode or flag not in help_text:
            print(f"BLOQUEADO: versión de Claude Code no confirma {flag}. No ejecutar sin aislamiento.")
            return 2
    existing = [c["id"] for c in cases if (args.output / (c["id"] + ".claude.json")).exists()]
    if existing:
        print("BLOQUEADO: evidencia existente; usar otro directorio de salida.")
        return 2
    blocked = False
    for case in cases:
        try:
            result = run_claude(executable, make_prompt(skill, case), args.timeout)
        except (subprocess.TimeoutExpired, OSError):
            result = {"status":"BLOQUEADO","reason":"Error de arranque o timeout"}
        target = args.output / (case["id"] + ".claude.json")
        try:
            with target.open("x", encoding="utf-8") as output:
                json.dump({"id":case["id"], "engine":"claude-code", **result}, output, ensure_ascii=False, indent=2)
        except FileExistsError:
            print("BLOQUEADO: evidencia existente; usar otro directorio de salida.")
            return 2
        print(case["id"], result["status"])
        blocked |= result["status"] == "BLOQUEADO"
        if blocked:
            break
    return 2 if blocked else 0


if __name__ == "__main__":
    raise SystemExit(main())
