---
name: flaky-triage
description: Diagnóstico forense de fallos de CI y pruebas inestables (flaky tests), clasificación de causa raíz, remediación determinista sin sleeps y gestión del protocolo de cuarentena.
---

# Skill: Triage Forense de Fallos y Flaky Tests

## Cuándo aplicar este skill

Actívalo cuando fallen pruebas automatizadas en local o CI (GitHub Actions, Jenkins, GitLab, Azure Pipelines), cuando existan timeouts intermitentes o cuando debas clasificar si un rojo en pipeline es un bug real o ruido de automatización.

## Flujo de diagnóstico paso a paso

### 1. Recolectar señales antes de concluir

Revisa siempre en este orden:

1. Mensaje de error y stacktrace exacto (línea del test vs. línea del Page Object).
2. Evidencia del fallo: captura de pantalla, video, traza de Playwright (`trace.zip`) o logs de red (status `4xx`/`5xx`, peticiones pendientes).
3. Contexto de ejecución: ¿falló en el primer intento y pasó en retry? ¿Falla solo en paralelo (`-n auto` / múltiples workers) o solo en CI?
4. Memoria histórica: consulta `memory/flaky-patterns.md` y `memory/lessons-learned.md`.

### 2. Árbol de decisión de causa raíz

Clasifica cada test fallido en una sola categoría:

- **`PRODUCT_BUG`**: La respuesta de la API o el comportamiento de la UI contradice la especificación (ej. `500 Internal Server Error`, cálculo erróneo, flujo roto). -> Generar reporte con `/qa:bug`.
- **`TEST_AUTOMATION_BUG`**: El producto cambió legítimamente (nuevo texto, nuevo flujo, nuevo contrato) o el test tiene un error de lógica/selector. -> Corregir Page Object o aserción.
- **`FLAKY_TEST`**: El comportamiento depende del timing, animaciones, orden de ejecución, zona horaria o datos compartidos. -> Asignar código `FLK-01` a `FLK-07` según `memory/flaky-patterns.md`.
- **`ENVIRONMENT_OR_DATA`**: Ambiente caído, base de datos sin _seed_, servicio externo con `502/503/504`, certificado o credenciales expiradas. -> Escalar a infraestructura/DevOps sin marcar el código como roto.
- **`SPEC_AMBIGUITY`**: Cambio no documentado cuyo comportamiento esperado requiere confirmación de Producto.

### 3. Reglas de remediación definitiva

- **Prohibido parchear un flaky test añadiendo `time.sleep()` o subiendo timeouts globales a 60s** sin entender la causa raíz.
- Sustituye siempre esperas ciegas por condiciones deterministas: respuesta HTTP específica, estado interactivo del elemento, estabilidad del DOM o datos aislados por UUID.
- Si el arreglo requiere cambios en la aplicación (ej. agregar `data-testid` o corregir una condición de carrera en frontend), aplica el **Protocolo de Cuarentena** de `memory/flaky-patterns.md` con ticket asociado y propone la entrada para la bitácora histórica.
