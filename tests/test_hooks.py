"""Pruebas unitarias y de integracion para los hooks deterministas de Gemini QA Kit."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_hook_module(filename: str):
    """Carga dinamicamente un script desde hooks/ para probar sus funciones."""
    module_path = ROOT / "hooks" / filename
    spec = importlib.util.spec_from_file_location(module_path.stem, module_path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


block_prod = load_hook_module("block_prod.py")
check_secrets = load_hook_module("check_secrets_and_sleeps.py")
run_edited_test = load_hook_module("run_edited_test.py")


class TestBlockProdHook(unittest.TestCase):
    def test_allows_safe_qa_url(self) -> None:
        payload = {
            "tool_name": "run_shell_command",
            "tool_input": {"command": "pytest --base-url https://qa.ejemplo.local"},
            "cwd": str(ROOT),
        }
        result = block_prod.evaluate_tool_call(payload)
        self.assertEqual(result["decision"], "allow")

    def test_blocks_default_prod_url(self) -> None:
        payload = {
            "tool_name": "run_shell_command",
            "tool_input": {"command": "curl -X POST https://prod.empresa.cl/api/orders"},
            "cwd": str(ROOT),
        }
        result = block_prod.evaluate_tool_call(payload)
        self.assertEqual(result["decision"], "deny")
        self.assertIn("QA GUARDRAIL", result["reason"])

    def test_blocks_custom_domain_from_dotenv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / ".env").write_text(
                "QA_FORBIDDEN_DOMAINS=mi-cliente-real.com,pagos.real.cl\n",
                encoding="utf-8",
            )
            payload = {
                "tool_name": "run_shell_command",
                "tool_input": {"command": "npx playwright test --url https://pagos.real.cl/checkout"},
                "cwd": tmp,
            }
            result = block_prod.evaluate_tool_call(payload)
            self.assertEqual(result["decision"], "deny")
            self.assertIn("pagos.real.cl", result["reason"])

    def test_blocks_destructive_commands(self) -> None:
        commands = [
            "rm -rf /",
            "psql -c 'DROP DATABASE clientes;'",
            "git push --force origin main",
        ]
        for cmd in commands:
            with self.subTest(cmd=cmd):
                payload = {
                    "tool_name": "run_shell_command",
                    "tool_input": {"command": cmd},
                    "cwd": str(ROOT),
                }
                result = block_prod.evaluate_tool_call(payload)
                self.assertEqual(result["decision"], "deny")

    def test_blocks_prod_env_var_assignment(self) -> None:
        payload = {
            "tool_name": "run_shell_command",
            "tool_input": {"command": "QA_ENV=production pytest tests/"},
            "cwd": str(ROOT),
        }
        result = block_prod.evaluate_tool_call(payload)
        self.assertEqual(result["decision"], "deny")

    def test_allows_read_only_tools_and_docs(self) -> None:
        read_payload = {
            "tool_name": "read_file",
            "tool_input": {"file_path": "docs/ARCHITECTURE.md", "note": "https://prod.empresa.cl"},
            "cwd": str(ROOT),
        }
        self.assertEqual(block_prod.evaluate_tool_call(read_payload)["decision"], "allow")

        doc_write_payload = {
            "tool_name": "write_file",
            "tool_input": {
                "file_path": "docs/SETUP-WINDOWS.md",
                "content": "Ejemplo bloqueado: https://prod.empresa.cl",
            },
            "cwd": str(ROOT),
        }
        self.assertEqual(block_prod.evaluate_tool_call(doc_write_payload)["decision"], "allow")

    def test_cli_stdin_stdout_contract(self) -> None:
        payload = {
            "tool_name": "run_shell_command",
            "tool_input": {"command": "curl https://production.miapp.com/health"},
            "cwd": str(ROOT),
        }
        proc = subprocess.run(
            [sys.executable, str(ROOT / "hooks" / "block_prod.py")],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            check=True,
        )
        output = json.loads(proc.stdout)
        self.assertEqual(output["decision"], "deny")


class TestSecretsAndSleepsHook(unittest.TestCase):
    def test_allows_clean_qa_code(self) -> None:
        response = (
            "Codigo listo:\n"
            "```python\n"
            "from selenium.webdriver.support.ui import WebDriverWait\n"
            "password = os.environ['QA_PASSWORD']\n"
            "```\n"
        )
        result = check_secrets.evaluate_after_agent({"prompt_response": response})
        self.assertEqual(result["decision"], "allow")

    def test_blocks_hardcoded_secrets(self) -> None:
        fake_aws = "AKIA" + "1234567890ABCDEF"
        fake_gh = "ghp_" + "A" * 24
        for secret in (fake_aws, fake_gh, 'password = "MiClaveReal99!"'):
            with self.subTest(secret=secret[:10]):
                result = check_secrets.evaluate_after_agent({"prompt_response": f"Config: {secret}"})
                self.assertEqual(result["decision"], "deny")
                self.assertIn("QA QUALITY GATE", result["reason"])

    def test_allows_redacted_and_placeholder_values(self) -> None:
        response = (
            "```python\n"
            'api_key = "REDACTED"\n'
            'password = "<completar>"\n'
            "```\n"
        )
        result = check_secrets.evaluate_after_agent({"prompt_response": response})
        self.assertEqual(result["decision"], "allow")

    def test_blocks_sleep_and_wait_for_timeout_in_code_blocks(self) -> None:
        py_resp = "```python\nimport time\ntime.sleep(5)\n```"
        ts_resp = "```typescript\nawait page.waitForTimeout(3000);\n```"

        self.assertEqual(check_secrets.evaluate_after_agent({"prompt_response": py_resp})["decision"], "deny")
        self.assertEqual(check_secrets.evaluate_after_agent({"prompt_response": ts_resp})["decision"], "deny")

    def test_blocks_absolute_xpath_in_code_blocks(self) -> None:
        py_resp = '```python\nlocator = (By.XPATH, "/html/body/div[1]/form/button")\n```'
        result = check_secrets.evaluate_after_agent({"prompt_response": py_resp})
        self.assertEqual(result["decision"], "deny")
        self.assertIn("XPath absoluto", result["reason"])

    def test_prevents_infinite_loop_when_stop_hook_active(self) -> None:
        py_resp = "```python\ntime.sleep(5)\n```"
        result = check_secrets.evaluate_after_agent(
            {"prompt_response": py_resp, "stop_hook_active": True}
        )
        self.assertEqual(result["decision"], "allow")


class TestRunEditedTestHook(unittest.TestCase):
    def test_ignores_non_test_files(self) -> None:
        payload = {
            "tool_input": {"file_path": str(ROOT / "GEMINI.md")},
            "cwd": str(ROOT),
        }
        result = run_edited_test.evaluate_after_tool(payload)
        self.assertEqual(result, {"decision": "allow"})

    def test_detects_python_syntax_error_in_edited_test(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            broken = Path(tmp) / "test_broken_sample.py"
            broken.write_text("def test_fail(:\n    assert True\n", encoding="utf-8")

            result = run_edited_test.evaluate_after_tool(
                {"tool_input": {"file_path": str(broken)}, "cwd": tmp}
            )
            context = result["hookSpecificOutput"]["additionalContext"]
            self.assertIn("[py_compile FAIL]", context)

    def test_passes_valid_python_test_file(self) -> None:
        prev = os.environ.get("QA_AUTO_RUN_TESTS")
        os.environ["QA_AUTO_RUN_TESTS"] = "false"
        try:
            with tempfile.TemporaryDirectory() as tmp:
                valid = Path(tmp) / "test_valid_sample.py"
                valid.write_text("def test_ok():\n    assert 1 + 1 == 2\n", encoding="utf-8")

                result = run_edited_test.evaluate_after_tool(
                    {"tool_input": {"file_path": str(valid)}, "cwd": tmp}
                )
                context = result["hookSpecificOutput"]["additionalContext"]
                self.assertIn("[QA AUTO-VERIFY OK]", context)
        finally:
            if prev is None:
                os.environ.pop("QA_AUTO_RUN_TESTS", None)
            else:
                os.environ["QA_AUTO_RUN_TESTS"] = prev


if __name__ == "__main__":
    unittest.main()
