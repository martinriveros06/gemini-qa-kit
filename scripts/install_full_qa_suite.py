#!/usr/bin/env python3
"""Instala los 7 módulos QA Enterprise + Adaptador de Matriz Corporativa en gemini-qa-kit."""

from __future__ import annotations

import json
import py_compile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FILES: dict[str, str] = {
    # -------------------------------------------------------------------------
    # 1. REGLA Y HELPER PARA MATRIZ DE CASOS DE PRUEBA DE EMPRESA
    # -------------------------------------------------------------------------
    "rules/company-matrix-adapter.md": r'''# Adaptador de Matriz de Casos de Prueba Corporativa

## Cuándo aplicar esta regla
Aplícala siempre que:
1. El usuario ejecute `/qa:matriz-empresa`, o
2. El usuario ejecute `/qa:casos` adjuntando una plantilla de empresa (`@ruta/archivo.xlsx`, `.csv`, `.md`) o pidiendo respetar el formato de su empresa, o
3. Exista un archivo `templates/company-matrix.*` en el workspace activo.

## Protocolo obligatorio de adaptación
1. **Inspección exacta del esquema corporativo:**
   - Si la plantilla entregada es `.xlsx`, `.csv` o `.md`, ejecuta `python "${extensionPath}/scripts/export_company_matrix.py" --inspect "<ruta_plantilla>"` (o léela directamente si es `.md`/`.csv`) para extraer:
     - Nombres exactos y orden de todas las columnas.
     - Prefijo y formato de IDs usado por la empresa (ej. `CP-001`, `TC_AUTH_01`, ` Caso 1`).
     - Catálogos o valores permitidos en columnas cerradas (ej. `Tipo de Prueba`, `Prioridad`, `Severidad`, `Estado`, `Automatizable`).
     - Separador usado en CSV (`;` o `,`).
2. **Mapeo fiel sin alterar el estándar de la empresa:**
   - **Prohibido** agregar, eliminar o renombrar columnas de la plantilla corporativa.
   - Si la empresa incluye columnas de ejecución futura (ej. `Resultado Obtenido`, `Estado Ejecución`, `Evidencia`, `Fecha Ejecución`, `Tester`), déjalas en blanco o con el valor inicial de la plantilla (ej. `Pendiente` / `No Ejecutado`), nunca inventes ejecuciones no realizadas.
   - Aplica igualmente cobertura de riesgo (Camino Feliz, Valores Límite BVA, Negativos, Seguridad y Concurrencia) dentro de las filas de esa matriz.
3. **Doble entregable en `reports/`:**
   - Guarda el reporte Markdown completo en `reports/qa-matriz-empresa-YYYYMMDD-HHMM.md` (el hook compilará automáticamente su versión ejecutiva `.html`).
   - Genera también el archivo CSV listo para abrir directamente en Microsoft Excel (`UTF-8-SIG` con `;`) en `reports/qa-matriz-empresa-YYYYMMDD-HHMM.csv` usando `WriteFile` o `export_company_matrix.py`.
   - En la terminal imprime únicamente el **Resumen Ejecutivo** (máximo 10 líneas) con las rutas de los archivos `.md`, `.html` y `.csv` generados.
''',

    "scripts/export_company_matrix.py": r'''#!/usr/bin/env python3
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
''',

    "commands/qa/matriz-empresa.toml": r'''description = "Llena la matriz de casos de prueba usando exactamente la plantilla, columnas y nomenclatura de tu empresa (.xlsx, .csv o .md)."

prompt = """
Actúa como Staff QA Lead especialista en estandarización de entregables corporativos.

Objetivo: Generar una matriz de casos de prueba adaptada al 100% a la plantilla corporativa proporcionada por el usuario o alojada en `templates/company-matrix.*`, respetando exactamente sus columnas, prefijos de ID, catálogos de valores y reglas de negocio.

Pasos obligatorios:
1. Lee `rules/company-matrix-adapter.md`, `rules/manual-qa-standards.md` y `rules/reporting-standards.md`.
2. Identifica la plantilla corporativa:
   - Si el usuario pasó una ruta o `@archivo` (`.xlsx`, `.csv`, `.md`), inspecciónala. Si es `.xlsx`, ejecuta `python "${extensionPath}/scripts/export_company_matrix.py" --inspect "<ruta>"` para leer sus hojas y columnas exactas.
   - Si no adjuntó ruta en este turno, busca `templates/company-matrix.*` en el workspace; si tampoco existe, pídele brevemente que pegue los encabezados o adjunte `@plantilla` antes de inventar columnas.
3. Diseña los casos de prueba completos (Camino Feliz, Valores Límite BVA, Negativos, Seguridad y Concurrencia) mapeando cada campo exclusivamente a las columnas exactas de la empresa.
4. Guarda dos archivos en `reports/` usando `WriteFile` con marca de tiempo (`YYYYMMDD-HHMM`):
   - `reports/qa-matriz-empresa-YYYYMMDD-HHMM.md` (con Resumen Ejecutivo, Análisis de Puntos Ciegos y la Tabla Corporativa completa; esto disparará automáticamente el reporte `.html`).
   - `reports/qa-matriz-empresa-YYYYMMDD-HHMM.csv` (separado por `;` para abrir directo en Excel con las columnas exactas de la empresa).
5. No vuelques la tabla completa en la terminal: entrega únicamente el Resumen Ejecutivo Senior QA (máximo 10 líneas) con las rutas de los archivos `.md`, `.html` y `.csv`.

Requerimiento y plantilla entregada por el usuario:
{{args}}
"""
''',

    # -------------------------------------------------------------------------
    # 2. PUNTO 1: AUTOCURACIÓN DE SELECTORES E2E (/qa:heal)
    # -------------------------------------------------------------------------
    "skills/self-healing-e2e/SKILL.md": r'''---
name: self-healing-e2e
description: Diagnóstico y reparación automática (self-healing) de selectores rotos en pruebas E2E de Playwright o Selenium mediante inspección del DOM actualizado y validación post-parche.
---

# Skill: Autocuración de Selectores E2E (Self-Healing)

## Cuándo aplicar este skill
Actívalo cuando una prueba E2E falle por `TimeoutError`, `NoSuchElementException`, `StrictModeViolation` o cambio en atributos HTML/CSS del frontend.

## Protocolo de reparación determinista
1. **Analizar el fallo:** Lee el archivo de Page Object o spec afectado y el error exacto reportado.
2. **Inspeccionar el DOM vivo (si hay URL de QA/Staging y MCP activo):**
   - Usa `browser_navigate` y `browser_snapshot` (Playwright MCP) en el entorno de QA/Staging para capturar el árbol de accesibilidad actual.
   - Nunca inspecciones ni ejecutes acciones contra dominios de producción.
3. **Jerarquía obligatoria de reemplazo de selectores:**
   - **Playwright:** `getByRole(role, { name })` > `getByLabel()` > `getByPlaceholder()` > `getByTestId()` > `getByText()`.
   - **Selenium:** `By.ID` > `By.CSS_SELECTOR` con `[data-testid='...']` o atributos semánticos (`name`, `aria-label`) > XPath relativo corto por texto visible.
   - **Prohibido:** XPaths absolutos (`/html/body/...`) o clases autogeneradas dinámicas (`css-1x92...`, `sc-...`).
4. **Aplicar y verificar:**
   - Modifica únicamente el selector roto en el Page Object o test correspondiente mediante `EditFile` / `WriteFile`.
   - Deja que el hook `AfterTool` (`run_edited_test.py`) ejecute automáticamente la prueba parcheada y confirma que pase antes de cerrar.
''',

    "commands/qa/heal.toml": r'''description = "Repara selectores E2E rotos inspeccionando el DOM actualizado (Playwright MCP o código fuente), reemplaza por locators resilientes y verifica la prueba."

prompt = """
Actúa como Principal SDET especialista en resiliencia de pruebas E2E.

Objetivo: Reparar (self-heal) los selectores rotos en una suite de Playwright o Selenium reemplazándolos por locators semánticos estables y validando que la prueba vuelva a pasar.

Pasos obligatorios:
1. Lee `skills/self-healing-e2e/SKILL.md` y la regla correspondiente (`rules/ts-playwright.md` o `rules/python-selenium.md`).
2. Localiza el archivo de test o Page Object indicado por el usuario.
3. Si el usuario entregó una URL de QA/Staging y el servidor `playwright` MCP está disponible, navega a la vista (respetando los guardrails de no producción) y usa `browser_snapshot` para identificar el elemento actualizado.
4. Aplica el parche con `EditFile` o `WriteFile` usando la jerarquía de locators resilientes y verifica el resultado con la ejecución automática del hook.
5. Resume qué selector estaba roto, por qué fallaba, cuál es el nuevo selector resiliente y el estado final de ejecución.

Contexto del fallo o archivo a reparar:
{{args}}
"""
''',

    # -------------------------------------------------------------------------
    # 3. PUNTO 2: QA BASADO EN CAMBIOS GIT / SHIFT-LEFT (/qa:diff-review)
    # -------------------------------------------------------------------------
    "commands/qa/diff-review.toml": r'''description = "Analiza cambios de Git (git diff / PR) con enfoque Shift-Left QA, detecta riesgos de regresión y genera pruebas faltantes + reporte ejecutivo."

prompt = """
Actúa como Staff QA Architect aplicando Shift-Left Testing sobre cambios de código fuente.

Objetivo: Auditar los cambios recientes de Git en el repositorio actual, identificar riesgos funcionales, regresiones potenciales y brechas de cobertura de pruebas, y generar las pruebas faltantes junto con un reporte ejecutivo.

Pasos obligatorios:
1. Lee `rules/manual-qa-standards.md` y `rules/reporting-standards.md`.
2. Ejecuta comandos de solo lectura de Git (`git status --short`, `git diff` o `git diff main...HEAD` según el argumento recibido) para listar todos los archivos y líneas modificadas.
3. Clasifica cada cambio según impacto técnico:
   - Lógica de negocio / validaciones / cálculos.
   - Endpoints API / contratos / códigos HTTP.
   - UI / formularios / manejo de errores en cliente.
   - Configuración / seguridad / permisos.
4. Genera o actualiza las pruebas unitarias, API o E2E faltantes para cubrir los cambios críticos si el usuario lo solicita o si existen suites en el repo.
5. Guarda el informe completo en `reports/qa-diff-review-YYYYMMDD-HHMM.md` (que generará automáticamente su `.html` ejecutivo) incluyendo veredicto de merge (`APROBADO`, `APROBADO CON OBSERVACIONES` o `BLOQUEADO`), matriz de riesgo por archivo modificado y plan de humo mínimo.
6. En la terminal muestra únicamente el Resumen Ejecutivo Senior QA (máximo 10 líneas) y las rutas de los reportes generados.

Rama, commit o alcance solicitado:
{{args}}
"""
''',

    # -------------------------------------------------------------------------
    # 4. PUNTO 3: DATOS SINTÉTICOS Y CONTRATOS API (/qa:test-data y /qa:contract)
    # -------------------------------------------------------------------------
    "skills/test-data-and-contracts/SKILL.md": r'''---
name: test-data-and-contracts
description: Generación de fábricas de datos sintéticos deterministas (incluyendo RUT chileno Módulo 11, valores límite y payloads negativos) y pruebas de contrato OpenAPI/Swagger.
---

# Skill: Datos Sintéticos Deterministas y Contratos API

## Cuándo aplicar este skill
Actívalo al crear datasets de prueba reproducibles, generadores de datos locales o validadores estrictos de esquema JSON / OpenAPI.

## Patrones obligatorios

### 1. Datos Sintéticos Deterministas (Cero datos reales de producción)
- Usa siempre semillas fijas (`Faker.seed(42)` o generadores deterministas) para que todo fallo sea 100% reproducible.
- **Formato RUT Chileno (Módulo 11):** Incluye funciones puras que generen RUTs válidos con dígito verificador exacto (`0-9` o `K`), RUTs con formato con/sin puntos (`12.345.678-5` vs `12345678-5`) y RUTs con dígito verificador inválido para casos negativos.
- **Batería estándar de bordes:** Strings vacíos, espacios en blanco, longitud `min-1` / `min` / `max` / `max+1`, caracteres Unicode (`ñ`, tildes, emojis), fechas límite (`2024-02-29`, zona horaria UTC vs local) y payloads de seguridad inocuos (`' OR '1'='1`, `<script>alert(1)</script>`).

### 2. Pruebas de Contrato API (OpenAPI / JSON Schema)
- Valida tanto el código de estado HTTP como la estructura completa del JSON:
  - Tipos de datos estrictos (`int`, `str`, `bool`, `list`, `null`).
  - Campos obligatorios presentes (`required`).
  - Ausencia de fuga de campos internos sensibles (`password_hash`, `internal_secret`).
- En Python usa `pydantic` o `jsonschema` junto con `pytest`; en TypeScript usa `zod` o validación nativa en `@playwright/test`.
''',

    "commands/qa/test-data.toml": r'''description = "Genera fábricas de datos sintéticos deterministas (RUT chileno Módulo 11, bordes BVA, Unicode y payloads negativos) en Python o TypeScript."

prompt = """
Actúa como Senior SDET especialista en ingeniería de datos de prueba.

Objetivo: Crear un módulo generador de datos sintéticos deterministas y datasets de prueba (positivos, valores límite y negativos) listos para importar en suites de pytest, Playwright o pruebas manuales.

Pasos obligatorios:
1. Lee `skills/test-data-and-contracts/SKILL.md` y `rules/manual-qa-standards.md`.
2. Asegura que todos los datos sean 100% ficticios y deterministas (con semilla fija), incluyendo generador/validador de RUT chileno con algoritmo Módulo 11 si hay campos de identificación nacional.
3. Si el usuario pide código, crea un archivo limpio y autocontenido (ej. `tests/factories/test_data_factory.py` o `tests/factories/testDataFactory.ts`) mediante `WriteFile`.
4. Si el usuario pide un dataset tabular para carga o pruebas manuales, guárdalo en `reports/qa-test-data-YYYYMMDD-HHMM.md` (y `.csv` si aplica) y entrega en terminal solo el resumen ejecutivo con las rutas.

Especificación de entidades o campos requeridos:
{{args}}
"""
''',

    "commands/qa/contract.toml": r'''description = "Genera pruebas automatizadas de contrato API (esquemas JSON, tipos, campos requeridos y códigos HTTP) desde OpenAPI/Swagger o ejemplos de respuesta."

prompt = """
Actúa como Principal API QA Engineer.

Objetivo: Implementar pruebas estrictas de contrato de API que detecten cambios silenciosos en esquemas JSON, tipos de datos rotos, campos eliminados o exposición de datos sensibles.

Pasos obligatorios:
1. Lee `rules/api-standards.md` y `skills/test-data-and-contracts/SKILL.md`.
2. Analiza la especificación OpenAPI/Swagger, controlador o ejemplo de endpoint proporcionado por el usuario.
3. Genera una suite automatizada en Python (`pytest` + `pydantic`/`jsonschema`) o TypeScript (`@playwright/test` + `zod`) que valide:
   - Códigos HTTP esperados (`200`, `201`, `400`, `401`, `403`, `404`, `422`).
   - Cabeceras de contrato (`Content-Type: application/json`).
   - Esquema estricto de respuesta y tipos de cada propiedad.
   - Ausencia de campos sensibles filtrados.
4. Guarda los archivos de prueba mediante `WriteFile` y verifica su sintaxis con el hook automático.

Endpoint, esquema OpenAPI o contrato a validar:
{{args}}
"""
''',

    # -------------------------------------------------------------------------
    # 5. PUNTO 4: ACCESIBILIDAD WCAG 2.2 Y RENDIMIENTO WEB (/qa:a11y-perf)
    # -------------------------------------------------------------------------
    "skills/a11y-and-performance/SKILL.md": r'''---
name: a11y-and-performance
description: Auditoría automatizada de accesibilidad WCAG 2.2 AA (ARIA, contraste, etiquetas de formulario, navegación por teclado) y Core Web Vitals (LCP, CLS, TTFB, FCP) con Playwright.
---

# Skill: Accesibilidad (WCAG 2.2 AA) y Core Web Vitals

## Cuándo aplicar este skill
Actívalo al auditar calidad de interfaz, cumplimiento de accesibilidad web o tiempos de carga en vistas críticas de QA/Staging.

## Checklist técnico obligatorio

### 1. Accesibilidad Web (WCAG 2.2 Nivel AA)
- **Imágenes y medios:** Todo `<img>` informativo debe tener atributo `alt` descriptivo.
- **Formularios:** Todo `<input>`, `<select>` y `<textarea>` debe tener `<label for="...">` asociado, `aria-label` o `aria-labelledby`.
- **Semántica y estructura:** Jerarquía lógica de encabezados (`<h1>` único seguido de `<h2>`, `<h3>`), botones reales `<button>` en lugar de `<div>` con `onclick`.
- **Teclado y foco:** Navegación completa con `Tab` y foco visible sin trampas de teclado.

### 2. Core Web Vitals y Métricas de Carga
- **TTFB (Time to First Byte):** Objetivo `< 800 ms`.
- **FCP (First Contentful Paint):** Objetivo `< 1.8 s`.
- **LCP (Largest Contentful Paint):** Objetivo `< 2.5 s`.
- **CLS (Cumulative Layout Shift):** Objetivo `< 0.1`.
- **Peso y errores de recursos:** Identificar assets pesados (`> 1 MB`) o recursos bloqueantes que fallen en red.
''',

    "commands/qa/a11y-perf.toml": r'''description = "Audita accesibilidad WCAG 2.2 AA y métricas Core Web Vitals (TTFB, FCP, LCP, CLS) en una URL de QA/Staging o genera tests automatizados."

prompt = """
Actúa como Senior QA Specialist en Accesibilidad Web (WCAG 2.2) y Web Performance.

Objetivo: Ejecutar una auditoría de accesibilidad y rendimiento frontend sobre una URL de QA/Staging (usando Playwright MCP si está disponible) o generar la suite automatizada en Playwright, entregando un informe ejecutivo en `reports/`.

Pasos obligatorios:
1. Lee `skills/a11y-and-performance/SKILL.md` y `rules/reporting-standards.md`.
2. Verifica que la URL objetivo pertenezca a local/QA/Staging (nunca producción).
3. Si el servidor `playwright` MCP está activo y se entregó una URL:
   - Navega a la página con `browser_navigate`.
   - Ejecuta `browser_evaluate` para medir tiempos de `performance.getEntriesByType('navigation')`, `paint` (FCP), layout shifts y auditar elementos sin `alt`, inputs sin `label`/`aria-label`, botones sin nombre accesible y jerarquía de `<h1>`-`<h3>`.
   - Revisa consola y red buscando recursos pesados o bloqueados y cierra el navegador con `browser_close`.
4. Guarda el informe completo en `reports/qa-a11y-perf-YYYYMMDD-HHMM.md` (se compilará automáticamente a `.html`) con tablero de métricas, hallazgos clasificados por severidad y remediaciones exactas en HTML/CSS.
5. En la terminal muestra solo el Resumen Ejecutivo Senior QA (máximo 10 líneas) y las rutas de los reportes.

URL de QA/Staging o alcance a auditar:
{{args}}
"""
''',

    # -------------------------------------------------------------------------
    # 6. PUNTO 5: INTEGRACIÓN DIRECTA JIRA / GITHUB ISSUES (MCP + SKILL)
    # -------------------------------------------------------------------------
    "skills/issue-tracker-sync/SKILL.md": r'''---
name: issue-tracker-sync
description: Sincronización controlada de reportes de defectos y planes de prueba hacia Jira o GitHub Issues mediante servidores MCP con confirmación explícita y sanitización de secretos.
---

# Skill: Sincronización con Jira y GitHub Issues

## Cuándo aplicar este skill
Actívalo cuando el usuario pida crear, actualizar o consultar incidencias en Jira o GitHub Issues desde hallazgos de QA.

## Reglas de seguridad y gobernanza
1. **Confirmación humana obligatoria antes de escribir:** Antes de invocar cualquier herramienta MCP que cree o modifique un ticket externo (`create_issue`, `jira_create_issue`, etc.), muestra al usuario el **Título, Proyecto/Repo, Severidad/Prioridad y Resumen** y solicita confirmación explícita, salvo que el usuario haya dado autorización directa en ese mismo turno.
2. **Sanitización estricta:** Reemplaza cualquier token, cookie, contraseña, correo real o dato sensible por `[REDACTED]` antes de enviarlo a Jira o GitHub.
3. **Trazabilidad:** Incluye siempre la referencia al reporte local en `reports/*.md` y la clasificación de causa probable (`PRODUCT_BUG`, `ENVIRONMENT_OR_DATA`, `TEST_AUTOMATION_BUG`).
''',

    "mcp/mcp-templates.json": r'''{
  "_comment": "Copia los servidores que necesites dentro de ~/.gemini/settings.json bajo la clave 'mcpServers'. Mantén 'trust': false para aprobar acciones sensibles.",
  "mcpServers": {
    "playwright": {
      "command": "npx",
      "args": [
        "-y",
        "@playwright/mcp@latest"
      ],
      "trust": false
    },
    "chrome-devtools": {
      "command": "npx",
      "args": [
        "-y",
        "chrome-devtools-mcp@latest"
      ],
      "trust": false
    },
    "github": {
      "command": "npx",
      "args": [
        "-y",
        "@modelcontextprotocol/server-github"
      ],
      "env": {
        "GITHUB_PERSONAL_ACCESS_TOKEN": "${GITHUB_TOKEN}"
      },
      "trust": false
    },
    "jira": {
      "command": "uvx",
      "args": [
        "mcp-atlassian"
      ],
      "env": {
        "JIRA_URL": "${JIRA_URL}",
        "JIRA_USERNAME": "${JIRA_USERNAME}",
        "JIRA_API_TOKEN": "${JIRA_API_TOKEN}"
      },
      "trust": false
    }
  }
}
''',

    # -------------------------------------------------------------------------
    # 7. PUNTO 6: PRUEBAS DE CARGA Y CONCURRENCIA (/qa:load-test)
    # -------------------------------------------------------------------------
    "skills/load-testing/SKILL.md": r'''---
name: load-testing
description: Diseño e implementación de pruebas de carga, estrés y picos de concurrencia con k6 (JavaScript) o Locust (Python) con umbrales SLA y protección contra entornos productivos.
---

# Skill: Pruebas de Carga y Rendimiento Backend (k6 / Locust)

## Cuándo aplicar este skill
Actívalo al crear pruebas de rendimiento, concurrencia de usuarios virtuales (VUs), estrés o resistencia sobre APIs y flujos web en QA/Staging.

## Estándares obligatorios
1. **Protección de entorno:** Nunca apuntes scripts de carga a dominios de producción; parametriza siempre `BASE_URL` desde variables de entorno con valor por defecto local o de staging.
2. **Perfiles de carga realistas:**
   - **Smoke Test:** 1–3 VUs durante 30s para validar que el script no tiene errores funcionales.
   - **Load Test:** Ramp-up gradual hasta la carga esperada, meseta estable y ramp-down controlado, incluyendo `sleep()` realista entre peticiones de un mismo usuario virtual (think-time).
   - **Stress / Spike Test:** Escalado progresivo hasta detectar el punto de degradación o saturación.
3. **Umbrales SLA explícitos (Thresholds):**
   - Tasa de fallos HTTP (`http_req_failed`) `< 1%`.
   - Percentil 95 (`p(95)`) y percentil 99 (`p(99)`) acordes al endpoint (ej. `p(95) < 500ms` en lecturas, `< 1000ms` en escrituras).
''',

    "commands/qa/load-test.toml": r'''description = "Genera scripts de pruebas de carga, estrés y concurrencia en k6 (JS) o Locust (Python) con umbrales SLA para entornos QA/Staging."

prompt = """
Actúa como Performance & Reliability QA Engineer.

Objetivo: Crear una suite lista para ejecutar pruebas de carga, concurrencia o estrés usando k6 (por defecto) o Locust (si el usuario pide Python), respetando estrictamente los guardrails de entornos no productivos.

Pasos obligatorios:
1. Lee `rules/api-standards.md` y `skills/load-testing/SKILL.md`.
2. Verifica que el dominio objetivo no sea productivo y parametriza `BASE_URL` y credenciales de prueba mediante variables de entorno.
3. Genera el archivo de prueba mediante `WriteFile` (ej. `performance/load_test.js` para k6 o `performance/locustfile.py` para Locust) incluyendo:
   - Etapas de ramp-up, meseta y ramp-down.
   - Checks funcionales por respuesta (código HTTP y estructura básica).
   - Umbrales SLA (`thresholds`) que hagan fallar la ejecución si `p(95)` o tasa de error exceden el límite.
4. Entrega instrucciones breves de ejecución y criterios de interpretación de resultados.

Endpoint, volumen de usuarios y herramienta solicitada:
{{args}}
"""
''',

    # -------------------------------------------------------------------------
    # 8. PUNTO 7: GENERADOR DE PIPELINES CI/CD DE QA (/qa:ci-pipeline)
    # -------------------------------------------------------------------------
    "commands/qa/ci-pipeline.toml": r'''description = "Genera pipelines CI/CD listos para producción (GitHub Actions o GitLab CI) que ejecutan suites QA y publican reportes HTML y capturas."

prompt = """
Actúa como DevSecOps & QA Automation Architect.

Objetivo: Generar un pipeline CI/CD completo para ejecutar pruebas automatizadas (Playwright, pytest/Selenium, API o k6) en cada Pull Request o despliegue a QA, publicando los reportes HTML y evidencias de fallo como artefactos.

Pasos obligatorios:
1. Inspecciona el workspace actual para detectar el stack del proyecto (`package.json`, `requirements.txt`, `pyproject.toml`, carpeta `tests/`).
2. Genera el archivo de workflow mediante `WriteFile` (por defecto `.github/workflows/qa-automation.yml`, o `.gitlab-ci.yml` si el usuario pide GitLab CI) incluyendo:
   - Disparadores en `pull_request`, `push` a ramas de integración y `workflow_dispatch` manual.
   - Instalación cacheada de dependencias y navegadores headless.
   - Inyección segura de secretos desde `secrets.*` (nunca valores hardcodeados).
   - Publicación obligatoria (`if: always()`) de artefactos: `reports/`, `screenshots/` y `playwright-report/`.
3. Resume la configuración de secretos requerida en el repositorio para activar el pipeline.

Stack o plataforma CI/CD solicitada:
{{args}}
"""
''',

    # -------------------------------------------------------------------------
    # 9. SUITE DE PRUEBAS ESTRUCTURALES ACTUALIZADA (17 COMANDOS + 12 SKILLS)
    # -------------------------------------------------------------------------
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
            "e2e.toml",
            "heal.toml",
            "load-test.toml",
            "matriz-empresa.toml",
            "regresion.toml",
            "security-check.toml",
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
        self.assertGreaterEqual(len(skills), 12)

        for skill_file in skills:
            with self.subTest(skill=skill_file.parent.name):
                content = skill_file.read_text(encoding="utf-8").lstrip()
                self.assertTrue(content.startswith("---"), f"Falta frontmatter en {skill_file}")
                self.assertIn(f"name: {skill_file.parent.name}", content[:300])
                self.assertIn("description:", content[:500])

    def test_rules_templates_and_memory_are_populated(self) -> None:
        for folder, min_count in (("rules", 6), ("templates", 4), ("memory", 2)):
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


def patch_casos_toml() -> None:
    casos_path = ROOT / "commands" / "qa" / "casos.toml"
    if not casos_path.is_file():
        return
    content = casos_path.read_text(encoding="utf-8")
    marker = "company-matrix-adapter.md"
    if marker in content:
        print("[SKIP] commands/qa/casos.toml ya soporta plantillas corporativas.")
        return

    adapter_note = (
        "\nAdaptación corporativa automática:\n"
        "- Si el usuario adjunta una plantilla de empresa (`.xlsx`, `.csv`, `.md`) o existe `templates/company-matrix.*`, "
        "lee `rules/company-matrix-adapter.md` y respeta exactamente las columnas, IDs y catálogos de la empresa, exportando también el `.csv` listo para Excel.\n"
    )
    closing_idx = content.rfind('"""')
    if closing_idx != -1:
        updated = content[:closing_idx].rstrip() + "\n" + adapter_note + content[closing_idx:]
        casos_path.write_text(updated, encoding="utf-8")
        print("[OK] commands/qa/casos.toml actualizado con soporte de plantilla corporativa.")


def patch_gemini_md() -> None:
    gemini_path = ROOT / "GEMINI.md"
    if not gemini_path.is_file():
        return
    content = gemini_path.read_text(encoding="utf-8")
    marker = "## Plantillas Corporativas de Matriz QA"
    if marker in content:
        print("[SKIP] GEMINI.md ya incluye regla de plantillas corporativas.")
        return

    section = """
## Plantillas Corporativas de Matriz QA
- Cuando el usuario entregue una matriz de empresa (`.xlsx`, `.csv` o `.md`) o invoque `/qa:matriz-empresa`, aplica `rules/company-matrix-adapter.md`: extrae los encabezados exactos con `scripts/export_company_matrix.py`, llena cada columna sin modificar la estructura de la empresa y entrega tanto el reporte `.md`/`.html` como el `.csv` listo para Excel en `reports/`.
"""
    gemini_path.write_text(content.rstrip() + "\n" + section.lstrip(), encoding="utf-8")
    print("[OK] GEMINI.md actualizado con regla de plantillas corporativas.")


def main() -> None:
    for rel_path, content in FILES.items():
        target = ROOT / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content.lstrip("\n"), encoding="utf-8")
        print(f"[OK] Escrito: {rel_path}")

    patch_casos_toml()
    patch_gemini_md()

    for py_file in (*sorted((ROOT / "hooks").glob("*.py")), *sorted((ROOT / "scripts").glob("*.py"))):
        py_compile.compile(str(py_file), doraise=True)
    print("[OK] Todos los scripts Python compilan sin errores.")


if __name__ == "__main__":
    main()
