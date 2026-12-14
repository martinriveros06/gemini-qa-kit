---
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
