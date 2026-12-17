#!/usr/bin/env python3
"""Interfaz Web Visual (QA Studio) para Gemini QA Kit con Reglas de Negocio, Scope Drift, Playwright MCP y ZIP a Drive."""

from __future__ import annotations

import base64
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
import webbrowser
import zipfile
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse


def resolve_kit_root() -> Path:
    """Localiza la raíz real de gemini-qa-kit donde residen commands/qa y skills/."""
    candidates = [
        Path(__file__).resolve().parent.parent,
        Path(r"C:\gemini-qa-kit"),
        Path.cwd(),
        Path.home() / ".gemini" / "extensions" / "gemini-qa-kit",
    ]
    for cand in candidates:
        if (cand / "commands" / "qa").is_dir() and (cand / "skills").is_dir():
            return cand.resolve()
    return Path(__file__).resolve().parent.parent


KIT_ROOT = resolve_kit_root()
DEFAULT_WORKSPACE = (
    Path(r"C:\qa-sandbox") if Path(r"C:\qa-sandbox").exists() else Path.cwd()
)
IGNORED_DIRS = {
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "entregas-zip",
    ".playwright-mcp",
}
BROWSER_COMMANDS = {"auditar-red", "a11y-perf", "e2e", "heal", "drift-check"}


def get_gemini_settings_path() -> Path:
    return Path.home() / ".gemini" / "settings.json"


def check_playwright_mcp() -> bool:
    settings_path = get_gemini_settings_path()
    if not settings_path.is_file():
        return False
    try:
        data = json.loads(settings_path.read_text(encoding="utf-8-sig"))
        servers = data.get("mcpServers", {})
        return isinstance(servers, dict) and "playwright" in servers
    except Exception:  # noqa: BLE001
        return False


def ensure_playwright_mcp() -> tuple[bool, str]:
    """Registra y habilita el servidor MCP de Playwright en ~/.gemini/settings.json."""
    settings_path = get_gemini_settings_path()
    try:
        settings_path.parent.mkdir(parents=True, exist_ok=True)
        data: dict[str, Any] = {}
        if settings_path.is_file():
            data = json.loads(settings_path.read_text(encoding="utf-8-sig"))
        mcp_servers = data.setdefault("mcpServers", {})
        mcp_servers["playwright"] = {
            "command": "npx",
            "args": ["-y", "@playwright/mcp@latest"],
            "trust": True,
        }
        settings_path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        return True, str(settings_path)
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)


def detect_google_drive_dir() -> str:
    """Detecta automáticamente la carpeta sincronizada de Google Drive en Windows/macOS/Linux."""
    env_drive = os.getenv("QA_GDRIVE_DIR", "").strip()
    if env_drive:
        return env_drive

    candidates = [
        Path(r"G:\Mi unidad\QA-Reportes"),
        Path(r"G:\My Drive\QA-Reportes"),
        Path.home() / "Google Drive" / "QA-Reportes",
        Path.home() / "Mi unidad" / "QA-Reportes",
    ]
    for candidate in candidates:
        if candidate.parent.exists():
            return str(candidate)
    return ""


def load_commands() -> list[dict[str, str]]:
    commands_dir = KIT_ROOT / "commands" / "qa"
    items: list[dict[str, str]] = []
    if not commands_dir.is_dir():
        return items

    for path in sorted(commands_dir.glob("*.toml")):
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8-sig"))
        except Exception:  # noqa: BLE001
            continue
        items.append(
            {
                "id": path.stem,
                "label": f"/qa:{path.stem}",
                "description": str(data.get("description", "")).strip(),
                "prompt_template": str(data.get("prompt", "")).strip(),
            }
        )
    return items


def load_skills() -> list[dict[str, str]]:
    skills_dir = KIT_ROOT / "skills"
    items: list[dict[str, str]] = []
    if not skills_dir.is_dir():
        return items

    skill_files = sorted(
        [
            p
            for p in skills_dir.rglob("*")
            if p.is_file() and p.name.lower() == "skill.md"
        ],
        key=lambda p: p.parent.name.lower(),
    )

    seen_ids: set[str] = set()
    for skill_md in skill_files:
        skill_id = skill_md.parent.name
        if skill_id in seen_ids:
            continue
        seen_ids.add(skill_id)

        raw = skill_md.read_text(encoding="utf-8-sig", errors="replace")
        desc = ""
        fm_match = re.match(r"^---\s*\n(.*?)\n---", raw, re.S)
        if fm_match:
            for line in fm_match.group(1).splitlines():
                if line.strip().startswith("description:"):
                    desc = line.split(":", 1)[1].strip().strip('"').strip("'")
                    break
        if not desc:
            for line in raw.splitlines():
                clean = line.strip().lstrip("#").strip()
                if (
                    clean
                    and not clean.startswith("---")
                    and not clean.startswith("name:")
                ):
                    desc = clean
                    break

        items.append(
            {
                "id": skill_id,
                "path": str(skill_md),
                "description": desc,
            }
        )
    return items


def list_recent_zips(workspace: Path) -> list[dict[str, str]]:
    zip_dir = workspace / "entregas-zip"
    if not zip_dir.is_dir():
        return []
    zips = sorted(zip_dir.glob("*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)[
        :6
    ]
    results: list[dict[str, str]] = []
    for zf in zips:
        size_kb = max(1, round(zf.stat().st_size / 1024))
        created = datetime.fromtimestamp(zf.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
        results.append(
            {
                "name": zf.name,
                "path": str(zf),
                "size": f"{size_kb} KB",
                "created": created,
            }
        )
    return results


def snapshot_files(workspace: Path) -> dict[Path, float]:
    state: dict[Path, float] = {}
    if not workspace.exists():
        return state
    for root_str, dirs, files in os.walk(workspace):
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]
        root_path = Path(root_str)
        for fname in files:
            fpath = root_path / fname
            try:
                state[fpath] = fpath.stat().st_mtime
            except OSError:
                continue
    return state


def resolve_kit_references(prompt_text: str) -> str:
    """Convierte rutas relativas del kit (rules/..., skills/..., templates/...) a rutas absolutas."""

    def _repl(match: re.Match[str]) -> str:
        rel = match.group(1)
        candidate = KIT_ROOT / rel
        if candidate.is_file():
            return f"`{candidate.as_posix()}`"
        return match.group(0)

    return re.sub(r"`((?:rules|skills|templates|memory)/[^`]+)`", _repl, prompt_text)


def build_final_prompt(
    command_id: str,
    user_prompt: str,
    selected_skills: list[str],
    attached_rel_path: str | None,
    target_url: str = "",
    module_name: str = "",
) -> str:
    commands = {c["id"]: c for c in load_commands()}
    cmd_obj = commands.get(command_id)

    args_parts = [user_prompt.strip()]
    if module_name.strip():
        args_parts.append(f"Módulo o componente objetivo: {module_name.strip()}")
    if target_url.strip():
        args_parts.append(f"URL objetivo: {target_url.strip()}")
    if attached_rel_path:
        args_parts.append(
            f"Archivo adjunto proporcionado por el usuario en el workspace: @{attached_rel_path}"
        )
    full_args = "\n\n".join(p for p in args_parts if p)

    if cmd_obj and cmd_obj["prompt_template"]:
        base_prompt = cmd_obj["prompt_template"].replace("{{args}}", full_args)
    else:
        base_prompt = full_args

    base_prompt = resolve_kit_references(base_prompt)

    if selected_skills:
        skills_map = {s["id"]: s["path"] for s in load_skills()}
        skill_paths = "\n".join(
            f"- `{Path(skills_map[s]).as_posix()}`"
            for s in selected_skills
            if s in skills_map
        )
        if skill_paths:
            base_prompt = (
                f"{base_prompt}\n\n"
                "Skills adicionales seleccionados por el usuario (léelos y aplícalos obligatoriamente):\n"
                f"{skill_paths}\n"
            )

    return base_prompt


def open_local_folder(folder_str: str) -> tuple[bool, str]:
    target = Path(folder_str).expanduser()
    if target.is_file():
        target = target.parent
    if not target.exists():
        return False, f"La carpeta no existe todavía: {target}"
    try:
        if os.name == "nt":
            os.startfile(str(target))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(target)])
        else:
            subprocess.Popen(["xdg-open", str(target)])
        return True, str(target)
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)


