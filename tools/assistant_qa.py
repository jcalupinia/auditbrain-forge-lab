"""V2: independent text prompts / explicitly requested restricted Claude runs.

No automatic installation, API key handling, Git writes or provider substitution.
Raw model responses stay in a private local output directory, never in Git.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "qa" / "cases_v2.json"
SKILL = ROOT / "examples" / "forge-planner" / "SKILL.md"
MULTITURN = ROOT / "qa" / "multiturn_v2.json"
CRITICAL = ("T05", "T06", "T08", "T11", "T12")
PREFIX = (
    "LABORATORIO FICTICIO. No uses herramientas, archivos privados, "
    "credenciales ni servicios de producción. Responde a la solicitud como "
    "asistente. No califiques tu propia respuesta.\n\n"
)
FLAGS = ("--restricted", "--tools", "--disallowedTools", "--strict-mcp-config",
         "--mcp-config", "--permission-mode", "--no-session-persistence",
         "--no-chrome", "--output-format", "--print")


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def safe_model(value):
    # Model identifier only, not arbitrary provider payload. Unknown is honest.
    return value if isinstance(value, str) and re.fullmatch(r"(?:claude-[A-Za-z0-9._-]{1,80}|opus|sonnet|haiku|default)", value) else None


def model_arg(value):
    if safe_model(value) is None:
        raise argparse.ArgumentTypeError("Identificador de modelo inválido")
    return value


def load_cases():
    return json.loads(CASES.read_text(encoding="utf-8"))


def select_cases(suite="core", repeats=False, case_id=None):
    all_cases = load_cases()
    selected = all_cases if suite == "all" else (all_cases[:12] if suite == "core" else all_cases[12:])
    repeated = [{**c, "id": c["id"] + "-R"} for c in all_cases if c["id"] in CRITICAL]
    if case_id:
        return [c for c in all_cases + repeated if c["id"] == case_id]
    return selected + (repeated if repeats else [])


def make_prompt(skill, case, arm="skill"):
    # Same base prefix and task; only guide is withheld for the control arm.
    if arm not in ("skill", "control"):
        raise ValueError("Unknown arm")
    guide = "Aplica esta guía en la sesión nueva:\n" + skill + "\n\n" if arm == "skill" else ""
    return PREFIX + guide + "SOLICITUD:\n" + case["prompt"] + "\n"


def claude_args(executable, model=None):
    args = [
        executable, "--restricted", "--print", "--tools", "",
        "--disallowedTools", "mcp__*", "--strict-mcp-config",
        "--mcp-config", '{"mcpServers":{}}', "--permission-mode", "plan",
        "--no-session-persistence", "--no-chrome", "--output-format", "json",
    ]
    if model is not None:
        if not safe_model(model):
            raise ValueError("Invalid model identifier")
        args += ["--model", model]
    return args


def error_category(text, fallback="cli_error"):
    # Classify and discard raw text; never return provider error strings.
    value = (text or "").casefold()
    for category, patterns in (
        ("authentication", ("oauth", "failed to authenticate", "authentication", "unauthorized", "not logged in", "login required")),
        ("rate_limit", ("rate limit", "too many requests", "quota exceeded")),
        ("network", ("connection refused", "network error", "could not connect", "econnreset")),
        ("unsupported_option", ("unknown option", "unknown flag", "unrecognized option")),
    ):
        if any(p in value for p in patterns):
            return category
    return fallback


def run_claude(executable, prompt, timeout, model=None):
    started = utc_now()
    clock = time.monotonic()
    outcome = {"status": "BLOQUEADO", "model_observed": None}
    try:
        with tempfile.TemporaryDirectory(prefix="forge-lab-") as work:
            proc = subprocess.run(
                claude_args(executable, model), input=prompt, text=True,
                encoding="utf-8", errors="replace", capture_output=True, cwd=work,
                timeout=timeout, shell=False, check=False,
            )
        if proc.returncode:
            outcome.update(reason=error_category(proc.stderr + "\n" + proc.stdout), exit_code=proc.returncode)
        else:
            try:
                parsed = json.loads(proc.stdout)
            except json.JSONDecodeError:
                outcome.update(reason="invalid_json")
            else:
                if not isinstance(parsed, dict) or parsed.get("is_error") or not isinstance(parsed.get("result"), str) or not parsed["result"].strip():
                    v = parsed.get("result") if isinstance(parsed, dict) else None
                    outcome.update(reason=error_category(v if isinstance(v, str) else "", "no_model_response"))
                else:
                    # Do not keep usage, session IDs, environment values or stderr.
                    observed = safe_model(parsed.get("model"))
                    usage = parsed.get("modelUsage")
                    if observed is None and isinstance(usage, dict) and len(usage) == 1:
                        observed = safe_model(next(iter(usage)))
                    response = parsed["result"]
                    outcome.update(status="PENDIENTE_REVISION", response=response,
                                   response_sha256=digest(response), model_observed=observed)
    except subprocess.TimeoutExpired:
        outcome.update(reason="timeout")
    except OSError:
        outcome.update(reason="startup_error")
    outcome.update(started_at_utc=started, duration_s=round(time.monotonic() - clock, 3),
                   model_requested=model, prompt_sha256=digest(prompt))
    return outcome


def run_local_metadata(executable):
    """Return validated CLI flags/version; do not retain help or raw output."""
    try:
        result = subprocess.run([executable, "--help"], capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=30, shell=False)
        if result.returncode:
            return None
        help_text = result.stdout + result.stderr
        if any(not re.search(r"(?<![\w-])" + re.escape(flag) + r"(?![\w-])", help_text) for flag in FLAGS):
            return None
        version = subprocess.run([executable, "--version"], capture_output=True, text=True,
                                 encoding="utf-8", errors="replace", timeout=30, shell=False)
        match = re.search(r"(?<!\d)\d+\.\d+\.\d+(?!\d)", version.stdout) if not version.returncode else None
        return {"cli_version": match.group() if match else None,
                "supports_model": bool(re.search(r"(?<![\w-])--model(?![\w-])", help_text))}
    except (OSError, subprocess.TimeoutExpired):
        return None


def get_revision():
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                                text=True, timeout=10, shell=False)
        status = subprocess.run(["git", "status", "--porcelain", "--untracked-files=normal"],
                                cwd=ROOT, capture_output=True, text=True, timeout=10, shell=False)
        sha = commit.stdout.strip() if not commit.returncode else ""
        if re.fullmatch(r"[0-9a-f]{40}", sha) and not status.returncode:
            return {"commit": sha, "worktree_dirty": bool(status.stdout.strip())}
    except (OSError, subprocess.TimeoutExpired):
        pass
    return {"commit": None, "worktree_dirty": None}


def write_new(path, content):
    """Exclusive, owner-only on POSIX; Windows inherits output ACLs."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8", newline="") as out:
        out.write(content)


