# Referencia Rápida de Comandos (`/qa:*`)

Todos los comandos se ejecutan directamente dentro de una sesión de **Gemini CLI** una vez enlazada la extensión. Puedes pasar texto directo, rutas de archivos con `@archivo` o capturas de pantalla.

---

## Catálogo de comandos

| Comando              | Propósito principal                                                                        | Ejemplo de uso                                                  |
| :------------------- | :----------------------------------------------------------------------------------------- | :-------------------------------------------------------------- |
| `/qa:casos`          | Diseña matriz de casos (Positivos, Negativos, Borde, RBAC) + Gherkin BDD.                  | `/qa:casos @historia_login.md`                                  |
| `/qa:bug`            | Redacta un reporte forense de defecto sanitizado y listo para Jira/GitHub.                 | `/qa:bug @error_500.png el botón pagar falla al segundo clic`   |
| `/qa:triage`         | Clasifica fallos de CI/pruebas (`PRODUCT_BUG`, `FLAKY_TEST`, `TEST_AUTOMATION_BUG`, etc.). | `/qa:triage @pytest_output.log`                                 |
| `/qa:test-plan`      | Construye un Plan de Pruebas basado en riesgo (RBT) y Quality Gates.                       | `/qa:test-plan Módulo de facturación electrónica v2`            |
| `/qa:api-tests`      | Genera pruebas automatizadas de API (contratos, negativos, RBAC/IDOR).                     | `/qa:api-tests @openapi.yaml POST /api/v1/orders en Python`     |
| `/qa:e2e`            | Genera Page Objects + tests E2E sin `sleep()` ni XPaths absolutos.                         | `/qa:e2e flujo de checkout con Playwright TypeScript @dom.html` |
| `/qa:regresion`      | Analiza impacto de un cambio/PR y propone regresión en 3 niveles + Go/No-Go.               | `/qa:regresion revisa el git diff actual contra main`           |
| `/qa:security-check` | Auditoría funcional defensiva basada en OWASP Top 10 práctico para QA.                     | `/qa:security-check @orders_controller.py`                      |

---

## Flujos recomendados del día a día

### 1. Recibes una historia nueva (Shift-Left)

1. Ejecuta `/qa:test-plan` para definir riesgos y estrategia.
2. Ejecuta `/qa:casos` sobre los criterios de aceptación o mockup.
3. Si toca pagos, permisos o datos sensibles, complementa con `/qa:security-check`.

### 2. Encuentras un error probando manualmente

1. Toma captura de pantalla y copia el error de consola/Network.
2. Ejecuta `/qa:bug @captura.png <contexto>`.
3. Copia el resultado directamente a tu gestor de tickets (ya viene sin tokens ni contraseñas expuestas).

### 3. Se rompe el pipeline o falla un test automatizado

1. Ejecuta `/qa:triage` pasando el log o traza.
2. Si es `PRODUCT_BUG`, genera el ticket con `/qa:bug`.
3. Si es `FLAKY_TEST`, aplica la corrección sugerida y guarda el patrón en `memory/flaky-patterns.md`.

### 4. Antes de aprobar un Pull Request o Release

1. Ejecuta `/qa:regresion` sobre los cambios de la rama.
2. Corre los comandos Smoke y Regresión Dirigida propuestos.
3. Valida los criterios **Go / No-Go**.
