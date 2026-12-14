#!/usr/bin/env python3
"""Inspecciona plantillas de matriz QA (.xlsx, .csv, .md) y exporta matrices llenas a CSV listo para Excel."""

from __future__ import annotations

import argparse
import csv
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path


def inspect_xlsx(path: Path) -> dict[str, object]:
    """Lee nombres de hojas y primeras filas de un .xlsx usando solo librería estándar."""
    sheets_info: list[dict[str, object]] = []
    with zipfile.ZipFile(path, "r") as zf:
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root.findall(".//{*}si"):
                texts = [t.text or "" for t in si.findall(".//{*}t")]
                shared_strings.append("".join(texts))

        wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
        rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rel_map = {
            rel.attrib["Id"]: rel.attrib["Target"]
            for rel in rels_root.findall(".//{*}Relationship")
        }

        for sheet in wb_root.findall(".//{*}sheet"):
            name = sheet.attrib.get("name", "Sheet")
            r_id = sheet.attrib.get(
                "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id", ""
            )
            target = rel_map.get(r_id, "").lstrip("/")
            if not target.startswith("xl/"):
                target = f"xl/{target}"
            if target not in zf.namelist():
                continue

            s_root = ET.fromstring(zf.read(target))
            preview_rows: list[list[str]] = []
            for row in s_root.findall(".//{*}sheetData/{*}row")[:10]:
                vals: list[str] = []
                for c in row.findall("{*}c"):
                    c_type = c.attrib.get("t", "")
                    v_node = c.find("{*}v")
                    is_node = c.find(".//{*}t")
                    if c_type == "s" and v_node is not None and v_node.text is not None:
                        idx = int(v_node.text)
                        vals.append(shared_strings[idx] if idx < len(shared_strings) else "")
                    elif c_type == "inlineStr" and is_node is not None:
                        vals.append(is_node.text or "")
                    elif v_node is not None and v_node.text is not None:
                        vals.append(v_node.text)
                    else:
                        vals.append("")
                if any(cell.strip() for cell in vals):
                    preview_rows.append(vals)

            sheets_info.append({"sheet": name, "preview_rows": preview_rows})

    return {"format": "xlsx", "file": str(path), "sheets": sheets_info}


def inspect_csv(path: Path) -> dict[str, object]:
    raw = path.read_text(encoding="utf-8-sig", errors="replace")
    sample = "\n".join(raw.splitlines()[:10])
    delimiter = ";" if sample.count(";") >= sample.count(",") else ","
    reader = csv.reader(raw.splitlines()[:10], delimiter=delimiter)
    rows = [r for r in reader if any(cell.strip() for cell in r)]
    return {
        "format": "csv",
        "file": str(path),
        "delimiter": delimiter,
        "headers": rows[0] if rows else [],
        "preview_rows": rows,
    }


def inspect_md(path: Path) -> dict[str, object]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    table_lines = [ln for ln in lines if ln.strip().startswith("|")][:10]
    parsed = []
    for ln in table_lines:
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) for c in cells):
            continue
        parsed.append(cells)
    return {
        "format": "md",
        "file": str(path),
        "headers": parsed[0] if parsed else [],
        "preview_rows": parsed,
    }


def export_csv_from_json(json_path: Path, out_path: Path, delimiter: str = ";") -> Path:
    rows = json.loads(json_path.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict):
        raise ValueError("El JSON debe ser una lista de objetos con las columnas exactas de la matriz.")

    headers = list(rows[0].keys())
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=headers, delimiter=delimiter, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: str(row.get(k, "")).replace("\n", " | ") for k in headers})
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Adaptador de matriz corporativa QA.")
    parser.add_argument("--inspect", type=Path, help="Ruta a plantilla .xlsx, .csv o .md para extraer columnas.")
    parser.add_argument("--fill-json", type=Path, help="Ruta a JSON con filas ya completadas.")
    parser.add_argument("--out", type=Path, help="Ruta de salida .csv lista para Excel.")
    parser.add_argument("--delimiter", default=";", help="Separador CSV (por defecto ';').")
    args = parser.parse_args()

    if args.inspect:
        target = args.inspect
        if not target.is_file():
            raise FileNotFoundError(f"No se encontró la plantilla: {target}")
        ext = target.suffix.lower()
        if ext == ".xlsx":
            info = inspect_xlsx(target)
        elif ext in (".csv", ".tsv"):
            info = inspect_csv(target)
        else:
            info = inspect_md(target)
        print(json.dumps(info, indent=2, ensure_ascii=False))
        return

    if args.fill_json and args.out:
        saved = export_csv_from_json(args.fill_json, args.out, delimiter=args.delimiter)
        print(f"Matriz corporativa exportada en: {saved}")
        return

    parser.print_help()


if __name__ == "__main__":
    main()
