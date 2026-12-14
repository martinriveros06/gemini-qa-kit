#!/usr/bin/env bash
set -euo pipefail

DRY_RUN=false
if [[ "${1:-}" == "--dry-run" ]]; then
  DRY_RUN=true
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "=== Instalador Gemini QA Kit (Linux/macOS) ==="
echo "Ruta del kit: ${REPO_ROOT}"

PYTHON_BIN="python3"
if ! command -v "${PYTHON_BIN}" >/dev/null 2>&1; then
  PYTHON_BIN="python"
fi

if ! command -v "${PYTHON_BIN}" >/dev/null 2>&1; then
  echo "[FAIL] Python 3.11+ no encontrado en PATH." >&2
  exit 1
fi

cd "${REPO_ROOT}"

echo ""
echo "[1/3] Ejecutando diagnostico (doctor.py)..."
"${PYTHON_BIN}" "scripts/doctor.py"

echo ""
echo "[2/3] Verificando archivo .env local..."
if [[ ! -f ".env" ]]; then
  if [[ "${DRY_RUN}" == "true" ]]; then
    echo "[DRY-RUN] Copiaria .env.example -> .env"
  else
    cp ".env.example" ".env"
    echo "[OK] Archivo .env creado desde .env.example."
  fi
else
  echo "[OK] Archivo .env ya existe (se conserva sin cambios)."
fi

echo ""
echo "[3/3] Enlazando extension en Gemini CLI..."
if ! command -v gemini >/dev/null 2>&1; then
  echo "[WARN] Comando 'gemini' no encontrado en PATH."
  echo "Instala Gemini CLI con: npm install -g @google/gemini-cli"
  echo "Luego ejecuta manualmente desde ${REPO_ROOT}: gemini extensions link ."
  exit 0
fi

if [[ "${DRY_RUN}" == "true" ]]; then
  echo "[DRY-RUN] Ejecutaria: gemini extensions link ."
else
  gemini extensions link .
  echo ""
  echo "[LISTO] gemini-qa-kit instalado y enlazado correctamente."
  echo "Abre Gemini CLI y prueba /qa:casos, /qa:bug o /qa:triage."
fi
