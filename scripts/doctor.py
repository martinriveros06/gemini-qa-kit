#!/usr/bin/env python3
"""Diagnostico integral (doctor) de Gemini QA Kit."""

from __future__ import annotations

import json
import py_compile
import shutil
import sys
from pathlib import Path

try:
    import tomllib
except ImportError:  # pragma: no cover
    tomllib = None  # type: ignore[assignment]

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
    "gemini-extension.json",
    "GEMINI.md",
    ".env.example",
    ".gitignore",
    "hooks/hooks.json",
    "hooks/block_prod.py",
    "hooks/run_edited_test.py",
    "hooks/check_secrets_and_sleeps.py",
    "mcp/mcp-templates.json",
    "memory/flaky-patterns.md",
    "memory/lessons-learned.md",
]

JSON_FILES = [
    "gemini-extension.json",
    "hooks/hooks.json",
    "mcp/mcp-templates.json",
    ".vscode/settings.json",
    ".vscode/extensions.json",
]

OPTIONAL_BINARIES = [
    ("gemini", "Gemini CLI (necesario para instalar y usar la extension)"),
    ("git", "Control de versiones y comandos /qa:regresion"),
    ("pytest", "Ejecucion de pruebas automatizadas en Python"),
    ("ruff", "Linter rapido de Python para el hook AfterTool"),
    ("node", "Entorno Node.js para Playwright y servidores MCP"),
    ("npx", "Ejecutor de Playwright y servidores MCP"),
    ("docker", "Contenerizacion de suites QA"),
]


class DoctorReport:
    def __init__(self) -> None:
        self.passed: list[str] = []
        self.warnings: list[str] = []
        self.errors: list[str] = []

    def ok(self, msg: str) -> None:
        self.passed.append(msg)
        print(f"[OK]   {msg}")

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)
        print(f"[WARN] {msg}")

    def fail(self, msg: str) -> None:
        self.errors.append(msg)
        print(f"[FAIL] {msg}")


def check_python_version(report: DoctorReport) -> None:
    major, minor = sys.version_info[:2]
    if (major, minor) >= (3, 11):
        report.ok(f"Python {major}.{minor} detectado (compatible con tomllib)")
    else:
        report.fail(f"Python {major}.{minor} detectado. Se requiere Python 3.11+.")


def check_required_files(report: DoctorReport) -> None:
    missing = [rel for rel in REQUIRED_FILES if not (ROOT / rel).is_file()]
    if missing:
        for rel in missing:
            report.fail(f"Falta archivo obligatorio: {rel}")
    else:
        report.ok(f"Archivos base presentes ({len(REQUIRED_FILES)}/{len(REQUIRED_FILES)})")


def check_json_files(report: DoctorReport) -> None:
    for rel in JSON_FILES:
        path = ROOT / rel
        if not path.is_file():
            report.fail(f"No existe JSON esperado: {rel}")
            continue
        try:
            json.loads(path.read_text(encoding="utf-8"))
            report.ok(f"JSON valido: {rel}")
        except (OSError, json.JSONDecodeError) as exc:
            report.fail(f"JSON invalido en {rel}: {exc}")


def check_toml_commands(report: DoctorReport) -> None:
    commands_dir = ROOT / "commands" / "qa"
    toml_files = sorted(commands_dir.glob("*.toml"))
    if not toml_files:
        report.fail("No se encontraron comandos .toml en commands/qa/")
        return

    if tomllib is None:
        report.warn("tomllib no disponible; se omite validacion estricta de TOML.")
        return

    valid_count = 0
    for path in toml_files:
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
            if "description" not in data or "prompt" not in data:
                report.fail(f"Comando incompleto (falta description o prompt): {path.name}")
                continue
            valid_count += 1
        except Exception as exc:  # noqa: BLE001
            report.fail(f"TOML invalido en commands/qa/{path.name}: {exc}")

    if valid_count == len(toml_files):
        report.ok(f"Comandos TOML validos ({valid_count}/{len(toml_files)})")


def check_skills(report: DoctorReport) -> None:
    skills_dir = ROOT / "skills"
    skill_files = sorted(skills_dir.glob("*/SKILL.md"))
    if not skill_files:
        report.fail("No se encontraron skills en skills/*/SKILL.md")
        return

    valid_count = 0
    for path in skill_files:
        content = path.read_text(encoding="utf-8", errors="replace").lstrip()
        has_frontmatter = (
            content.startswith("---")
            and "name:" in content[:400]
            and "description:" in content[:600]
        )
        if not has_frontmatter:
            report.fail(f"Skill sin encabezado YAML valido (name/description): {path.relative_to(ROOT)}")
            continue
        valid_count += 1

    if valid_count == len(skill_files):
        report.ok(f"Skills con frontmatter valido ({valid_count}/{len(skill_files)})")


def check_hooks_syntax(report: DoctorReport) -> None:
    hook_scripts = sorted((ROOT / "hooks").glob("*.py"))
    if not hook_scripts:
        report.fail("No se encontraron scripts Python en hooks/")
        return

    ok_count = 0
    for script in hook_scripts:
        try:
            py_compile.compile(str(script), doraise=True)
            ok_count += 1
        except py_compile.PyCompileError as exc:
            report.fail(f"Error de sintaxis en hooks/{script.name}: {exc}")

    if ok_count == len(hook_scripts):
        report.ok(f"Sintaxis Python valida en hooks ({ok_count}/{len(hook_scripts)})")


def check_env_safety(report: DoctorReport) -> None:
    env_path = ROOT / ".env"
    if not env_path.is_file():
        report.warn("No existe .env local todavia (copia .env.example a .env para personalizar dominios bloqueados).")
        return

    content = env_path.read_text(encoding="utf-8", errors="ignore")
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if line.upper().startswith("QA_ENV="):
            val = line.split("=", 1)[1].strip().strip('"').strip("'").lower()
            if val in {"prod", "production", "live"}:
                report.fail(f"PELIGRO: QA_ENV en .env apunta a '{val}'. Cambialo a qa, dev o staging.")
                return
    report.ok("Archivo .env presente y con QA_ENV seguro")


def check_tooling(report: DoctorReport) -> None:
    for binary, purpose in OPTIONAL_BINARIES:
        if shutil.which(binary):
            report.ok(f"Herramienta disponible: {binary}")
        else:
            report.warn(f"Herramienta no encontrada en PATH: {binary} ({purpose})")


def main() -> int:
    print("=== Gemini QA Kit Doctor ===")
    print(f"Ruta del proyecto: {ROOT}\n")

    report = DoctorReport()
    check_python_version(report)
    check_required_files(report)
    check_json_files(report)
    check_toml_commands(report)
    check_skills(report)
    check_hooks_syntax(report)
    check_env_safety(report)
    print()
    check_tooling(report)

    print("\n=== Resumen ===")
    print(f"OK: {len(report.passed)} | WARN: {len(report.warnings)} | FAIL: {len(report.errors)}")
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
