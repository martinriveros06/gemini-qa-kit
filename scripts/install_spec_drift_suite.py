#!/usr/bin/env python3
"""Instala Gobernanza de Reglas de Negocio (/qa:sync-reglas) y Detector de Scope Drift (/qa:drift-check)."""

from __future__ import annotations

import py_compile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FILES: dict[str, str] = {
    "rules/business-rules-governance.md": r"""# Gobernanza de Reglas de Negocio y Control de Scope Drift

## 1. Fuente Única de Verdad Viva (`business-rules/`)
Todo proyecto evaluado mantiene sus reglas de negocio vigentes en archivos versionados dentro de la carpeta `business-rules/` del workspace (un archivo por módulo, ej. `business-rules/perfilamiento.md`, `business-rules/login.md`, `business-rules/pagos.md`).

Cada archivo de módulo debe mantener obligatoriamente esta estructura:
1. **Encabezado del Módulo:** Nombre, versión interna (ej. `v1.2`), fecha de última actualización y estado (`VIGENTE`).
2. **Reglas de Negocio Activas (`RN-001`, `RN-002`, ...):** Reglas concretas, verificables y sin ambigüedad (campos obligatorios, validaciones, flujos condicionales, mensajes y restricciones de UI/Backend).
3. **Historial de Cambios de Alcance:** Tabla con `Versión | Fecha | Origen / Quién informó | Regla afectada | Cambio realizado`.

## 2. Clasificación de Impacto y Desalineación (`SCOPE_DRIFT`)
Cuando ingresa un cambio de alcance o se contrasta la UI/código real contra `business-rules/`:
- **`SCOPE_DRIFT` (Crítico / Bloqueante):** La UI o el código hacen algo distinto a la regla vigente o contradicen un criterio de aceptación sin actualización formal. Prohibido marcar la prueba como `OK` mientras exista drift sin confirmar.
- **`OBSOLETO`:** Caso de prueba o script automatizado que hoy valida una regla antigua y produciría un falso positivo o falso negativo.
- **`ACTUALIZAR`:** Caso existente cuya precondición, paso o resultado esperado debe ajustarse a la nueva versión de la regla.
- **`NUEVO`:** Cobertura faltante requerida por la regla incorporada.
- **`ALINEADO`:** Comportamiento observado coincide 100% con la regla vigente.

## 3. Bloque Obligatorio de Confirmación Rápida (Dev / UI / PO)
Todo reporte generado por `/qa:sync-reglas` o `/qa:drift-check` (y cualquier matriz de `/qa:casos` donde existan reglas cambiantes) debe incluir al final una sección llamada **`## Confirmación Rápida para Equipo (Copiar y pegar en Teams / Slack / WhatsApp)`** con:
- Un mensaje breve de 3 a 5 viñetas en lenguaje directo para validar con Dev, UI y PO si las reglas y cambios detectados siguen vigentes **antes** de certificar el módulo.
""",
    "skills/spec-drift-governance/SKILL.md": r"""---
name: spec-drift-governance
description: Gestión de reglas de negocio vivas por módulo (business-rules/), análisis de impacto sobre matrices y tests existentes, y detección de cambios silenciosos (SCOPE_DRIFT) entre reglas, UI real y código.
---

# Skill: Gobernanza de Reglas de Negocio y Detección de Scope Drift

## Cuándo aplicar este skill
Actívalo siempre que:
- Lleguen cambios de alcance por correo, Jira, Teams, Slack o chat que alteren cómo debe comportarse un módulo.
- Se necesite verificar si la interfaz real (vía Playwright MCP) o el código reciente (`git diff`) divergen de las reglas acordadas con negocio.
- Se requiera saber qué casos de prueba o scripts E2E/API quedaron obsoletos tras un cambio de requerimiento.

## Protocolo operativo

### Modo A: Sincronización de Reglas (`/qa:sync-reglas`)
1. Identifica el módulo objetivo y revisa si ya existe `business-rules/<modulo>.md` en el workspace.
2. Si no existe, créalo desde cero numerando cada regla (`RN-001`, `RN-002`, ...). Si ya existe, incrementa la versión (`v1.0` -> `v1.1`), registra el cambio en el **Historial de Cambios de Alcance** y actualiza las reglas afectadas sin borrar la trazabilidad histórica.
3. Escanea el workspace (`reports/*.md`, `reports/*.csv`, `tests/**/*`, `pages/**/*`) buscando casos de prueba o scripts que referencien el módulo o las reglas modificadas.
4. Genera una **Matriz de Impacto QA** clasificando cada artefacto existente como `OBSOLETO`, `ACTUALIZAR`, `NUEVO` o `ALINEADO`.
5. Redacta el bloque de **Confirmación Rápida para Equipo** listo para copiar y pegar.

### Modo B: Detección de Cambios Silenciosos (`/qa:drift-check`)
1. Lee las reglas vigentes en `business-rules/<modulo>.md` (si no existe archivo y el usuario pegó reglas en el prompt, úsalas como línea base).
2. Recolecta evidencia real de la implementación actual:
   - **Si hay URL y Playwright MCP activo:** navega a la URL en modo seguro, toma `browser_snapshot` y verifica pasos, botones, campos, validaciones y textos reales en pantalla.
   - **Si hay repositorio Git local:** inspecciona `git status` y `git diff` buscando cambios en validaciones, formularios, rutas o endpoints.
   - **Si el usuario pegó una descripción de lo que construyó UI/Dev:** contrástala punto por punto contra cada `RN-xxx`.
3. Compara cada `RN-xxx` contra lo observado y clasifica como `ALINEADO` o `SCOPE_DRIFT` (indicando riesgo de **falso verde**).
4. Nunca apruebes un flujo con `SCOPE_DRIFT` abierto: emite veredicto `BLOQUEADO POR SCOPE_DRIFT` o `PENDIENTE DE ALINEACIÓN` e incluye el bloque de **Confirmación Rápida para Equipo**.
""",
    "commands/qa/sync-reglas.toml": r'''description = "Actualiza la memoria viva de reglas de negocio (business-rules/), detecta casos/tests obsoletos por cambios de alcance y redacta el mensaje de confirmación para Dev/UI/PO."

prompt = """
Actúa como Staff QA Lead especialista en control de cambios y gobernanza de requerimientos.

Objetivo: Registrar o actualizar las reglas de negocio vigentes de un módulo en `business-rules/<modulo>.md`, detectar qué casos de prueba o scripts del workspace quedaron obsoletos tras el cambio de alcance y generar un reporte ejecutivo + mensaje de confirmación para el equipo.

Pasos obligatorios:
1. Lee `rules/business-rules-governance.md`, `skills/spec-drift-governance/SKILL.md` y `rules/reporting-standards.md`.
2. Identifica el módulo y revisa si existe `business-rules/<modulo-slug>.md` en el workspace actual.
3. Crea o actualiza `business-rules/<modulo-slug>.md` con `WriteFile`:
   - Numera todas las reglas vigentes (`RN-001`, `RN-002`, ...).
   - Registra el cambio en la tabla de **Historial de Cambios de Alcance** con fecha, origen y detalle exacto de qué cambió respecto a la versión anterior.
4. Inspecciona `reports/` y carpetas de pruebas (`tests/`, `pages/`, `specs/`) en el workspace para listar qué casos de prueba o scripts quedaron en estado `OBSOLETO`, `ACTUALIZAR` o `NUEVO`.
5. Guarda el reporte ejecutivo en Markdown en `reports/qa-sync-reglas-YYYYMMDD-HHMM.md` (el hook compilará automáticamente el `.html`; prohibido crear `.html` manualmente), incluyendo:
   - Encabezado de control y veredicto de impacto.
   - Tabla de reglas nuevas/modificadas (`Antes` vs. `Ahora`).
   - Matriz de impacto sobre casos de prueba y automatización (`OBSOLETO` / `ACTUALIZAR` / `NUEVO`).
   - Sección final `## Confirmación Rápida para Equipo (Copiar y pegar en Teams / Slack / WhatsApp)` lista para enviar a Dev, UI y PO.
6. No vuelques el reporte completo en la terminal: responde solo con un Resumen Ejecutivo Senior QA (máximo 10 líneas) y las rutas exactas de `business-rules/...`, `.md` y `.html`.

Módulo, reglas o cambio de alcance reportado por el usuario:
{{args}}
"""
''',
    "commands/qa/drift-check.toml": r'''description = "Detecta cambios silenciosos (SCOPE_DRIFT) comparando las reglas de negocio guardadas en business-rules/ contra la UI real (Playwright MCP), código (git diff) o cambios reportados por UI/Dev."

prompt = """
Actúa como Principal QA Architect especialista en detección de desalineaciones de alcance (Spec Drift) y prevención de falsos verdes.

Objetivo: Contrastar las reglas de negocio vigentes del módulo contra la implementación real (UI en vivo vía Playwright MCP, `git diff` o comportamiento reportado) para cazar cambios silenciosos antes de certificar un pase.

Pasos obligatorios:
1. Lee `rules/business-rules-governance.md`, `skills/spec-drift-governance/SKILL.md` y `rules/reporting-standards.md`.
2. Busca y lee la regla base del módulo en `business-rules/` dentro del workspace (si el usuario dio reglas explícitas en el prompt, úsalas como línea base e indícalo).
3. Inspecciona la implementación real disponible:
   - Si el usuario proporcionó una URL y el servidor `playwright` MCP está activo, abre la URL (en modo solo lectura si es sitio público/producción), inspecciona el árbol de elementos con `browser_snapshot`, valida textos/botones/flujos y cierra el navegador con `browser_close`.
   - Si el workspace es un repositorio Git, revisa cambios recientes con `git status` / `git diff` (solo lectura).
   - Si el usuario describió lo que implementó UI/Dev, compáralo regla por regla contra `business-rules/`.
4. Por cada regla (`RN-xxx`), clasifica el estado en:
   - `ALINEADO`
   - `SCOPE_DRIFT` (detallando: qué decía la regla, qué hace realmente la UI/código, por qué esto generaría un falso verde y qué casos de prueba quedan `OBSOLETO` o `ACTUALIZAR`).
5. Guarda el informe completo únicamente en Markdown en `reports/qa-drift-check-YYYYMMDD-HHMM.md` (el hook compilará el `.html` automáticamente; prohibido crear `.html` manualmente), incluyendo:
   - Veredicto de certificación (`APROBADO`, `PENDIENTE DE ALINEACIÓN` o `BLOQUEADO POR SCOPE_DRIFT`).
   - Tabla comparativa `ID Regla | Regla Documentada | Comportamiento Real Observado | Estado | Riesgo de Falso Verde`.
   - Acciones requeridas en casos de prueba y automatización.
   - Sección final `## Confirmación Rápida para Equipo (Copiar y pegar en Teams / Slack / WhatsApp)` lista para mandar a Dev, UI y PO.
6. En la terminal entrega únicamente el Resumen Ejecutivo Senior QA (máximo 10 líneas) y las rutas exactas del `.md` y `.html`.

Módulo, URL o evidencia de implementación a contrastar:
{{args}}
"""
''',
    "tests/test_structure.py": r'''"""Pruebas de integridad estructural del repositorio Gemini QA Kit."""

from __future__ import annotations

import json
import py_compile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestKitStructure(unittest.TestCase):
    def test_core_manifest_and_context_exist_and_non_empty(self) -> None:
        for rel in (
            "gemini-extension.json",
            "GEMINI.md",
            ".gitignore",
            ".env.example",
            "hooks/hooks.json",
            "mcp/mcp-templates.json",
        ):
            path = ROOT / rel
            self.assertTrue(path.is_file(), f"Falta {rel}")
            self.assertGreater(len(path.read_text(encoding="utf-8").strip()), 0, f"{rel} esta vacio")

    def test_extension_manifest_points_to_gemini_md(self) -> None:
        manifest = json.loads((ROOT / "gemini-extension.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest.get("name"), "gemini-qa-kit")
        self.assertEqual(manifest.get("contextFileName"), "GEMINI.md")

    def test_all_json_files_are_valid(self) -> None:
        json_paths = [
            "gemini-extension.json",
            "hooks/hooks.json",
            "mcp/mcp-templates.json",
            ".vscode/settings.json",
            ".vscode/extensions.json",
        ]
        for rel in json_paths:
            with self.subTest(file=rel):
                data = json.loads((ROOT / rel).read_text(encoding="utf-8"))
                self.assertIsInstance(data, dict)

    def test_all_qa_commands_are_valid_toml(self) -> None:
        expected = {
            "a11y-perf.toml",
            "api-tests.toml",
            "auditar-red.toml",
            "bug.toml",
            "casos.toml",
            "ci-pipeline.toml",
            "contract.toml",
            "diff-review.toml",
            "drift-check.toml",
            "e2e.toml",
            "heal.toml",
            "load-test.toml",
            "matriz-empresa.toml",
            "regresion.toml",
            "security-check.toml",
            "sync-reglas.toml",
            "test-data.toml",
            "test-plan.toml",
            "triage.toml",
        }
        commands_dir = ROOT / "commands" / "qa"
        found = {p.name for p in commands_dir.glob("*.toml")}
        self.assertEqual(found, expected)

        for name in sorted(expected):
            with self.subTest(command=name):
                data = tomllib.loads((commands_dir / name).read_text(encoding="utf-8"))
                self.assertTrue(data.get("description", "").strip())
                self.assertTrue(data.get("prompt", "").strip())

    def test_all_skills_have_valid_frontmatter(self) -> None:
        skills = sorted((ROOT / "skills").glob("*/SKILL.md"))
        self.assertGreaterEqual(len(skills), 13)

        for skill_file in skills:
            with self.subTest(skill=skill_file.parent.name):
                content = skill_file.read_text(encoding="utf-8").lstrip()
                self.assertTrue(content.startswith("---"), f"Falta frontmatter en {skill_file}")
                self.assertIn(f"name: {skill_file.parent.name}", content[:300])
                self.assertIn("description:", content[:500])

    def test_rules_templates_and_memory_are_populated(self) -> None:
        for folder, min_count in (("rules", 7), ("templates", 4), ("memory", 2)):
            md_files = sorted((ROOT / folder).glob("*.md"))
            self.assertGreaterEqual(len(md_files), min_count)
            for md in md_files:
                with self.subTest(file=str(md.relative_to(ROOT))):
                    self.assertGreater(len(md.read_text(encoding="utf-8").strip()), 50)

    def test_all_python_scripts_compile(self) -> None:
        py_files = [
            *sorted((ROOT / "hooks").glob("*.py")),
            *sorted((ROOT / "scripts").glob("*.py")),
        ]
        for script in py_files:
            with self.subTest(script=str(script.relative_to(ROOT))):
                py_compile.compile(str(script), doraise=True)


if __name__ == "__main__":
    unittest.main()
''',
}


