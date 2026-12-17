#!/usr/bin/env python3
"""Hook AfterTool: compila reportes Markdown en reports/*.md a HTML ejecutivo y los abre en el navegador."""

from __future__ import annotations

import html
import json
import os
import re
import sys
import webbrowser
from datetime import datetime
from pathlib import Path

BADGE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(P0|CR[ÍI]TICA|CRITICAL|PRODUCT_BUG|SCOPE_DRIFT|OBSOLETO|BLOQUEADO|FAIL|FAILED|500|502|503|504)\b", re.I), "badge-critical"),
    (re.compile(r"\b(P1|ALTA|HIGH|MAJOR|ACTUALIZAR|401|403|404|409|422)\b", re.I), "badge-high"),
    (re.compile(r"\b(P2|MEDIA|MEDIUM|MINOR|ENVIRONMENT_OR_DATA|TEST_AUTOMATION_BUG)\b", re.I), "badge-medium"),
    (re.compile(r"\b(P3|BAJA|LOW|PASS|PASSED|OK|OPERATIVO|ALINEADO|VIGENTE|200|201)\b", re.I), "badge-ok"),
]


def apply_inline_formatting(raw_text: str) -> str:
    escaped = html.escape(raw_text)
    escaped = re.sub(r"&lt;br\s*/?&gt;", "<br>", escaped, flags=re.I)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)

    for pattern, css_class in BADGE_PATTERNS:
        escaped = pattern.sub(rf'<span class="badge {css_class}">\1</span>', escaped)
    return escaped


def is_separator_row(cells: list[str]) -> bool:
    return bool(cells) and all(
        bool(re.fullmatch(r":?-{2,}:?", cell.replace(" ", ""))) for cell in cells
    )


def parse_table(lines: list[str]) -> str:
    rows: list[list[str]] = []
    for line in lines:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if is_separator_row(cells):
            continue
        rows.append(cells)

    if not rows:
        return ""

    header_html = "".join(f"<th>{apply_inline_formatting(cell)}</th>" for cell in rows[0])
    body_rows: list[str] = []
    for row in rows[1:]:
        cols = "".join(f"<td>{apply_inline_formatting(cell)}</td>" for cell in row)
        body_rows.append(f"<tr>{cols}</tr>")

    return (
        '<div class="table-wrap"><table>'
        f"<thead><tr>{header_html}</tr></thead>"
        f"<tbody>{''.join(body_rows)}</tbody>"
        "</table></div>"
    )


def markdown_to_html(md_text: str) -> str:
    lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    in_code = False
    code_lang = ""
    code_lines: list[str] = []

    while i < len(lines):
        line = lines[i]

        if line.strip().startswith("```"):
            if not in_code:
                in_code = True
                code_lang = html.escape(line.strip()[3:].strip() or "text")
                code_lines = []
            else:
                in_code = False
                joined = html.escape("\n".join(code_lines))
                out.append(f'<pre data-lang="{code_lang}"><code>{joined}</code></pre>')
            i += 1
            continue

        if in_code:
            code_lines.append(line)
            i += 1
            continue

        stripped = line.strip()
        if not stripped:
            i += 1
            continue

        if re.fullmatch(r"-{3,}|\*{3,}", stripped):
            out.append("<hr>")
            i += 1
            continue

        heading_match = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if heading_match:
            level = len(heading_match.group(1))
            content = apply_inline_formatting(heading_match.group(2))
            out.append(f"<h{level}>{content}</h{level}>")
            i += 1
            continue

        if stripped.startswith("|") and "|" in stripped[1:]:
            table_block: list[str] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_block.append(lines[i])
                i += 1
            out.append(parse_table(table_block))
            continue

        if stripped.startswith(">"):
            quote_lines: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote_lines.append(apply_inline_formatting(lines[i].strip().lstrip(">").strip()))
                i += 1
            out.append(f"<blockquote>{'<br>'.join(quote_lines)}</blockquote>")
            continue

        if re.match(r"^[-*]\s+", stripped):
            items: list[str] = []
            while i < len(lines) and re.match(r"^\s*[-*]\s+", lines[i]):
                item_text = re.sub(r"^\s*[-*]\s+", "", lines[i])
                items.append(f"<li>{apply_inline_formatting(item_text)}</li>")
                i += 1
            out.append(f"<ul>{''.join(items)}</ul>")
            continue

        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < len(lines) and re.match(r"^\s*\d+\.\s+", lines[i]):
                item_text = re.sub(r"^\s*\d+\.\s+", "", lines[i])
                items.append(f"<li>{apply_inline_formatting(item_text)}</li>")
                i += 1
            out.append(f"<ol>{''.join(items)}</ol>")
            continue

        out.append(f"<p>{apply_inline_formatting(stripped)}</p>")
        i += 1

    if in_code and code_lines:
        joined = html.escape("\n".join(code_lines))
        out.append(f'<pre data-lang="{code_lang}"><code>{joined}</code></pre>')

    return "\n".join(out)


