#!/usr/bin/env python3
"""Hook AfterAgent: Quality Gate contra secretos hardcodeados, sleeps fijos y XPaths absolutos."""

from __future__ import annotations

import json
import re
import sys
from typing import Any

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub Token", re.compile(r"\b(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("Google API Key", re.compile(r"\bAIza[0-9A-Za-z\-_]{30,}\b")),
    ("Clave privada embebida", re.compile(r"-----BEGIN (RSA |EC |OPENSSH |)PRIVATE KEY-----")),
    (
        "Credencial hardcodeada",
        re.compile(
            r"""(?i)\b(password|passwd|api_key|apikey|secret_key|access_token)\b\s*[:=]\s*['"](?!<|\$\{|os\.environ|process\.env|REDACTED|TU_|YOUR_|EJEMPLO|EXAMPLE|dummy|fake|test_)[A-Za-z0-9_\-\.!@#$%^&*]{8,}['"]"""
        ),
    ),
]

CODE_BLOCK_REGEX = re.compile(
    r"```(?:python|py|typescript|ts|javascript|js|java|csharp|cs)\s*\n(.*?)```",
    re.DOTALL | re.IGNORECASE,
)

ANTI_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Espera fija prohibida (time.sleep)", re.compile(r"\btime\.sleep\s*\(")),
    ("Espera fija prohibida (Thread.sleep)", re.compile(r"\bThread\.sleep\s*\(")),
    ("Espera fija prohibida (waitForTimeout)", re.compile(r"\bwaitForTimeout\s*\(")),
    ("XPath absoluto frágil (/html/body/...)", re.compile(r"['\"]/html/body/[^'\"]+['\"]")),
]


def scan_response(text: str) -> tuple[list[str], list[str]]:
    """Escanea el texto en busca de secretos y antipatrones en bloques de código."""
    secret_findings: list[str] = []
    code_findings: list[str] = []

    for label, pattern in SECRET_PATTERNS:
        if pattern.search(text):
            secret_findings.append(label)

    code_blocks = CODE_BLOCK_REGEX.findall(text)
    for block in code_blocks:
        for label, pattern in ANTI_PATTERNS:
            if pattern.search(block) and label not in code_findings:
                code_findings.append(label)

    return secret_findings, code_findings


def evaluate_after_agent(payload: dict[str, Any]) -> dict[str, Any]:
    """Evalúa la respuesta final del agente evitando bucles infinitos."""
    # Previene bucle infinito si el agente ya está en su reintento por hook
    if payload.get("stop_hook_active"):
        return {"decision": "allow"}

    response_text = str(payload.get("prompt_response") or "")
    if not response_text:
        return {"decision": "allow"}

    secrets, antipatterns = scan_response(response_text)

    if not secrets and not antipatterns:
        return {"decision": "allow"}

    reasons: list[str] = []
    if secrets:
        reasons.append(
            "Se detectaron posibles secretos/credenciales sin enmascarar: "
            + ", ".join(secrets)
            + ". Reemplázalos por variables de entorno o [REDACTED]."
        )
    if antipatterns:
        reasons.append(
            "Se detectaron antipatrones de automatización QA en el código: "
            + ", ".join(antipatterns)
            + ". Usa esperas explícitas (WebDriverWait / web-first assertions) y selectores resilientes."
        )

    return {
        "decision": "deny",
        "reason": "[QA QUALITY GATE] " + " ".join(reasons),
    }


def main() -> int:
    try:
        raw_input = sys.stdin.read().strip()
        payload = json.loads(raw_input) if raw_input else {}
    except json.JSONDecodeError:
        print(json.dumps({"decision": "allow"}))
        return 0

    result = evaluate_after_agent(payload)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
