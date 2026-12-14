#!/usr/bin/env python3
"""Hook AfterTool: verifica sintaxis, lint y ejecuta automáticamente tests recién editados."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

PYTHON_TEST_PATTERN = re.compile(r"(^test_.*\.py$|.*_test\.py$)", re.IGNORECASE)
JS_TS_TEST_PATTERN = re.compile(r".*\.(spec|test)\.(ts|tsx|js|jsx)$", re.IGNORECASE)


def is_python_test(file_path: Path) -> bool:
    return bool(PYTHON_TEST_PATTERN.match(file_path.name))


def is_js_ts_test(file_path: Path) -> bool:
    return bool(JS_TS_TEST_PATTERN.match(file_path.name))


def run_command(cmd: list[str], cwd: Path, timeout: int = 45) -> tuple[int, str]:
    """Ejecuta un subproceso de validación con ambiente seguro y headless."""
    env = os.environ.copy()
    env.setdefault("HEADLESS", "true")
    env.setdefault("CI", "true")

    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding="utf-8",
            errors="replace",
        )
        output = (proc.stdout + "\n" + proc.stderr).strip()
        if len(output) > 2500:
            output = output[:2500] + "\n... [salida truncada]"
        return proc.returncode, output
    except subprocess.TimeoutExpired:
        return 124, f"Timeout tras {timeout}s ejecutando: {' '.join(cmd)}"
    except OSError as exc:
        return 1, f"Error lanzando comando {' '.join(cmd)}: {exc}"


def verify_python_test(target: Path, cwd: Path) -> list[str]:
    """Valida sintaxis, ruff (si existe) y pytest (si existe) sobre un test Python."""
    issues: list[str] = []

    # 1. Validación de sintaxis (siempre disponible)
    code, out = run_command([sys.executable, "-m", "py_compile", str(target)], cwd, timeout=15)
    if code != 0:
        issues.append(f"[py_compile FAIL]\n{out}")
        return issues

    # 2. Linter ruff si está instalado
    if shutil.which("ruff"):
        code, out = run_command(["ruff", "check", str(target)], cwd, timeout=15)
        if code != 0:
            issues.append(f"[ruff FAIL]\n{out}")

    # 3. Ejecución con pytest si está instalado y no está deshabilitado
    if os.environ.get("QA_AUTO_RUN_TESTS", "true").lower() != "false" and shutil.which("pytest"):
        code, out = run_command(
            ["pytest", "-q", "--maxfail=3", "--tb=short", str(target)],
            cwd,
            timeout=45,
        )
        if code != 0:
            issues.append(f"[pytest FAIL]\n{out}")

    return issues


def verify_playwright_test(target: Path, cwd: Path) -> list[str]:
    """Ejecuta un spec de Playwright si el proyecto tiene configuración local."""
    issues: list[str] = []
    has_pw_config = any(
        (cwd / name).is_file()
        for name in ("playwright.config.ts", "playwright.config.js", "playwright.config.mjs")
    )

    if not has_pw_config or os.environ.get("QA_AUTO_RUN_TESTS", "true").lower() == "false":
        return issues

    npx_bin = shutil.which("npx")
    if not npx_bin:
        return issues

    code, out = run_command(
        [npx_bin, "playwright", "test", str(target), "--reporter=line"],
        cwd,
        timeout=50,
    )
    if code != 0:
        issues.append(f"[playwright FAIL]\n{out}")

    return issues


def evaluate_after_tool(payload: dict[str, Any]) -> dict[str, Any]:
    """Determina si el archivo editado es un test y retorna contexto de verificación."""
    tool_input = payload.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return {"decision": "allow"}

    raw_path = (
        tool_input.get("file_path")
        or tool_input.get("path")
        or tool_input.get("target_file")
    )
    if not raw_path:
        return {"decision": "allow"}

    cwd = Path(str(payload.get("cwd") or os.getcwd())).resolve()
    target = Path(str(raw_path))
    if not target.is_absolute():
        target = (cwd / target).resolve()

    if not target.is_file():
        return {"decision": "allow"}

    issues: list[str] = []
    checked_kind = ""

    if is_python_test(target):
        checked_kind = "Python/pytest"
        issues = verify_python_test(target, cwd)
    elif is_js_ts_test(target):
        checked_kind = "TypeScript/Playwright"
        issues = verify_playwright_test(target, cwd)
    else:
        return {"decision": "allow"}

    if issues:
        detail = "\n\n".join(issues)
        return {
            "decision": "allow",
            "systemMessage": f"[QA AUTO-VERIFY] Falló la verificación en {target.name}.",
            "hookSpecificOutput": {
                "hookEventName": "AfterTool",
                "additionalContext": (
                    f"La verificación automática ({checked_kind}) de `{target.name}` falló. "
                    f"Corrige estos errores antes de finalizar la tarea:\n\n{detail}"
                ),
            },
        }

    return {
        "decision": "allow",
        "hookSpecificOutput": {
            "hookEventName": "AfterTool",
            "additionalContext": f"[QA AUTO-VERIFY OK] `{target.name}` ({checked_kind}) pasó todas las validaciones.",
        },
    }


def main() -> int:
    try:
        raw_input = sys.stdin.read().strip()
        payload = json.loads(raw_input) if raw_input else {}
    except json.JSONDecodeError:
        print(json.dumps({"decision": "allow"}))
        return 0

    result = evaluate_after_tool(payload)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