def patch_gemini_md() -> None:
    gemini_md = ROOT / "GEMINI.md"
    if not gemini_md.is_file():
        return
    content = gemini_md.read_text(encoding="utf-8")
    marker = "## Gobernanza de Reglas de Negocio y Scope Drift"
    if marker in content:
        print("[SKIP] GEMINI.md ya incluye gobernanza de reglas de negocio.")
        return

    section = """
## Gobernanza de Reglas de Negocio y Scope Drift
- Consulta siempre `business-rules/` en el workspace activo si existe antes de diseñar casos o certificar un módulo.
- Usa `/qa:sync-reglas` para versionar cambios de alcance y marcar casos/scripts `OBSOLETOS`, y `/qa:drift-check` para detectar cambios silenciosos (`SCOPE_DRIFT`) entre reglas y UI/código.
- Incluye siempre el bloque **Confirmación Rápida para Equipo** (Teams/Slack/WhatsApp) cuando existan cambios o ambigüedades de reglas de negocio.
"""
    gemini_md.write_text(content.rstrip() + "\n" + section.lstrip(), encoding="utf-8")
    print("[OK] GEMINI.md actualizado con gobernanza de reglas de negocio.")


def patch_render_html_badges() -> None:
    renderer = ROOT / "hooks" / "render_html_report.py"
    if not renderer.is_file():
        return
    content = renderer.read_text(encoding="utf-8")
    if "SCOPE_DRIFT" in content:
        print("[SKIP] hooks/render_html_report.py ya soporta badges de SCOPE_DRIFT.")
        return

    updated = (
        content.replace(
            "PRODUCT_BUG|FAIL|FAILED|500|502|503|504",
            "PRODUCT_BUG|SCOPE_DRIFT|OBSOLETO|BLOQUEADO|FAIL|FAILED|500|502|503|504",
        )
        .replace(
            "P1|ALTA|HIGH|MAJOR|401|403|404|409|422",
            "P1|ALTA|HIGH|MAJOR|ACTUALIZAR|401|403|404|409|422",
        )
        .replace(
            "PASS|PASSED|OK|OPERATIVO|200|201",
            "PASS|PASSED|OK|OPERATIVO|ALINEADO|VIGENTE|200|201",
        )
        .replace(
            "500|502|503|504|PRODUCT_BUG",
            "500|502|503|504|PRODUCT_BUG|SCOPE_DRIFT|OBSOLETO",
        )
    )
    renderer.write_text(updated, encoding="utf-8")
    print(
        "[OK] hooks/render_html_report.py actualizado con badges SCOPE_DRIFT / OBSOLETO / ALINEADO."
    )


def main() -> None:
    for rel_path, content in FILES.items():
        target = ROOT / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content.lstrip("\n"), encoding="utf-8")
        print(f"[OK] Escrito: {rel_path}")

    patch_gemini_md()
    patch_render_html_badges()

    for py_file in (
        *sorted((ROOT / "hooks").glob("*.py")),
        *sorted((ROOT / "scripts").glob("*.py")),
    ):
        py_compile.compile(str(py_file), doraise=True)
    print("[OK] Compilación verificada sin errores.")


if __name__ == "__main__":
    main()
