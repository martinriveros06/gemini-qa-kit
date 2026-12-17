# Gobernanza de Reglas de Negocio y Control de Scope Drift

## 1. Fuente Única de Verdad Viva (`business-rules/`)
Todo proyecto evaluado mantiene sus reglas de negocio vigentes en archivos versionados dentro de la carpeta `business-rules/` del workspace (un archivo por módulo, ej. `business-rules/perfilamiento.md`, `business-rules/login.md`, `business-rules/pagos.md`).

Cada archivo de módulo debe mantener obligatoriamente esta estructura:
1. **Encabezado del Módulo:** Nombre, versión interna (ej. `v1.2`), fecha de última actualización y estado (`VIGENTE`).
2. **Reglas de Negocio Activas (`RN-001`, `RN-002`, ...):** Reglas concretas, verificables y sin ambigüedad (campos obligatorios, validaciones, flujos condicionales, mensajes y restricciones de UI/Backend).
3. **Historial de Cambios de Alcance:** Tabla con `Versión | Fecha | Origen / Quién informó | Regla afectada | Cambio realizado`.

## 2. Clasificación de Impacto y Desalineación (`SCOPE_DRIFT`)
Cuando ingresa un cambio de alcance o se contrasta la UI/código real contra `business-rules/`:
- **`SCOPE_DRIFT` (Crítico / Bloqueante):** La UI o el código hacen algo distinto a la regla vigente o contradicen un criterio de aceptación sin actualización formal. Prohibido marcar la prueba como `OK` mientras exista drift sin confirmar.
- **`OBSOLETO`:** Caso de prueba o script automatizado que hoy valida una regla antigua y produciría un falso positivo o falso negativo.
- **`ACTUALIZAR`:** Caso existente cuya precondición, paso o resultado esperado debe ajustarse a la nueva versión de la regla.
- **`NUEVO`:** Cobertura faltante requerida por la regla incorporada.
- **`ALINEADO`:** Comportamiento observado coincide 100% con la regla vigente.

## 3. Bloque Obligatorio de Confirmación Rápida (Dev / UI / PO)
Todo reporte generado por `/qa:sync-reglas` o `/qa:drift-check` (y cualquier matriz de `/qa:casos` donde existan reglas cambiantes) debe incluir al final una sección llamada **`## Confirmación Rápida para Equipo (Copiar y pegar en Teams / Slack / WhatsApp)`** con:
- Un mensaje breve de 3 a 5 viñetas en lenguaje directo para validar con Dev, UI y PO si las reglas y cambios detectados siguen vigentes **antes** de certificar el módulo.