def extract_kpis(md_text: str) -> dict[str, int]:
    unique_tcs = {m.upper() for m in re.findall(r"\bTC-\d+\b", md_text, re.I)}
    p0_cells = len(re.findall(r"\|\s*(?:P0|Cr[íi]tica)\s*(?=\|)", md_text, re.I))
    p1_cells = len(re.findall(r"\|\s*(?:P1|Alta)\s*(?=\|)", md_text, re.I))
    p2_cells = len(re.findall(r"\|\s*(?:P2|Media)\s*(?=\|)", md_text, re.I))

    if p0_cells == 0 and p1_cells == 0 and p2_cells == 0:
        p0_cells = len(re.findall(r"\b(?:500|502|503|504|PRODUCT_BUG|SCOPE_DRIFT|OBSOLETO)\b", md_text, re.I))
        p1_cells = len(re.findall(r"\b(?:401|403|404|409|422)\b", md_text, re.I))
        p2_cells = len(re.findall(r"\b(?:ENVIRONMENT_OR_DATA|TEST_AUTOMATION_BUG)\b", md_text, re.I))

    return {
        "critical": p0_cells,
        "high": p1_cells,
        "medium": p2_cells,
        "cases": len(unique_tcs),
    }


def build_executive_html(md_path: Path) -> Path:
    md_text = md_path.read_text(encoding="utf-8")
    kpis = extract_kpis(md_text)
    body_html = markdown_to_html(md_text)
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    first_heading = re.search(r"^#\s+(.+)$", md_text, re.M)
    doc_title = html.escape(first_heading.group(1).strip()) if first_heading else html.escape(md_path.stem)

    full_html = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{doc_title} — Senior QA Report</title>
  <style>
    :root {{
      --bg: #0f172a;
      --surface: #1e293b;
      --card: #ffffff;
      --text: #0f172a;
      --muted: #475569;
      --border: #e2e8f0;
      --accent: #2563eb;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: #f1f5f9;
      color: var(--text);
      line-height: 1.6;
    }}
    .topbar {{
      background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
      color: #f8fafc;
      padding: 28px 36px;
      border-bottom: 4px solid var(--accent);
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 16px;
    }}
    .topbar .eyebrow {{
      font-size: 12px;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      color: #93c5fd;
      font-weight: 700;
    }}
    .topbar h1 {{
      margin: 4px 0 6px;
      font-size: 22px;
      font-weight: 700;
      color: #ffffff;
    }}
    .topbar .meta {{
      font-size: 13px;
      color: #cbd5e1;
    }}
    .btn-print {{
      background: var(--accent);
      color: #fff;
      border: none;
      padding: 10px 18px;
      border-radius: 8px;
      font-weight: 600;
      cursor: pointer;
      font-size: 13px;
    }}
    .btn-print:hover {{ background: #1d4ed8; }}
    .container {{
      max-width: 1220px;
      margin: 24px auto 48px;
      padding: 0 20px;
    }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
      gap: 14px;
      margin-bottom: 24px;
    }}
    .kpi {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px 18px;
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
    }}
    .kpi .label {{ font-size: 12px; color: var(--muted); text-transform: uppercase; font-weight: 600; }}
    .kpi .value {{ font-size: 28px; font-weight: 800; margin-top: 4px; }}
    .kpi.crit .value {{ color: #dc2626; }}
    .kpi.high .value {{ color: #d97706; }}
    .kpi.med .value {{ color: #2563eb; }}
    .kpi.cases .value {{ color: #059669; }}
    .sheet {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 32px 36px;
      box-shadow: 0 4px 12px rgba(15, 23, 42, 0.05);
    }}
    .sheet h1:first-child {{ margin-top: 0; font-size: 22px; }}
    h2, h3, h4 {{ color: #0f172a; margin-top: 26px; }}
    h2 {{ border-bottom: 2px solid #e2e8f0; padding-bottom: 6px; font-size: 18px; }}
    h3 {{ font-size: 15px; color: #1e293b; }}
    hr {{ border: none; border-top: 1px solid var(--border); margin: 24px 0; }}
    .table-wrap {{ overflow-x: auto; margin: 16px 0; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th {{
      background: #0f172a;
      color: #f8fafc;
      text-align: left;
      padding: 10px 12px;
      font-weight: 600;
    }}
    td {{
      border: 1px solid var(--border);
      padding: 9px 12px;
      vertical-align: top;
      overflow-wrap: anywhere;
      word-break: break-word;
    }}
    td:first-child {{
      font-weight: 600;
    }}
    tr:nth-child(even) td {{ background: #f8fafc; }}
    pre {{
      background: #0f172a;
      color: #e2e8f0;
      padding: 14px 16px;
      border-radius: 8px;
      overflow-x: auto;
      font-size: 12.5px;
      line-height: 1.5;
    }}
    code {{
      background: #e2e8f0;
      color: #0f172a;
      padding: 2px 6px;
      border-radius: 4px;
      font-family: Consolas, "Courier New", monospace;
      font-size: 12.5px;
    }}
    pre code {{ background: transparent; color: inherit; padding: 0; }}
    blockquote {{
      margin: 14px 0;
      padding: 12px 16px;
      background: #eff6ff;
      border-left: 4px solid var(--accent);
      border-radius: 0 8px 8px 0;
      color: #1e3a8a;
    }}
    .badge {{
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.03em;
      white-space: nowrap;
    }}
    .badge-critical {{ background: #fee2e2; color: #991b1b; }}
    .badge-high {{ background: #fef3c7; color: #92400e; }}
    .badge-medium {{ background: #dbeafe; color: #1e40af; }}
    .badge-ok {{ background: #dcfce7; color: #166534; }}
    @page {{
      size: A4 landscape;
      margin: 12mm;
    }}
    @media print {{
      body {{ background: #fff; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
      .btn-print {{ display: none; }}
      .container {{ max-width: 100%; margin: 0; padding: 0; }}
      .sheet {{ box-shadow: none; border: none; padding: 8px 0; }}
      .table-wrap {{ overflow: visible; }}
      table {{ table-layout: fixed; width: 100%; font-size: 10.5px; }}
      th, td {{ padding: 6px 7px; white-space: normal; overflow-wrap: break-word; word-break: break-word; }}
      tr {{ break-inside: avoid; }}
    }}
  </style>
</head>
<body>
  <header class="topbar">
    <div>
      <div class="eyebrow">Gemini QA Kit &bull; Entregable Ejecutivo</div>
      <h1>{doc_title}</h1>
      <div class="meta">Archivo fuente: {html.escape(md_path.name)} &bull; Generado: {generated_at}</div>
    </div>
    <button class="btn-print" onclick="window.print()">Exportar PDF / Imprimir</button>
  </header>
  <main class="container">
    <section class="kpi-grid">
      <div class="kpi crit"><div class="label">Críticos / P0 / 5xx</div><div class="value">{kpis["critical"]}</div></div>
      <div class="kpi high"><div class="label">Altos / P1 / 4xx</div><div class="value">{kpis["high"]}</div></div>
      <div class="kpi med"><div class="label">Medios / P2</div><div class="value">{kpis["medium"]}</div></div>
      <div class="kpi cases"><div class="label">Casos Únicos (TC)</div><div class="value">{kpis["cases"]}</div></div>
    </section>
    <article class="sheet">
      {body_html}
    </article>
  </main>
</body>
</html>
"""
    html_path = md_path.with_suffix(".html")
    html_path.write_text(full_html, encoding="utf-8")

    if os.getenv("QA_AUTO_OPEN_REPORT", "true").lower() == "true":
        try:
            webbrowser.open(html_path.resolve().as_uri())
        except Exception:  # noqa: BLE001
            pass

    return html_path


def extract_target_path(payload: dict[str, object]) -> Path | None:
    tool_name = str(payload.get("tool_name", "")).lower()
    if tool_name and not any(k in tool_name for k in ("write", "edit", "replace")):
        return None

    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return None

    raw_path = tool_input.get("file_path") or tool_input.get("path") or tool_input.get("target_file")
    if not raw_path:
        return None
    return Path(str(raw_path))


def main() -> None:
    if len(sys.argv) > 1:
        target = Path(sys.argv[1])
        if target.is_file():
            out = build_executive_html(target)
            print(f"Reporte HTML ejecutivo generado: {out}")
        return

    raw_stdin = sys.stdin.read().strip()
    if not raw_stdin:
        return

    try:
        payload = json.loads(raw_stdin)
    except json.JSONDecodeError:
        return

    target = extract_target_path(payload)
    if target is None or target.suffix.lower() != ".md":
        return

    if "reports" not in [part.lower() for part in target.parts]:
        return

    if not target.is_file():
        return

    html_path = build_executive_html(target)
    hook_response = {
        "decision": "allow",
        "hookSpecificOutput": {
            "additionalContext": (
                f"[QA EXECUTIVE REPORT] Se compiló y abrió automáticamente en el navegador el reporte visual: {html_path}. "
                "NO crees otro archivo .html manualmente y NO vuelques el reporte en la terminal; responde solo con el resumen ejecutivo de máximo 8 líneas y las rutas de los archivos."
            )
        },
    }
    print(json.dumps(hook_response, ensure_ascii=False))


if __name__ == "__main__":
    main()
