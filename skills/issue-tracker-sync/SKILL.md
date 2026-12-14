---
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
