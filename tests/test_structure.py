"""Pruebas de integridad estructural del repositorio Gemini QA Kit."""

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
