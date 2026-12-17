---
name: spec-drift-governance
description: Gestión de reglas de negocio vivas por módulo (business-rules/), análisis de impacto sobre matrices y tests existentes, y detección de cambios silenciosos (SCOPE_DRIFT) entre reglas, UI real y código.
---

# Skill: Gobernanza de Reglas de Negocio y Detección de Scope Drift

## Cuándo aplicar este skill
Actívalo siempre que:
- Lleguen cambios de alcance por correo, Jira, Teams, Slack o chat que alteren cómo debe comportarse un módulo.
- Se necesite verificar si la interfaz real (vía Playwright MCP) o el código reciente (`git diff`) divergen de las reglas acordadas con negocio.
- Se requiera saber qué casos de prueba o scripts E2E/API quedaron obsoletos tras un cambio de requerimiento.

## Protocolo operativo

### Modo A: Sincronización de Reglas (`/qa:sync-reglas`)
1. Identifica el módulo objetivo y revisa si ya existe `business-rules/<modulo>.md` en el workspace.
2. Si no existe, créalo desde cero numerando cada regla (`RN-001`, `RN-002`, ...). Si ya existe, incrementa la versión (`v1.0` -> `v1.1`), registra el cambio en el **Historial de Cambios de Alcance** y actualiza las reglas afectadas sin borrar la trazabilidad histórica.
3. Escanea el workspace (`reports/*.md`, `reports/*.csv`, `tests/**/*`, `pages/**/*`) buscando casos de prueba o scripts que referencien el módulo o las reglas modificadas.
4. Genera una **Matriz de Impacto QA** clasificando cada artefacto existente como `OBSOLETO`, `ACTUALIZAR`, `NUEVO` o `ALINEADO`.
5. Redacta el bloque de **Confirmación Rápida para Equipo** listo para copiar y pegar.

### Modo B: Detección de Cambios Silenciosos (`/qa:drift-check`)
1. Lee las reglas vigentes en `business-rules/<modulo>.md` (si no existe archivo y el usuario pegó reglas en el prompt, úsalas como línea base).
2. Recolecta evidencia real de la implementación actual:
   - **Si hay URL y Playwright MCP activo:** navega a la URL en modo seguro, toma `browser_snapshot` y verifica pasos, botones, campos, validaciones y textos reales en pantalla.
   - **Si hay repositorio Git local:** inspecciona `git status` y `git diff` buscando cambios en validaciones, formularios, rutas o endpoints.
   - **Si el usuario pegó una descripción de lo que construyó UI/Dev:** contrástala punto por punto contra cada `RN-xxx`.
3. Compara cada `RN-xxx` contra lo observado y clasifica como `ALINEADO` o `SCOPE_DRIFT` (indicando riesgo de **falso verde**).
4. Nunca apruebes un flujo con `SCOPE_DRIFT` abierto: emite veredicto `BLOQUEADO POR SCOPE_DRIFT` o `PENDIENTE DE ALINEACIÓN` e incluye el bloque de **Confirmación Rápida para Equipo**.
