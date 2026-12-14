# Gemini QA Kit

Extensión modular de **ingeniería QA enterprise** para **Gemini CLI**. Estandariza y automatiza todo el ciclo de calidad —manual, API, E2E, regresión, triage de _flaky tests_ y seguridad funcional— combinando comandos ejecutables, _skills_ bajo demanda, memoria institucional y **hooks deterministas en Python**.

---

## Qué incluye

- **8 comandos listos para usar (`/qa:*`):** diseño de casos, reportes de bugs sanitizados, triage forense, planes de prueba basados en riesgo, automatización de API/E2E, análisis de regresión y auditoría de seguridad OWASP.
- **8 _skills_ especializados (`skills/`):** se cargan solo cuando la tarea lo requiere (QA manual, reportes forenses, APIs, triage de _flaky tests_, Python + Selenium, TypeScript + Playwright, seguridad QA y CI/CD con Docker).
- **3 _hooks_ deterministas (`hooks/`):**
  - `BeforeTool` (`block_prod.py`): bloquea ejecución contra dominios de producción definidos en `.env`, variables `QA_ENV=prod` y comandos destructivos.
  - `AfterTool` (`run_edited_test.py`): cada vez que el agente edita o crea un test Python o Playwright, valida sintaxis, corre _linter_ y ejecuta el test automáticamente en modo _headless_.
  - `AfterAgent` (`check_secrets_and_sleeps.py`): _Quality Gate_ que bloquea credenciales hardcodeadas, esperas fijas (`time.sleep`, `waitForTimeout`) y XPaths absolutos (`/html/body/...`).
- **Memoria institucional (`memory/`):** catálogo de patrones intermitentes (`FLK-01` a `FLK-07`), protocolo de cuarentena y bitácora de causa raíz (RCA).
- **Reglas y plantillas (`rules/`, `templates/`):** formatos consistentes para QA manual, Python/pytest/Selenium, TypeScript/Playwright y pruebas de API.
- **Plantillas MCP (`mcp/`):** configuración lista para Playwright MCP, Chrome DevTools, GitHub y Jira.
- **Autoverificación integrada (`scripts/doctor.py` + `tests/`):** diagnóstico local y suite de 23 pruebas unitarias sin dependencias externas.

---

## Instalación rápida

### Windows (PowerShell)

```powershell
# 1. Simular instalación sin modificar nada (opcional)
.\scripts\install.ps1 -DryRun

# 2. Validar entorno, crear .env y enlazar la extensión en Gemini CLI
.\scripts\install.ps1
```

> Si PowerShell restringe la ejecución de scripts locales, usa:
> `powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1`

### Linux / macOS

```bash
chmod +x scripts/install.sh
./scripts/install.sh
```

### Desde GitHub (una vez publicado)

```bash
gemini extensions install [https://github.com/](https://github.com/)<tu-usuario>/gemini-qa-kit
```

---

## Comandos disponibles

| Comando              | Qué automatiza                                                                          |
| :------------------- | :-------------------------------------------------------------------------------------- |
| `/qa:casos`          | Matriz de casos (Positivos, Negativos, Borde, RBAC) + escenarios Gherkin BDD.           |
| `/qa:bug`            | Reporte forense de defecto sanitizado (`[REDACTED]`) listo para Jira/GitHub.            |
| `/qa:triage`         | Diagnóstico de fallos de CI (`PRODUCT_BUG`, `FLAKY_TEST`, `TEST_AUTOMATION_BUG`, etc.). |
| `/qa:test-plan`      | Plan de pruebas basado en riesgo (RBT), pirámide y _Quality Gates_.                     |
| `/qa:api-tests`      | Suite automatizada de API (contratos JSON, códigos HTTP, negativos, IDOR/RBAC).         |
| `/qa:e2e`            | Page Objects + tests E2E en Playwright (TS) o Selenium (Python) sin `sleep()`.          |
| `/qa:regresion`      | Análisis de impacto sobre un PR/`git diff` y selección de regresión en 3 niveles.       |
| `/qa:security-check` | Checklist práctico OWASP Top 10 orientado a QA defensivo.                               |

---

## Verificación del entorno y pruebas del kit

```powershell
python scripts/doctor.py
python -m unittest discover -s tests -v
```

---

## Documentación

- [Arquitectura y ciclo de hooks](docs/ARCHITECTURE.md)
- [Guía de comandos y flujos diarios](docs/COMMANDS-REF.md)
- [Guía completa de instalación en Windows](docs/SETUP-WINDOWS.md)

---

## Licencia

Distribuido bajo licencia [MIT](LICENSE).
