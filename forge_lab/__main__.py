"""Ejecuta solo una validación local de datos ficticios."""
import argparse
import json
from pathlib import Path

from . import validate_plan


def main() -> int:
    parser = argparse.ArgumentParser(description="Valida un expediente sintético")
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.path.read_text(encoding="utf-8"))
        stage = validate_plan(data)
    except (OSError, ValueError) as error:
        print(f"Expediente rechazado: {error}")
        return 1
    print(f"Expediente ficticio válido. Último control: {stage}. No se ejecutó ninguna acción.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