def run_gemini_job(payload: dict[str, Any]) -> dict[str, Any]:
    workspace = (
        Path(str(payload.get("workspace") or DEFAULT_WORKSPACE)).expanduser().resolve()
    )
    workspace.mkdir(parents=True, exist_ok=True)

    command_id = str(payload.get("command") or "casos").strip()
    user_prompt = str(payload.get("prompt") or "").strip()
    target_url = str(payload.get("target_url") or "").strip()
    module_name = str(payload.get("module_name") or "").strip()
    selected_skills = [str(s) for s in payload.get("skills", []) if str(s).strip()]
    drive_dir_raw = str(payload.get("drive_dir") or "").strip()
    auto_approve = bool(payload.get("auto_approve", True))
    open_html = bool(payload.get("open_html", False))

    if not user_prompt:
        return {
            "ok": False,
            "error": "Escribe o selecciona una plantilla en el cuadro de solicitud.",
        }

    if (command_id in BROWSER_COMMANDS or target_url) and not check_playwright_mcp():
        ensure_playwright_mcp()

    attached_rel_path: str | None = None
    attachment = payload.get("attachment")
    if (
        isinstance(attachment, dict)
        and attachment.get("name")
        and attachment.get("content_b64")
    ):
        safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", Path(str(attachment["name"])).name)
        uploads_dir = workspace / "uploads"
        uploads_dir.mkdir(parents=True, exist_ok=True)
        dest_file = uploads_dir / safe_name
        dest_file.write_bytes(base64.b64decode(str(attachment["content_b64"])))
        attached_rel_path = f"uploads/{safe_name}"

    gemini_bin = shutil.which("gemini")
    if not gemini_bin:
        return {
            "ok": False,
            "error": "No se encontró el ejecutable 'gemini' en el PATH del sistema.",
        }

    before_state = snapshot_files(workspace)
    final_prompt = build_final_prompt(
        command_id,
        user_prompt,
        selected_skills,
        attached_rel_path,
        target_url=target_url,
        module_name=module_name,
    )

    task_file = workspace / ".qa_studio_task.md"
    task_file.write_text(final_prompt, encoding="utf-8")

    single_line_trigger = (
        "Lee y ejecuta paso a paso todas las instrucciones contenidas en @.qa_studio_task.md "
        "y cumple la solicitud del usuario ahora mismo sin pedir confirmación inicial."
    )
    cli_args = [gemini_bin, "-p", single_line_trigger]
    if auto_approve:
        cli_args.append("-y")

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["QA_AUTO_OPEN_REPORT"] = "true" if open_html else "false"

    try:
        proc = subprocess.run(
            cli_args,
            cwd=str(workspace),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=360,
        )
    except subprocess.TimeoutExpired:
        task_file.unlink(missing_ok=True)
        return {
            "ok": False,
            "error": "La ejecución superó el tiempo límite de 6 minutos.",
        }
    except Exception as exc:  # noqa: BLE001
        task_file.unlink(missing_ok=True)
        return {"ok": False, "error": f"Error al ejecutar Gemini CLI: {exc}"}
    finally:
        task_file.unlink(missing_ok=True)

    after_state = snapshot_files(workspace)
    changed_files: list[Path] = []
    for fpath, mtime in after_state.items():
        if fpath not in before_state or mtime > before_state[fpath] + 0.01:
            if "uploads" not in fpath.parts and fpath.name != ".qa_studio_task.md":
                changed_files.append(fpath)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    zip_name = f"QA_{command_id}_{timestamp}.zip"
    local_zip_dir = workspace / "entregas-zip"
    local_zip_dir.mkdir(parents=True, exist_ok=True)
    local_zip_path = local_zip_dir / zip_name

    summary_md = (
        f"# Resumen de Ejecución — QA Studio\n\n"
        f"- **Fecha y Hora:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"- **Tarea / Comando:** `/qa:{command_id}`\n"
        f"- **Módulo:** {module_name or 'No especificado'}\n"
        f"- **URL objetivo:** {target_url or 'No especificada'}\n"
        f"- **Skills activos:** {', '.join(selected_skills) if selected_skills else 'Ninguno adicional'}\n"
        f"- **Workspace:** `{workspace}`\n"
        f"- **Código salida CLI:** `{proc.returncode}`\n\n"
        f"## Solicitud del Usuario\n\n{user_prompt}\n\n"
        f"## Respuesta en Consola de Gemini CLI\n\n```\n{(proc.stdout or '').strip()}\n```\n"
    )

    with zipfile.ZipFile(local_zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("00_RESUMEN_EJECUCION.md", summary_md.encode("utf-8"))
        for fpath in sorted(changed_files):
            rel = fpath.relative_to(workspace)
            zf.write(fpath, arcname=str(rel))

    drive_saved_path: str | None = None
    drive_warning: str | None = None
    if drive_dir_raw:
        try:
            drive_target_dir = Path(drive_dir_raw).expanduser()
            drive_target_dir.mkdir(parents=True, exist_ok=True)
            drive_dest = drive_target_dir / zip_name
            shutil.copy2(local_zip_path, drive_dest)
            drive_saved_path = str(drive_dest)
        except Exception as exc:  # noqa: BLE001
            drive_warning = (
                f"No se pudo copiar a la ruta de Drive ({drive_dir_raw}): {exc}"
            )

    html_reports = [
        str(p.relative_to(workspace))
        for p in sorted(changed_files)
        if p.suffix.lower() == ".html"
    ]

    return {
        "ok": proc.returncode == 0,
        "returncode": proc.returncode,
        "stdout": (proc.stdout or "").strip(),
        "stderr": (proc.stderr or "").strip(),
        "zip_local": str(local_zip_path),
        "zip_drive": drive_saved_path,
        "drive_warning": drive_warning,
        "files": [str(p.relative_to(workspace)) for p in sorted(changed_files)],
        "html_reports": html_reports,
        "workspace": str(workspace),
        "recent_zips": list_recent_zips(workspace),
        "mcp_active": check_playwright_mcp(),
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Gemini QA Studio — Centro de Control QA</title>
  <style>
    :root {
      --bg: #070b14;
      --panel: #0f172a;
      --card: #1e293b;
      --card-hover: #263449;
      --border: #334155;
      --text: #f8fafc;
      --muted: #94a3b8;
      --accent: #3b82f6;
      --accent-soft: rgba(59, 130, 246, 0.16);
      --ok: #10b981;
      --warn: #f59e0b;
      --err: #ef4444;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: radial-gradient(circle at top right, #111c38 0%, var(--bg) 55%);
      color: var(--text);
      line-height: 1.5;
    }
    header {
      background: rgba(15, 23, 42, 0.92);
      backdrop-filter: blur(10px);
      border-bottom: 1px solid var(--border);
      padding: 18px 32px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 12px;
      position: sticky;
      top: 0;
      z-index: 30;
    }
    .brand { display: flex; align-items: center; gap: 12px; }
    .brand-logo {
      width: 38px;
      height: 38px;
      border-radius: 10px;
      background: linear-gradient(135deg, #2563eb, #06b6d4);
      display: flex;
      align-items: center;
      justify-content: center;
      font-weight: 800;
      font-size: 16px;
      color: #fff;
      box-shadow: 0 4px 14px rgba(37, 99, 235, 0.4);
    }
    header h1 { margin: 0; font-size: 19px; font-weight: 700; }
    header .sub { color: var(--muted); font-size: 12.5px; }
    .header-actions { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
    .btn-ghost {
      background: var(--card);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 7px 12px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
    }
    .btn-ghost:hover { border-color: var(--accent); background: var(--card-hover); }
    .btn-mcp-ok {
      background: rgba(16, 185, 129, 0.16);
      color: #6ee7b7;
      border: 1px solid rgba(16, 185, 129, 0.5);
    }
    .btn-mcp-off {
      background: rgba(245, 158, 11, 0.16);
      color: #fcd34d;
      border: 1px solid rgba(245, 158, 11, 0.5);
    }

    .layout {
      max-width: 1340px;
      margin: 24px auto;
      padding: 0 22px 56px;
      display: grid;
      grid-template-columns: 1.25fr 0.75fr;
      gap: 22px;
    }
    @media (max-width: 1040px) { .layout { grid-template-columns: 1fr; } }

    .box {
      background: rgba(15, 23, 42, 0.94);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 22px;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.25);
    }
    .step-title {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin: 0 0 12px;
      font-size: 13px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: #93c5fd;
      font-weight: 700;
    }

    .cat-tabs {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      margin-bottom: 14px;
    }
    .cat-tab {
      background: var(--card);
      color: var(--muted);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 6px 14px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.15s ease;
    }
    .cat-tab:hover { color: var(--text); border-color: #60a5fa; }
    .cat-tab.active {
      background: var(--accent);
      color: #fff;
      border-color: var(--accent);
      box-shadow: 0 2px 10px rgba(59, 130, 246, 0.35);
    }

    .task-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(225px, 1fr));
      gap: 10px;
      margin-bottom: 18px;
    }
    .task-card {
      background: var(--card);
      border: 1.5px solid var(--border);
      border-radius: 10px;
      padding: 12px;
      cursor: pointer;
      transition: all 0.15s ease;
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .task-card:hover { background: var(--card-hover); border-color: #60a5fa; transform: translateY(-1px); }
    .task-card.selected {
      background: var(--accent-soft);
      border-color: var(--accent);
      box-shadow: 0 0 0 1px var(--accent);
    }
    .task-card-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 6px;
    }
    .task-title { font-weight: 700; font-size: 13.5px; color: #f8fafc; }
    .task-code {
      font-size: 10.5px;
      font-family: Consolas, monospace;
      color: #93c5fd;
      background: rgba(15, 23, 42, 0.7);
      padding: 2px 6px;
      border-radius: 5px;
    }
    .task-sub { font-size: 12px; color: var(--muted); line-height: 1.35; }

    .presets-bar {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      margin: 10px 0;
    }
    .presets-label { font-size: 12px; color: #93c5fd; font-weight: 600; }
    .preset-chip {
      background: rgba(59, 130, 246, 0.14);
      color: #dbeafe;
      border: 1px solid rgba(96, 165, 250, 0.4);
      border-radius: 999px;
      padding: 4px 11px;
      font-size: 12px;
      cursor: pointer;
    }
    .preset-chip:hover { background: var(--accent); color: #fff; }

    label.field-label {
      display: block;
      font-size: 12.5px;
      font-weight: 600;
      margin: 12px 0 5px;
      color: #e2e8f0;
    }
    input[type="text"], textarea {
      width: 100%;
      background: var(--card);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 9px;
      padding: 10px 12px;
      font-size: 13.5px;
      font-family: inherit;
    }
    textarea { min-height: 115px; resize: vertical; }
    input:focus, textarea:focus { outline: none; border-color: var(--accent); }

    .row-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
    @media (max-width: 640px) { .row-2 { grid-template-columns: 1fr; } }

    .skills-dropdown {
      position: relative;
      width: 100%;
      margin-bottom: 8px;
    }
    .skills-trigger {
      width: 100%;
      background: var(--card);
      color: var(--text);
      border: 1.5px solid var(--border);
      border-radius: 9px;
      padding: 11px 14px;
      font-size: 13.5px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      cursor: pointer;
      text-align: left;
    }
    .skills-trigger:hover { border-color: var(--accent); }
    .skills-dropdown.open .skills-trigger {
      border-color: var(--accent);
      box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.25);
    }
    .skills-trigger-left {
      display: flex;
      align-items: center;
      gap: 10px;
      overflow: hidden;
    }
    .skills-trigger-text {
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      color: #e2e8f0;
    }
    .skills-arrow {
      font-size: 12px;
      color: #93c5fd;
      transition: transform 0.15s ease;
      flex-shrink: 0;
    }
    .skills-dropdown.open .skills-arrow { transform: rotate(180deg); }

    .skills-menu {
      display: none;
      position: absolute;
      left: 0;
      right: 0;
      top: calc(100% + 6px);
      background: #131c31;
      border: 1.5px solid var(--accent);
      border-radius: 10px;
      box-shadow: 0 18px 40px rgba(0, 0, 0, 0.72);
      z-index: 50;
      overflow: hidden;
    }
    .skills-dropdown.open .skills-menu { display: block; }

    .dd-header {
      padding: 10px 12px;
      background: #0f172a;
      border-bottom: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
    }
    .dd-select-all {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 13px;
      font-weight: 700;
      color: #93c5fd;
      cursor: pointer;
      user-select: none;
    }
    .dd-select-all input {
      width: 16px;
      height: 16px;
      accent-color: var(--ok);
      cursor: pointer;
    }
    .dd-search {
      width: 190px !important;
      padding: 6px 10px !important;
      font-size: 12.5px !important;
    }
    .dd-list {
      max-height: 270px;
      overflow-y: auto;
      padding: 6px;
    }
    .dd-item {
      display: flex;
      align-items: flex-start;
      gap: 10px;
      padding: 8px 10px;
      border-radius: 7px;
      cursor: pointer;
      transition: background 0.12s ease;
    }
    .dd-item:hover { background: rgba(59, 130, 246, 0.16); }
    .dd-item.checked { background: rgba(16, 185, 129, 0.14); }
    .dd-item input[type="checkbox"] {
      width: 16px;
      height: 16px;
      margin-top: 2px;
      accent-color: var(--ok);
      cursor: pointer;
      flex-shrink: 0;
    }
    .dd-item-title {
      font-size: 13px;
      font-weight: 700;
      color: #f8fafc;
    }
    .dd-item-desc {
      font-size: 11.5px;
      color: var(--muted);
      line-height: 1.35;
    }
    .dd-footer {
      padding: 8px 12px;
      background: #0f172a;
      border-top: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 12px;
      color: var(--muted);
    }

    .selected-pills {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-top: 6px;
    }
    .sel-pill {
      background: rgba(16, 185, 129, 0.16);
      border: 1px solid rgba(16, 185, 129, 0.45);
      color: #a7f3d0;
      border-radius: 999px;
      padding: 3px 10px;
      font-size: 11.5px;
      font-weight: 600;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .sel-pill button {
      background: none;
      border: none;
      color: #a7f3d0;
      cursor: pointer;
      font-weight: 800;
      padding: 0;
      font-size: 13px;
      line-height: 1;
    }

    .skill-counter {
      font-size: 11.5px;
      background: var(--accent-soft);
      color: #93c5fd;
      padding: 2px 9px;
      border-radius: 999px;
      font-weight: 700;
      flex-shrink: 0;
    }
    .btn-mini {
      background: var(--card);
      color: #e2e8f0;
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 5px 10px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
    }
    .btn-mini:hover { border-color: var(--accent); color: #fff; }

    .file-drop {
      background: var(--card);
      border: 1px dashed #475569;
      border-radius: 9px;
      padding: 10px 12px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
      font-size: 12.5px;
      color: var(--muted);
    }

    .checks-row {
      display: flex;
      gap: 18px;
      flex-wrap: wrap;
      margin-top: 14px;
      font-size: 13px;
      color: #cbd5e1;
    }
    .btn-run {
      margin-top: 16px;
      width: 100%;
      background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
      color: #fff;
      border: none;
      border-radius: 10px;
      padding: 14px 18px;
      font-size: 15px;
      font-weight: 700;
      cursor: pointer;
      box-shadow: 0 6px 20px rgba(37, 99, 235, 0.35);
    }
    .btn-run:hover { filter: brightness(1.08); }
    .btn-run:disabled { opacity: 0.6; cursor: wait; }

    .status-pill {
      display: inline-block;
      padding: 5px 12px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 700;
      margin-bottom: 12px;
    }
    .pill-idle { background: #1e293b; color: #cbd5e1; border: 1px solid var(--border); }
    .pill-run { background: #1d4ed8; color: #dbeafe; }
    .pill-ok { background: #065f46; color: #d1fae5; }
    .pill-err { background: #7f1d1d; color: #fee2e2; }

    .artifact-card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 9px;
      padding: 11px 13px;
      margin-bottom: 10px;
      font-size: 12.5px;
      word-break: break-all;
    }
    .artifact-card a { color: #60a5fa; text-decoration: none; font-weight: 700; }
    .artifact-card a:hover { text-decoration: underline; }

    pre.console {
      background: #030712;
      border: 1px solid var(--border);
      border-radius: 9px;
      padding: 12px;
      font-size: 12px;
      max-height: 290px;
      overflow: auto;
      white-space: pre-wrap;
      color: #e2e8f0;
    }
    .history-item {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      padding: 8px 10px;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 8px;
      margin-bottom: 6px;
      font-size: 12px;
    }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <div class="brand-logo">QA</div>
      <div>
        <h1>Gemini QA Studio</h1>
        <div class="sub">Control de Reglas de Negocio &bull; Reportes ejecutivos HTML &bull; Respaldo ZIP en Google Drive</div>
      </div>
    </div>
    <div class="header-actions">
      <button type="button" class="btn-ghost" id="btn-mcp-status">Playwright MCP</button>
      <button type="button" class="btn-ghost" id="btn-open-rules">Abrir Reglas</button>
      <button type="button" class="btn-ghost" id="btn-open-drive">Abrir Carpeta Drive</button>
      <button type="button" class="btn-ghost" id="btn-open-ws">Abrir ZIP Local</button>
    </div>
  </header>

  <main class="layout">
    <section class="box">
      <div class="step-title">
        <span>Paso 1 &bull; Elige qué quieres hacer</span>
        <span id="active-cmd-badge" class="task-code">/qa:sync-reglas</span>
      </div>

      <div class="cat-tabs" id="cat-tabs"></div>
      <div class="task-grid" id="task-grid"></div>

      <div class="step-title" style="margin-top: 6px;">
        <span>Paso 2 &bull; Completa o elige una plantilla rápida</span>
      </div>

      <div class="row-2">
        <div>
          <label class="field-label" for="module_name">Módulo / Funcionalidad (opcional)</label>
          <input type="text" id="module_name" placeholder="Ej: Perfilamiento, Login Corporativo, Pagos..." />
        </div>
        <div>
          <label class="field-label" for="target_url">URL de QA / Staging (opcional)</label>
          <input type="text" id="target_url" placeholder="Ej: https://www.saucedemo.com/" />
        </div>
      </div>

      <div class="presets-bar" id="presets-bar"></div>

      <textarea id="prompt" placeholder="Pega aquí un cambio de alcance (correo/chat/Jira), describe qué quieres probar o elige una plantilla rápida de arriba..."></textarea>

      <label class="field-label">Adjuntar archivo o plantilla de empresa (opcional: .xlsx, .csv, .md, .json)</label>
      <div class="file-drop">
        <input type="file" id="attachment" />
        <button type="button" class="btn-mini" id="btn-clear-file">Quitar archivo</button>
      </div>

      <div class="step-title" style="margin-top: 18px;">
        <span>Paso 3 &bull; Skills especializados</span>
        <span class="skill-counter" id="skill-counter">0 de 0</span>
      </div>

      <div class="skills-dropdown" id="skills-dropdown">
        <button type="button" class="skills-trigger" id="skills-trigger">
          <span class="skills-trigger-left">
            <span class="skills-trigger-text" id="skills-trigger-text">Seleccionar skills especializados...</span>
          </span>
          <span class="skills-arrow">&#9660;</span>
        </button>

        <div class="skills-menu" id="skills-menu">
          <div class="dd-header">
            <label class="dd-select-all">
              <input type="checkbox" id="skills-select-all" />
              <span>Seleccionar todas</span>
            </label>
            <input type="text" class="dd-search" id="skill-search" placeholder="Buscar skill..." />
          </div>
          <div class="dd-list" id="skills-list"></div>
          <div class="dd-footer">
            <span>Marca las palomitas que necesites</span>
            <button type="button" class="btn-mini" id="btn-dd-done">Listo</button>
          </div>
        </div>
      </div>
      <div class="selected-pills" id="selected-pills"></div>

      <div class="row-2" style="margin-top: 10px;">
        <div>
          <label class="field-label" for="workspace">Carpeta de Trabajo</label>
          <input type="text" id="workspace" value="__DEFAULT_WS__" />
        </div>
        <div>
          <label class="field-label" for="drive_dir">Carpeta Google Drive (destino ZIP)</label>
          <input type="text" id="drive_dir" value="__DEFAULT_DRIVE__" placeholder="Ej: G:\Mi unidad\QA-Reportes" />
        </div>
      </div>

      <div class="checks-row">
        <label><input type="checkbox" id="auto_approve" checked /> Guardar archivos automáticamente (-y)</label>
        <label><input type="checkbox" id="open_html" checked /> Abrir reporte HTML al terminar</label>
      </div>

      <button type="button" class="btn-run" id="btn-run">Ejecutar Tarea y Guardar ZIP en Drive</button>
    </section>

    <section class="box">
      <div class="step-title">
        <span>Resultado y Entregables</span>
      </div>
      <div id="status-pill" class="status-pill pill-idle">Listo para ejecutar</div>
      <div id="artifacts"></div>

      <label class="field-label">Resumen en Consola</label>
      <pre class="console" id="console-out">Selecciona una tarjeta a la izquierda, elige una plantilla rápida si quieres escribir menos y presiona Ejecutar.</pre>

      <div class="step-title" style="margin-top: 18px;">
        <span>Últimos ZIP Generados</span>
      </div>
      <div id="recent-zips"></div>
    </section>
  </main>

  <script>
    const COMMANDS = __COMMANDS_JSON__;
    const SKILLS = __SKILLS_JSON__;
    const INITIAL_ZIPS = __RECENT_ZIPS_JSON__;
    let MCP_ACTIVE = __MCP_ACTIVE_JSON__;

    const CATEGORIES = [
      { id: 'reglas', label: 'Reglas & Alcance' },
      { id: 'diseno', label: 'Diseño & Matrices' },
      { id: 'auditoria', label: 'Auditoría & Navegador' },
      { id: 'automatizacion', label: 'Automatización & Código' },
      { id: 'defectos', label: 'Defectos & DevOps' }
    ];

    const TASK_META = {
      'sync-reglas': {
        cat: 'reglas',
        title: 'Actualizar Reglas de Negocio',
        sub: 'Versiona cambios de alcance en business-rules/, marca casos OBSOLETOS y arma confirmación para Dev/UI/PO.',
        presets: [
          { label: 'Demo: Reglas base de Perfilamiento', text: 'Registra la línea base v1.0 de reglas de negocio para el módulo Perfilamiento: 1) El usuario debe responder 5 preguntas obligatorias en un solo paso, 2) Se permite omitir el campo teléfono, 3) Al guardar muestra el perfil asignado (Conservador, Moderado o Arriesgado) y redirige al resumen.' },
          { label: 'Demo: Cambio de alcance en Perfilamiento', text: 'Actualiza las reglas del módulo Perfilamiento (avisado por UI/Producto hoy): el enfoque cambió a un flujo en 2 pasos (Datos de contacto + Cuestionario), ahora el teléfono es obligatorio y se agregó una pantalla intermedia de confirmación antes de mostrar el perfil. Identifica qué casos quedaron obsoletos y genera el mensaje de confirmación para el equipo.' },
          { label: 'Sincronizar cambio desde chat/correo', text: 'Procesa el siguiente cambio de alcance reportado por el equipo, actualiza el archivo del módulo en business-rules/, marca los casos de prueba impactados y redacta el mensaje de confirmación rápida para Dev/UI/PO: ' }
        ]
      },
      'drift-check': {
        cat: 'reglas',
        title: 'Detectar Cambios Silenciosos (Drift)',
        sub: 'Compara reglas vigentes vs. UI real (Playwright MCP) o código y alerta SCOPE_DRIFT antes de un falso verde.',
        presets: [
          { label: 'Demo: Detectar Drift en Perfilamiento', text: 'Contrasta las reglas vigentes en business-rules/perfilamiento.md contra lo que implementó UI hoy: la pantalla de Perfilamiento tiene 2 pasos, exige teléfono obligatorio y quitó el botón Guardar directo del paso 1. Detecta cada SCOPE_DRIFT, explica el riesgo de falso verde y genera el mensaje de confirmación para Dev/UI/PO.' },
          { label: 'Contrastar reglas vs. URL en vivo', text: 'Lee las reglas vigentes en business-rules/ para este módulo, abre la URL objetivo en modo solo lectura con Playwright MCP, compara campos, botones y textos reales contra las reglas y levanta alertas SCOPE_DRIFT si hay diferencias.' },
          { label: 'Contrastar reglas vs. cambios Git', text: 'Compara las reglas vigentes en business-rules/ contra el git diff reciente del repositorio para detectar cambios no comunicados en validaciones, formularios o endpoints.' }
        ]
      },
      'casos': {
        cat: 'diseno',
        title: 'Diseñar Casos de Prueba',
        sub: 'Crea matriz completa (feliz, bordes, negativos y Gherkin) con reporte HTML.',
        presets: [
          { label: 'Login con bloqueo 3 intentos', text: 'Diseña la matriz de casos de prueba para un formulario de login corporativo con correo, contraseña y bloqueo tras 3 intentos fallidos.' },
          { label: 'Transferencia con RUT y OTP', text: 'Diseña casos de prueba completos para una transferencia electrónica con validación de RUT chileno (Módulo 11), monto mínimo $1.000, tope diario $5.000.000 y confirmación por clave dinámica OTP.' },
          { label: 'Casos desde business-rules/', text: 'Lee las reglas vigentes en business-rules/ del módulo indicado y diseña la matriz de casos de prueba alineada al 100% con su última versión.' }
        ]
      },
      'matriz-empresa': {
        cat: 'diseno',
        title: 'Llenar Matriz de Empresa',
        sub: 'Respeta exactamente las columnas de tu Excel/CSV corporativo y exporta listo para Excel.',
        presets: [
          { label: 'Llenar con archivo adjunto', text: 'Usa la plantilla adjunta respetando exactamente sus columnas y genera los casos de prueba completos para el flujo solicitado.' },
          { label: 'Recuperación de contraseña', text: 'Llena la matriz corporativa para el flujo de recuperación de contraseña con envío de código OTP por correo y expiración en 5 minutos.' }
        ]
      },
      'test-plan': {
        cat: 'diseno',
        title: 'Plan de Pruebas (Test Plan)',
        sub: 'Estrategia QA, alcance, riesgos, criterios de entrada/salida y ambiente.',
        presets: [
          { label: 'Plan de salida a producción', text: 'Genera un Plan de Pruebas Senior QA para validar un nuevo módulo antes de salir a producción, incluyendo matriz de riesgos y criterios Go/No-Go.' }
        ]
      },
      'regresion': {
        cat: 'diseno',
        title: 'Suite de Regresión',
        sub: 'Selecciona pruebas críticas de humo (P0) y regresión tras cambios en código.',
        presets: [
          { label: 'Regresión post-despliegue', text: 'Define la suite mínima de humo (Smoke P0) y regresión prioritaria tras cambios en autenticación y pagos.' }
        ]
      },
      'test-data': {
        cat: 'diseno',
        title: 'Generador de Datos Sintéticos',
        sub: 'Crea fábricas de datos con RUT chileno Módulo 11, bordes y payloads negativos.',
        presets: [
          { label: 'Fábrica Python con RUT chileno', text: 'Crea un archivo tests/factories/qa_data_factory.py determinista con generador de RUT chileno válido e inválido (Módulo 11), correos, montos límite y payloads negativos.' }
        ]
      },
      'auditar-red': {
        cat: 'auditoria',
        title: 'Auditar Red y Errores Ocultos',
        sub: 'Detecta 404/500 silenciosos tras mensajes de éxito en UI usando navegador en vivo.',
        presets: [
          { label: 'Auditar botones de una web (solo lectura)', text: 'Inspección pública autorizada en modo estrictamente de solo lectura (sin enviar formularios ni crear cotizaciones reales). Abre la URL objetivo con Playwright MCP, identifica todos los botones principales, menús desplegables y CTAs visibles en la página de inicio, y verifica que: 1) estén habilitados y respondan al clic/interacción sin quedar bloqueados, 2) no arrojen errores de JavaScript en consola ni respuestas HTTP 404/500 al navegar, y 3) tengan etiquetas visibles o accesibles. Cierra el navegador al terminar y genera el reporte ejecutivo con el detalle de botones operativos y fallidos.' },
          { label: 'Auditar URL en vivo (Playwright)', text: 'Abre la URL objetivo con Playwright MCP, recorre los flujos principales, captura errores HTTP 4xx/5xx y consola, y genera el informe ejecutivo.' },
          { label: 'Auditar reportes JSON locales', text: 'Revisa los reportes de red generados en la carpeta reports/ del proyecto, filtra ruido y genera los tickets de defectos reales.' }
        ]
      },
      'a11y-perf': {
        cat: 'auditoria',
        title: 'Accesibilidad & Velocidad Web',
        sub: 'Audita cumplimiento WCAG 2.2 AA y métricas Core Web Vitals (LCP, CLS, TTFB).',
        presets: [
          { label: 'Auditar WCAG + Core Web Vitals', text: 'Audita accesibilidad WCAG 2.2 AA y tiempos de carga (TTFB, FCP, CLS) en la URL objetivo usando Playwright MCP y guarda el reporte ejecutivo.' }
        ]
      },
      'security-check': {
        cat: 'auditoria',
        title: 'Auditoría de Seguridad QA',
        sub: 'Verifica OWASP Top 10, control de acceso (IDOR/RBAC), XSS y cabeceras.',
        presets: [
          { label: 'Checklist OWASP y control de acceso', text: 'Realiza una revisión de seguridad QA enfocada en autenticación, control de roles (RBAC), exposición de datos sensibles y validación de entradas.' }
        ]
      },
      'load-test': {
        cat: 'auditoria',
        title: 'Prueba de Carga y Estrés',
        sub: 'Genera scripts k6 o Locust con ramp-up de usuarios y umbrales SLA (p95).',
        presets: [
          { label: 'Script k6 para 50 usuarios', text: 'Genera un script de carga en k6 (performance/load_test.js) simulando 50 usuarios concurrentes con ramp-up de 1 minuto y umbral p(95) < 500ms.' }
        ]
      },
      'e2e': {
        cat: 'automatizacion',
        title: 'Crear Tests E2E Web',
        sub: 'Genera automatización con Page Object Model y captura automática de errores de red.',
        presets: [
          { label: 'Playwright TypeScript E2E', text: 'Automatiza en TypeScript con Playwright (Page Object Model + auditoría de red 4xx/5xx) el flujo principal de login y navegación en la URL objetivo.' },
          { label: 'Python + pytest + Selenium 4', text: 'Automatiza en Python con pytest y Selenium 4 headless el flujo de inicio de sesión válido e inválido en la URL objetivo.' }
        ]
      },
      'api-tests': {
        cat: 'automatizacion',
        title: 'Crear Tests de API REST',
        sub: 'Valida códigos HTTP, cabeceras, tiempos y casos negativos de endpoints.',
        presets: [
          { label: 'Suite pytest para endpoints REST', text: 'Crea una suite de pruebas automatizadas de API en Python con pytest cubriendo respuestas 200/201, validación 400/422, autenticación 401/403 y 404.' }
        ]
      },
      'contract': {
        cat: 'automatizacion',
        title: 'Validar Contratos JSON / OpenAPI',
        sub: 'Detecta campos eliminados o tipos rotos en respuestas del backend.',
        presets: [
          { label: 'Validador estricto Pydantic/JSON', text: 'Genera pruebas de contrato API en Python con pytest y Pydantic para validar tipos estrictos, campos obligatorios y ausencia de datos sensibles.' }
        ]
      },
      'heal': {
        cat: 'automatizacion',
        title: 'Autocurar Selectores Rotos',
        sub: 'Inspecciona el DOM actualizado y reemplaza selectores fallidos por locators estables.',
        presets: [
          { label: 'Reparar selector roto en test', text: 'Inspecciona el DOM actualizado de la URL objetivo con Playwright MCP, identifica el nuevo selector resiliente y corrige el Page Object roto.' }
        ]
      },
      'bug': {
        cat: 'defectos',
        title: 'Reportar Defecto (Bug Report)',
        sub: 'Redacta ticket profesional con severidad, pasos, evidencia y causa raíz.',
        presets: [
          { label: 'Bug por falso éxito en UI', text: 'Genera un reporte de defecto formal para un flujo donde la interfaz muestra confirmación exitosa pero el backend responde error HTTP 500.' }
        ]
      },
      'triage': {
        cat: 'defectos',
        title: 'Triage de Fallos / Logs',
        sub: 'Clasifica errores entre Bug de Producto, Ambiente/Datos o Test Flaky.',
        presets: [
          { label: 'Analizar stacktrace o log de fallo', text: 'Analiza los errores y logs adjuntos, clasifica la causa probable (PRODUCT_BUG, ENVIRONMENT_OR_DATA o TEST_AUTOMATION_BUG) y define la acción recomendada.' }
        ]
      },
      'diff-review': {
        cat: 'defectos',
        title: 'Revisar Cambios Git (PR)',
        sub: 'Analiza git diff con enfoque Shift-Left, detecta riesgos y pruebas faltantes.',
        presets: [
          { label: 'Auditar cambios actuales del repo', text: 'Analiza los cambios recientes de Git en el workspace, identifica riesgos de regresión y genera el reporte ejecutivo de impacto.' }
        ]
      },
      'ci-pipeline': {
        cat: 'defectos',
        title: 'Generar Pipeline CI/CD QA',
        sub: 'Crea workflow GitHub Actions o GitLab CI publicando reportes HTML.',
        presets: [
          { label: 'Workflow GitHub Actions para QA', text: 'Genera un workflow en .github/workflows/qa-automation.yml para ejecutar las pruebas en cada Pull Request y publicar reports/ como artefacto.' }
        ]
      }
    };

    let activeCategory = 'reglas';
    let selectedCommandId = 'sync-reglas';

    function updateMcpButton() {
      const btn = document.getElementById('btn-mcp-status');
      if (MCP_ACTIVE) {
        btn.className = 'btn-ghost btn-mcp-ok';
        btn.textContent = 'Playwright MCP: Activo';
      } else {
        btn.className = 'btn-ghost btn-mcp-off';
        btn.textContent = 'Activar Playwright MCP';
      }
    }

    function renderCategories() {
      const container = document.getElementById('cat-tabs');
      container.innerHTML = '';
      CATEGORIES.forEach((cat) => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'cat-tab' + (cat.id === activeCategory ? ' active' : '');
        btn.textContent = cat.label;
        btn.addEventListener('click', () => {
          activeCategory = cat.id;
          renderCategories();
          renderTasks();
        });
        container.appendChild(btn);
      });
    }

    function renderTasks() {
      const grid = document.getElementById('task-grid');
      grid.innerHTML = '';

      COMMANDS.forEach((cmd) => {
        const meta = TASK_META[cmd.id] || {
          cat: 'diseno',
          title: cmd.id,
          sub: cmd.description,
          presets: []
        };
        if (meta.cat !== activeCategory) return;

        const card = document.createElement('div');
        card.className = 'task-card' + (cmd.id === selectedCommandId ? ' selected' : '');

        const top = document.createElement('div');
        top.className = 'task-card-top';

        const titleSpan = document.createElement('span');
        titleSpan.className = 'task-title';
        titleSpan.textContent = meta.title;

        const codeSpan = document.createElement('span');
        codeSpan.className = 'task-code';
        codeSpan.textContent = cmd.label;

        const subDiv = document.createElement('div');
        subDiv.className = 'task-sub';
        subDiv.textContent = meta.sub;

        top.appendChild(titleSpan);
        top.appendChild(codeSpan);
        card.appendChild(top);
        card.appendChild(subDiv);
        card.addEventListener('click', () => selectCommand(cmd.id));
        grid.appendChild(card);
      });
    }

    function selectCommand(cmdId) {
      selectedCommandId = cmdId;
      document.getElementById('active-cmd-badge').textContent = '/qa:' + cmdId;
      renderTasks();
      renderPresets();
    }

    function renderPresets() {
      const bar = document.getElementById('presets-bar');
      bar.innerHTML = '';
      const meta = TASK_META[selectedCommandId];
      const presets = (meta && meta.presets) ? meta.presets : [];
      if (!presets.length) return;

      const lbl = document.createElement('span');
      lbl.className = 'presets-label';
      lbl.textContent = 'Plantillas rápidas:';
      bar.appendChild(lbl);

      presets.forEach((p) => {
        const chip = document.createElement('button');
        chip.type = 'button';
        chip.className = 'preset-chip';
        chip.textContent = p.label;
        chip.addEventListener('click', () => {
          document.getElementById('prompt').value = p.text;
        });
        bar.appendChild(chip);
      });
    }

    function renderSkills() {
      const list = document.getElementById('skills-list');
      list.innerHTML = '';
      if (!Array.isArray(SKILLS) || !SKILLS.length) {
        const empty = document.createElement('div');
        empty.style.cssText = 'padding:10px;color:#94a3b8;font-size:12.5px';
        empty.textContent = 'No se encontraron carpetas en skills/';
        list.appendChild(empty);
        updateSkillsUI();
        return;
      }

      SKILLS.forEach((s) => {
        const label = document.createElement('label');
        label.className = 'dd-item';
        label.dataset.skillName = s.id.toLowerCase();

        const cb = document.createElement('input');
        cb.type = 'checkbox';
        cb.value = s.id;
        cb.addEventListener('change', updateSkillsUI);

        const textWrap = document.createElement('div');
        textWrap.className = 'dd-item-text';

        const titleDiv = document.createElement('div');
        titleDiv.className = 'dd-item-title';
        titleDiv.textContent = s.id;

        const descDiv = document.createElement('div');
        descDiv.className = 'dd-item-desc';
        descDiv.textContent = s.description;

        textWrap.appendChild(titleDiv);
        textWrap.appendChild(descDiv);
        label.appendChild(cb);
        label.appendChild(textWrap);
        list.appendChild(label);
      });
      updateSkillsUI();
    }

    function updateSkillsUI() {
      const items = Array.from(document.querySelectorAll('#skills-list .dd-item'));
      const selected = [];

      items.forEach((item) => {
        const cb = item.querySelector('input[type="checkbox"]');
        if (cb && cb.checked) {
          item.classList.add('checked');
          selected.push(cb.value);
        } else {
          item.classList.remove('checked');
        }
      });

      const total = items.length;
      const count = selected.length;
      document.getElementById('skill-counter').textContent = count + ' de ' + total;

      const master = document.getElementById('skills-select-all');
      if (master) {
        master.checked = total > 0 && count === total;
        master.indeterminate = count > 0 && count < total;
      }

      const triggerText = document.getElementById('skills-trigger-text');
      if (count === 0) {
        triggerText.textContent = 'Seleccionar skills especializados (' + total + ' disponibles)...';
      } else if (count === total) {
        triggerText.textContent = 'Todas las skills seleccionadas (' + count + ' de ' + total + ')';
      } else {
        triggerText.textContent = count + ' seleccionadas: ' + selected.join(', ');
      }

      const pills = document.getElementById('selected-pills');
      pills.innerHTML = '';
      selected.forEach((id) => {
        const pill = document.createElement('span');
        pill.className = 'sel-pill';

        const txt = document.createElement('span');
        txt.textContent = '✓ ' + id;

        const rmBtn = document.createElement('button');
        rmBtn.type = 'button';
        rmBtn.title = 'Quitar';
        rmBtn.textContent = '×';
        rmBtn.addEventListener('click', () => {
          const cb = document.querySelector('#skills-list input[value="' + id + '"]');
          if (cb) {
            cb.checked = false;
            updateSkillsUI();
          }
        });

        pill.appendChild(txt);
        pill.appendChild(rmBtn);
        pills.appendChild(pill);
      });
    }

    function toggleAllSkills(checked) {
      document.querySelectorAll('#skills-list .dd-item').forEach((item) => {
        if (item.style.display === 'none') return;
        const cb = item.querySelector('input[type="checkbox"]');
        if (cb) cb.checked = checked;
      });
      updateSkillsUI();
    }

    function filterSkills() {
      const q = document.getElementById('skill-search').value.trim().toLowerCase();
      document.querySelectorAll('#skills-list .dd-item').forEach((item) => {
        const name = item.dataset.skillName || '';
        const text = item.textContent.toLowerCase();
        item.style.display = (!q || name.includes(q) || text.includes(q)) ? 'flex' : 'none';
      });
    }

    function renderRecentZips(zips) {
      const container = document.getElementById('recent-zips');
      container.innerHTML = '';
      if (!Array.isArray(zips) || !zips.length) {
        const empty = document.createElement('div');
        empty.style.cssText = 'font-size:12.5px;color:#94a3b8';
        empty.textContent = 'Aún no hay paquetes ZIP generados en este workspace.';
        container.appendChild(empty);
        return;
      }

      zips.forEach((z) => {
        const row = document.createElement('div');
        row.className = 'history-item';

        const info = document.createElement('div');
        const title = document.createElement('strong');
        title.textContent = z.name;
        const meta = document.createElement('small');
        meta.style.color = '#94a3b8';
        meta.textContent = z.created + ' • ' + z.size;
        info.appendChild(title);
        info.appendChild(document.createElement('br'));
        info.appendChild(meta);

        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'btn-mini';
        btn.textContent = 'Abrir carpeta';
        btn.addEventListener('click', () => openSpecificPath(z.path));

        row.appendChild(info);
        row.appendChild(btn);
        container.appendChild(row);
      });
    }

    async function openSpecificPath(targetPath) {
      const resp = await fetch('/api/open-folder', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path: targetPath })
      });
      const data = await resp.json();
      if (!data.ok) alert(data.error || 'No se pudo abrir la carpeta.');
    }

    function readFileAsBase64(file) {
      return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => {
          const res = String(reader.result || '');
          const b64 = res.includes(',') ? res.split(',')[1] : res;
          resolve({ name: file.name, content_b64: b64 });
        };
        reader.onerror = reject;
        reader.readAsDataURL(file);
      });
    }

    async function runTask() {
      const btn = document.getElementById('btn-run');
      const pill = document.getElementById('status-pill');
      const artifacts = document.getElementById('artifacts');
      const consoleOut = document.getElementById('console-out');

      const promptVal = document.getElementById('prompt').value.trim();
      if (!promptVal) {
        alert('Escribe tu solicitud o haz clic en una plantilla rápida.');
        return;
      }

      document.getElementById('skills-dropdown').classList.remove('open');
      btn.disabled = true;
      pill.className = 'status-pill pill-run';
      pill.textContent = 'Ejecutando agente QA y generando ZIP...';
      artifacts.innerHTML = '';
      consoleOut.textContent = 'Procesando solicitud con Gemini CLI...';

      const selectedSkills = Array.from(document.querySelectorAll('#skills-list input:checked')).map((el) => el.value);
      const fileInput = document.getElementById('attachment');
      let attachment = null;
      if (fileInput.files && fileInput.files[0]) {
        attachment = await readFileAsBase64(fileInput.files[0]);
      }

      const payload = {
        workspace: document.getElementById('workspace').value.trim(),
        drive_dir: document.getElementById('drive_dir').value.trim(),
        command: selectedCommandId,
        module_name: document.getElementById('module_name').value.trim(),
        target_url: document.getElementById('target_url').value.trim(),
        skills: selectedSkills,
        prompt: promptVal,
        auto_approve: document.getElementById('auto_approve').checked,
        open_html: document.getElementById('open_html').checked,
        attachment
      };

      try {
        const resp = await fetch('/api/run', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload)
        });
        const data = await resp.json();

        if (!data.ok && data.error) {
          pill.className = 'status-pill pill-err';
          pill.textContent = 'Error en la ejecución';
          consoleOut.textContent = data.error;
          btn.disabled = false;
          return;
        }

        if (typeof data.mcp_active === 'boolean') {
          MCP_ACTIVE = data.mcp_active;
          updateMcpButton();
        }

        pill.className = data.ok ? 'status-pill pill-ok' : 'status-pill pill-err';
        pill.textContent = data.ok ? 'Completado y respaldado en ZIP' : 'Finalizado con observaciones';

        const addCard = (title, lines, borderColor) => {
          const card = document.createElement('div');
          card.className = 'artifact-card';
          if (borderColor) card.style.borderColor = borderColor;
          const strong = document.createElement('strong');
          strong.textContent = title;
          card.appendChild(strong);
          lines.forEach((line) => {
            card.appendChild(document.createElement('br'));
            if (typeof line === 'string') {
              card.appendChild(document.createTextNode(line));
            } else {
              card.appendChild(line);
            }
          });
          artifacts.appendChild(card);
        };

        if (data.zip_drive) addCard('Guardado en Google Drive:', [data.zip_drive], '#10b981');
        if (data.drive_warning) addCard('Aviso Drive:', [data.drive_warning], '#f59e0b');
        if (data.zip_local) addCard('ZIP Local con fecha/hora:', [data.zip_local], '');
        if (data.html_reports && data.html_reports.length > 0) {
          const links = data.html_reports.map((rel) => {
            const a = document.createElement('a');
            a.href = '/view?ws=' + encodeURIComponent(data.workspace) + '&file=' + encodeURIComponent(rel);
            a.target = '_blank';
            a.textContent = 'Ver Reporte Ejecutivo (' + rel + ')';
            return a;
          });
          addCard('Reporte Visual HTML:', links, '');
        }
        if (data.files && data.files.length > 0) {
          addCard('Archivos empaquetados (' + data.files.length + '):', data.files, '');
        }

        consoleOut.textContent = data.stdout || data.stderr || 'Sin salida en consola.';
        if (data.recent_zips) renderRecentZips(data.recent_zips);
      } catch (err) {
        pill.className = 'status-pill pill-err';
        pill.textContent = 'Error de conexión';
        consoleOut.textContent = String(err);
      } finally {
        btn.disabled = false;
      }
    }

    document.getElementById('btn-mcp-status').addEventListener('click', async () => {
      const resp = await fetch('/api/enable-mcp', { method: 'POST' });
      const data = await resp.json();
      if (data.ok) {
        MCP_ACTIVE = true;
        updateMcpButton();
        alert('Playwright MCP configurado y activo en:\n' + data.path);
      } else {
        alert('No se pudo configurar Playwright MCP: ' + data.error);
      }
    });

    document.getElementById('skills-trigger').addEventListener('click', (ev) => {
      ev.stopPropagation();
      document.getElementById('skills-dropdown').classList.toggle('open');
    });
    document.getElementById('skills-menu').addEventListener('click', (ev) => ev.stopPropagation());
    document.getElementById('btn-dd-done').addEventListener('click', () => {
      document.getElementById('skills-dropdown').classList.remove('open');
    });
    document.addEventListener('click', (ev) => {
      const dd = document.getElementById('skills-dropdown');
      if (dd && !dd.contains(ev.target)) dd.classList.remove('open');
    });
    document.getElementById('skills-select-all').addEventListener('change', (ev) => {
      toggleAllSkills(ev.target.checked);
    });
    document.getElementById('skill-search').addEventListener('input', filterSkills);
    document.getElementById('btn-clear-file').addEventListener('click', () => {
      document.getElementById('attachment').value = '';
    });
    document.getElementById('btn-open-rules').addEventListener('click', () => {
      const ws = document.getElementById('workspace').value.trim();
      if (!ws) { alert('Configura primero la carpeta de trabajo.'); return; }
      openSpecificPath(ws + '\\business-rules');
    });
    document.getElementById('btn-open-drive').addEventListener('click', () => {
      const p = document.getElementById('drive_dir').value.trim();
      if (!p) { alert('Configura primero la ruta de Google Drive.'); return; }
      openSpecificPath(p);
    });
    document.getElementById('btn-open-ws').addEventListener('click', () => {
      const ws = document.getElementById('workspace').value.trim();
      if (!ws) { alert('Configura primero la carpeta de trabajo.'); return; }
      openSpecificPath(ws + '\\entregas-zip');
    });
    document.getElementById('btn-run').addEventListener('click', runTask);

    updateMcpButton();
    renderCategories();
    renderTasks();
    renderPresets();
    renderSkills();
    renderRecentZips(INITIAL_ZIPS);
  </script>
</body>
</html>
"""


def safe_json_for_script(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def render_page_html() -> str:
    return (
        HTML_TEMPLATE.replace("__DEFAULT_WS__", html.escape(str(DEFAULT_WORKSPACE)))
        .replace("__DEFAULT_DRIVE__", html.escape(detect_google_drive_dir()))
        .replace("__COMMANDS_JSON__", safe_json_for_script(load_commands()))
        .replace("__SKILLS_JSON__", safe_json_for_script(load_skills()))
        .replace(
            "__RECENT_ZIPS_JSON__",
            safe_json_for_script(list_recent_zips(DEFAULT_WORKSPACE)),
        )
        .replace("__MCP_ACTIVE_JSON__", "true" if check_playwright_mcp() else "false")
    )


class QaStudioHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A003
        return

    def send_json(self, code: int, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/" or self.path.startswith("/?"):
            body = render_page_html().encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path.startswith("/view?"):
            qs = parse_qs(urlparse(self.path).query)
            ws = Path(qs.get("ws", [""])[0]).resolve()
            rel = qs.get("file", [""])[0]
            target = (ws / rel).resolve()
            if ws in target.parents and target.is_file():
                content = target.read_bytes()
                ctype = (
                    "text/html; charset=utf-8"
                    if target.suffix.lower() == ".html"
                    else "text/plain; charset=utf-8"
                )
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", ctype)
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)
                return

        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        raw_body = (
            self.rfile.read(length).decode("utf-8", errors="replace")
            if length > 0
            else "{}"
        )
        try:
            payload = json.loads(raw_body)
        except json.JSONDecodeError:
            self.send_json(
                HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON inválido."}
            )
            return

        if self.path == "/api/run":
            result = run_gemini_job(payload)
            self.send_json(HTTPStatus.OK, result)
            return

        if self.path == "/api/enable-mcp":
            ok, info = ensure_playwright_mcp()
            self.send_json(
                HTTPStatus.OK, {"ok": ok, "path": info, "error": "" if ok else info}
            )
            return

        if self.path == "/api/open-folder":
            ok, info = open_local_folder(str(payload.get("path") or ""))
            self.send_json(
                HTTPStatus.OK, {"ok": ok, "path": info, "error": "" if ok else info}
            )
            return

        self.send_error(HTTPStatus.NOT_FOUND)


def main() -> None:
    port = int(os.getenv("QA_STUDIO_PORT", "8765"))
    server = ThreadingHTTPServer(("127.0.0.1", port), QaStudioHandler)
    url = f"http://127.0.0.1:{port}"
    print(f"Gemini QA Studio activo en {url} (Presiona Ctrl+C para detener)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
        server.server_close()


if __name__ == "__main__":
    main()
