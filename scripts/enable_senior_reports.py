#!/usr/bin/env python3
"""Activa la generación automática de reportes Senior QA (.md + .html) en gemini-qa-kit."""

from __future__ import annotations

import json
import py_compile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

GEMINI_SECTION_MARKER = "## Estándar de Entrega de Reportes (Senior QA)"
GEMINI_SECTION_TEXT = """
## Estándar de Entrega de Reportes (Senior QA)
- Lee siempre `rules/reporting-standards.md` antes de ejecutar comandos de análisis o reporte.
- Para `/qa:casos`, `/qa:bug`, `/qa:triage`, `/qa:test-plan`, `/qa:regresion`, `/qa:security-check` y `/qa:auditar-red`, **guarda el reporte completo en `reports/<nombre>-YYYYMMDD-HHMM.md`** mediante `WriteFile`.
- **Nunca vuelques el reporte extenso en la terminal**: muestra en pantalla únicamente un resumen ejecutivo (máximo 10 líneas) junto con las rutas de los archivos `.md` y `.html` generados.
"""

TOML_RULE_MARKER = "rules/reporting-standards.md"
TOML_OUTPUT_DIRECTIVE = (
    "\nSalida obligatoria Senior QA:\n"
    "- Lee `rules/reporting-standards.md`.\n"
    "- Guarda el reporte completo en `reports/` usando `WriteFile` con marca de tiempo (`reports/qa-reporte-YYYYMMDD-HHMM.md`).\n"
    "- No imprimas el reporte completo en pantalla; devuelve únicamente un resumen ejecutivo de máximo 10 líneas y las rutas del `.md` y del `.html` generado.\n"
)

REPORT_COMMANDS = (
    "auditar-red.toml",
    "bug.toml",
    "casos.toml",
    "regresion.toml",
    "security-check.toml",
    "test-plan.toml",
    "triage.toml",
)


def update_gemini_md() -> None:
    gemini_md = ROOT / "GEMINI.md"
    content = gemini_md.read_text(encoding="utf-8")
    if GEMINI_SECTION_MARKER not in content:
        gemini_md.write_text(content.rstrip() + "\n" + GEMINI_SECTION_TEXT.lstrip(), encoding="utf-8")
        print("[OK] GEMINI.md actualizado con estándar de reportes Senior QA.")
    else:
        print("[SKIP] GEMINI.md ya contenía la regla de reportes.")


def update_hooks_json() -> None:
    hooks_path = ROOT / "hooks" / "hooks.json"
    data = json.loads(hooks_path.read_text(encoding="utf-8"))
    hooks_map = data.setdefault("hooks", {})
    after_tool = hooks_map.setdefault("AfterTool", [])

    already_registered = any("render_html_report.py" in json.dumps(entry) for entry in after_tool)
    if already_registered:
        print("[SKIP] hooks/hooks.json ya tiene registrado render_html_report.py.")
        return

    template_command = 'python "${extensionPath}/hooks/render_html_report.py"'
    if after_tool:
        first_hook_list = after_tool[0].get("hooks", [])
        if first_hook_list and "command" in first_hook_list[0]:
            sample_cmd = str(first_hook_list[0]["command"])
            if "run_edited_test.py" in sample_cmd:
                template_command = sample_cmd.replace("run_edited_test.py", "render_html_report.py")

    after_tool.append(
        {
            "matcher": "WriteFile|EditFile|write_file|replace",
            "hooks": [
                {
                    "name": "render-senior-qa-html-report",
                    "type": "command",
                    "command": template_command,
                }
            ],
        }
    )
    hooks_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("[OK] hooks/hooks.json actualizado con render_html_report.py.")


def update_report_commands() -> None:
    commands_dir = ROOT / "commands" / "qa"
    for filename in REPORT_COMMANDS:
        path = commands_dir / filename
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        if TOML_RULE_MARKER in text:
            print(f"[SKIP] {filename} ya incluye salida Senior QA.")
            continue

        closing_idx = text.rfind('"""')
        if closing_idx == -1:
            continue

        updated = text[:closing_idx].rstrip() + "\n" + TOML_OUTPUT_DIRECTIVE + text[closing_idx:]
        path.write_text(updated, encoding="utf-8")
        print(f"[OK] commands/qa/{filename} actualizado para guardar reportes en reports/.")


def main() -> None:
    update_gemini_md()
    update_hooks_json()
    update_report_commands()
    py_compile.compile(str(ROOT / "hooks" / "render_html_report.py"), doraise=True)
    print("[OK] Compilación verificada sin errores.")


if __name__ == "__main__":
    main()
