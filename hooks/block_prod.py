#!/usr/bin/env python3
"""Hook BeforeTool: bloquea ejecución contra producción y comandos destructivos."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

READ_ONLY_TOOLS = {
    "read_file",
    "read_many_files",
    "list_directory",
    "glob",
    "grep_search",
    "search_file_content",
    "web_fetch",
    "google_web_search",
}

WRITE_TOOLS = {"write_file", "replace"}

IGNORED_WRITE_PREFIXES = (
    "docs/",
    "memory/",
    "rules/",
    "skills/",
    "templates/",
    "hooks/",
    "tests/test_hooks.py",
)

IGNORED_WRITE_FILES = {
    ".env.example",
    "readme.md",
    "gemini.md",
    "license",
}

DEFAULT_FORBIDDEN_DOMAINS = (
    "prod.",
    ".prod.",
    "production.",
    "live.",
)

DESTRUCTIVE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Borrado recursivo en raíz", re.compile(r"\brm\s+-[a-z]*r[a-z]*f[a-z]*\s+(/|\*)", re.IGNORECASE)),
    ("Borrado recursivo PowerShell en raíz", re.compile(r"Remove-Item\s+.*-Recurse.*([A-Za-z]:\\|\*)", re.IGNORECASE)),
    ("Destrucción de base de datos SQL", re.compile(r"\b(DROP\s+DATABASE|DROP\s+SCHEMA|TRUNCATE\s+TABLE)\b", re.IGNORECASE)),
    ("Force push a rama principal", re.compile(r"\bgit\s+push\s+.*(--force|-f)\s+.*\b(main|master|prod|production)\b", re.IGNORECASE)),
    ("Borrado de cluster o namespace", re.compile(r"\bkubectl\s+delete\s+(namespace|ns|all)\b", re.IGNORECASE)),
]

URL_REGEX = re.compile(r"https?://[^\s'\"`<>()]+", re.IGNORECASE)


def load_dotenv(cwd: str) -> dict[str, str]:
    """Carga variables clave desde .env sin depender de paquetes externos."""
    values: dict[str, str] = {}
    env_path = Path(cwd) / ".env"
    if not env_path.is_file():
        return values

    try:
        for raw_line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            values[key.strip()] = val.strip().strip('"').strip("'")
    except OSError:
        return values
    return values


def get_forbidden_domains(cwd: str) -> list[str]:
    """Obtiene los dominios o prefijos bloqueados desde entorno y .env."""
    env_file = load_dotenv(cwd)
    raw = os.environ.get("QA_FORBIDDEN_DOMAINS") or env_file.get("QA_FORBIDDEN_DOMAINS") or ""
    custom = [item.strip().lower() for item in raw.split(",") if item.strip()]
    combined = list(dict.fromkeys([*DEFAULT_FORBIDDEN_DOMAINS, *custom]))
    return combined


def flatten_strings(data: Any) -> list[str]:
    """Extrae recursivamente todos los textos de tool_input."""
    found: list[str] = []
    if isinstance(data, str):
        found.append(data)
    elif isinstance(data, dict):
        for value in data.values():
            found.extend(flatten_strings(value))
    elif isinstance(data, list):
        for item in data:
            found.extend(flatten_strings(item))
    return found


def is_ignored_doc_target(tool_input: dict[str, Any]) -> bool:
    """Evita falsos positivos al redactar documentación o archivos del propio kit."""
    raw_path = str(
        tool_input.get("file_path")
        or tool_input.get("path")
        or tool_input.get("target_file")
        or ""
    ).replace("\\", "/")
    lowered = raw_path.lower()
    filename = Path(lowered).name
    if filename in IGNORED_WRITE_FILES:
        return True
    return any(prefix in lowered for prefix in IGNORED_WRITE_PREFIXES)


def evaluate_tool_call(payload: dict[str, Any]) -> dict[str, str]:
    """Evalúa si la invocación de herramienta debe permitirse o bloquearse."""
    tool_name = str(payload.get("tool_name", "")).strip()
    tool_input = payload.get("tool_input") or {}
    cwd = str(payload.get("cwd") or os.getcwd())

    if tool_name in READ_ONLY_TOOLS:
        return {"decision": "allow"}

    if tool_name in WRITE_TOOLS and isinstance(tool_input, dict) and is_ignored_doc_target(tool_input):
        return {"decision": "allow"}

    forbidden_domains = get_forbidden_domains(cwd)
    texts = flatten_strings(tool_input)
    joined_text = "\n".join(texts)

    # 1. Bloqueo de comandos destructivos (solo en ejecución de comandos/herramientas no-escritura)
    if tool_name not in WRITE_TOOLS:
        for label, pattern in DESTRUCTIVE_PATTERNS:
            if pattern.search(joined_text):
                return {
                    "decision": "deny",
                    "reason": (
                        f"[QA GUARDRAIL] Acción bloqueada ({label}). "
                        "No se permiten comandos destructivos automáticos desde el agente."
                    ),
                }

    # 2. Bloqueo de URLs apuntando a producción
    urls = URL_REGEX.findall(joined_text)
    for url in urls:
        url_lower = url.lower()
        for domain in forbidden_domains:
            if domain in url_lower:
                return {
                    "decision": "deny",
                    "reason": (
                        f"[QA GUARDRAIL] Bloqueado intento de apuntar a entorno restringido/producción: "
                        f"'{url}' coincide con la regla '{domain}'. Usa QA_BASE_URL de QA/Staging."
                    ),
                }

    # 3. Bloqueo de variables explícitas QA_ENV=prod / production en comandos
    if tool_name not in WRITE_TOOLS and re.search(
        r"\b(QA_ENV|NODE_ENV|APP_ENV)\s*=\s*['\"]?(prod|production)['\"]?\b",
        joined_text,
        re.IGNORECASE,
    ):
        return {
            "decision": "deny",
            "reason": (
                "[QA GUARDRAIL] Bloqueada ejecución con variable de entorno apuntando a producción "
                "(prod/production)."
            ),
        }

    return {"decision": "allow"}


def main() -> int:
    try:
        raw_input = sys.stdin.read().strip()
        payload = json.loads(raw_input) if raw_input else {}
    except json.JSONDecodeError:
        print(json.dumps({"decision": "allow"}))
        return 0

    result = evaluate_tool_call(payload)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