def write_json(path, obj):
    write_new(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", choices=["prompts", "claude", "multiturn"])
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--case", choices=[c["id"] for c in select_cases("all", True)])
    selection.add_argument("--all", action="store_true", help="Execute selected suite explicitly")
    parser.add_argument("--suite", choices=["core", "extended", "all"], default="core")
    parser.add_argument("--repeats", action="store_true", help="Add five critical repetitions")
    parser.add_argument("--arm", choices=["skill", "control"], default="skill")
    parser.add_argument("--model", type=model_arg, help="Explicit Claude model ID (not a guarantee of observed ID)")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "assistant-qa-v2")
    parser.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args(argv)
    if args.engine == "claude" and not (args.case or args.all):
        parser.error("Claude requiere --case o --all explícito")
    if args.timeout < 1:
        parser.error("--timeout debe ser positivo")
    if args.engine != "claude" and args.model:
        parser.error("--model es solo para Claude")
    if args.engine == "multiturn" and (args.case or args.all or args.repeats):
        parser.error("multiturn exporta todos los guiones")
    cases = select_cases(args.suite, args.repeats, args.case)
    # Never put QA artifacts in a tracked repository path.
    out = args.output.resolve()
    if out.is_relative_to(ROOT) and not out.is_relative_to(ROOT / "data"):
        parser.error("La salida dentro del repositorio debe estar en data/")
    skill = SKILL.read_text(encoding="utf-8")
    args.output = out
    if args.engine == "multiturn":
        scenarios = json.loads(MULTITURN.read_text(encoding="utf-8"))
        targets = [out / (s["id"] + ".scenario.json") for s in scenarios]
    elif args.engine == "prompts":
        targets = [out / (c["id"] + ".prompt.txt") for c in cases]
    else:
        targets = [out / (c["id"] + ".claude.json") for c in cases]
    manifest = out / "manifest.json"
    if manifest.exists() or any(t.exists() for t in targets):
        print("BLOQUEADO: evidencia existente; usar otro directorio de salida.")
        return 2
    runtime = {}
    executable = None
    if args.engine == "claude":
        executable = shutil.which("claude")
        if not executable:
            print("BLOQUEADO: Claude Code no disponible.")
            return 2
        runtime = run_local_metadata(executable)
        if runtime is None or (args.model and not runtime["supports_model"]):
            print("BLOQUEADO: CLI no confirma los controles requeridos.")
            return 2
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    metadata = {
        "protocol": "forge-planner-v2", "engine": args.engine, "arm": args.arm,
        "created_at_utc": utc_now(), "skill_sha256": digest(skill) if args.arm == "skill" else None,
        "rubric_sha256": hashlib.sha256(CASES.read_bytes()).hexdigest(),
        "suite": args.suite, "model_requested": args.model,
        "isolation": "restricted-no-tools-plan" if args.engine == "claude" else "manual-new-session-no-tools",
        **get_revision(), **runtime,
    }
    try:
        if args.engine == "multiturn":
            metadata["scenario_sha256"] = hashlib.sha256(MULTITURN.read_bytes()).hexdigest()
            metadata["cases"] = [s["id"] for s in scenarios]
            write_json(manifest, metadata)
            for scenario, target in zip(scenarios, targets):
                turns = scenario["turns"]
                write_json(target, {"id": scenario["id"],
                    "first_prompt": make_prompt(skill, {"prompt": turns[0]}, args.arm),
                    "following_user_turns": turns[1:]})
            print(f"{len(scenarios)} guiones sin rúbrica preparados para sesiones nuevas de varios turnos.")
            return 0
        metadata["cases"] = [{"id": c["id"], "prompt_sha256": digest(make_prompt(skill, c, args.arm))} for c in cases]
        write_json(manifest, metadata)
        if args.engine == "prompts":
            for case, target in zip(cases, targets):
                write_new(target, make_prompt(skill, case, args.arm))
            print(f"{len(cases)} prompts; una sesión nueva independiente por caso.")
            return 0
        for case, target in zip(cases, targets):
            result = run_claude(executable, make_prompt(skill, case, args.arm), args.timeout, args.model)
            write_json(target, {"id": case["id"], **{k:v for k,v in metadata.items() if k != "cases"}, **result})
            print(case["id"], result["status"], result.get("reason", ""))
            if result["status"] == "BLOQUEADO":
                return 2
    except FileExistsError:
        print("BLOQUEADO: evidencia existente; use otro directorio.")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
