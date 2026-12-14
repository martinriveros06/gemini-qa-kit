# Arquitectura de Gemini QA Kit

**Gemini QA Kit** es una extensión modular para Gemini CLI diseñada con enfoque de ingeniería QA enterprise. Combina contexto estructurado, comandos reutilizables, _skills_ cargables bajo demanda, memoria institucional y _hooks_ deterministas escritos en Python estándar.

---

## Flujo de ejecución

```text
Prompt / Comando (/qa:*)
        │
        ▼
[1] Contexto base (GEMINI.md) + Reglas (rules/) + Plantillas (templates/)
        │
        ▼
[2] Skills bajo demanda (skills/*/SKILL.md) + Memoria (memory/)
        │
        ▼
[3] BeforeTool Hook (hooks/block_prod.py)
    └─ Bloquea URLs de producción, QA_ENV=prod y comandos destructivos
        │
        ▼
[4] Ejecución de herramientas (edición, shell, servidores MCP)
        │
        ▼
[5] AfterTool Hook (hooks/run_edited_test.py)
    └─ Si se edita un test, corre py_compile + ruff + pytest / Playwright
        │
        ▼
[6] AfterAgent Hook (hooks/check_secrets_and_sleeps.py)
    └─ Quality Gate: bloquea secretos hardcodeados, sleep() y XPaths absolutos
```

---

## Responsabilidad de cada capa

| Directorio / Archivo              | Rol en la arquitectura                                                                                          |
| :-------------------------------- | :-------------------------------------------------------------------------------------------------------------- |
| `gemini-extension.json`           | Manifiesto que registra el repositorio como extensión nativa de Gemini CLI.                                     |
| `GEMINI.md`                       | Reglas globales no negociables y ciclo de trabajo QA (diseñar → automatizar → verificar → triage → documentar). |
| `commands/qa/*.toml`              | Flujos ejecutables con `/qa:<comando>` listos para el trabajo diario.                                           |
| `skills/*/SKILL.md`               | Conocimiento técnico profundo que el agente carga solo cuando la tarea lo requiere.                             |
| `rules/*.md`                      | Estándares obligatorios por disciplina (QA manual, APIs, Python/Selenium, TypeScript/Playwright).               |
| `templates/*.md`                  | Formatos estandarizados para bugs, matrices de casos, planes de prueba y cartas exploratorias.                  |
| `memory/*.md`                     | Memoria histórica del equipo: taxonomía de _flaky tests_ (`FLK-01` a `FLK-07`) y análisis de causa raíz (RCA).  |
| `hooks/*.py` + `hooks/hooks.json` | Controles deterministas fuera del modelo (seguridad, verificación real y Quality Gate).                         |
| `mcp/mcp-templates.json`          | Plantillas de conexión opcional con navegador (Playwright/Chrome DevTools), GitHub y Jira.                      |
| `scripts/` + `tests/`             | Diagnóstico (`doctor.py`), instaladores multiplataforma y suite de autoverificación (`unittest`).               |

---

## Principios de diseño

1. **Determinismo sobre confianza ciega:** Los controles críticos (no tocar producción, no filtrar secretos, no entregar tests con errores de sintaxis) viven en _hooks_ de Python, no solo en instrucciones de texto.
2. **Cero dependencias externas en el núcleo:** Todos los _hooks_, `doctor.py` y las pruebas del kit corren con la librería estándar de Python 3.11+.
3. **Separación de responsabilidades:** Los Page Objects no llevan aserciones de negocio, las plantillas viven fuera de los prompts y la memoria de incidentes se mantiene auditable en Markdown.
