---
name: manual-test-design
description: Técnicas formales de diseño de casos de prueba (Partición de Equivalencia, Valores Límite, Tablas de Decisión, Transición de Estados, Pairwise y Pruebas Exploratorias SBTM) para historias de usuario, requisitos y pantallas.
---

# Skill: Diseño Enterprise de Pruebas Manuales

## Cuándo aplicar este skill

Actívalo siempre que el usuario pida diseñar casos de prueba, revisar criterios de aceptación, auditar requisitos, armar matrices de cobertura o preparar sesiones de prueba exploratoria.

## Metodología obligatoria de análisis

### 1. Descomposición del requisito (Shift-Left)

Antes de escribir casos, audita la especificación buscando:

- **Reglas implícitas:** validaciones de formato, obligatoriedad, estados previos, permisos por rol y comportamiento ante errores de red.
- **Ambigüedades:** términos subjetivos (_"rápido"_, _"intuitivo"_, _"mensaje adecuado"_) sin criterio medible. Regístralos en la sección de **Dudas abiertas** para Producto/Desarrollo.

### 2. Selección de técnicas formales según el tipo de funcionalidad

Aplica explícitamente las técnicas que correspondan:

| Tipo de funcionalidad                              | Técnica obligatoria                                  | Qué debes generar                                                                                                                     |
| :------------------------------------------------- | :--------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------ |
| Campos de entrada, rangos numéricos o longitudes   | **Partición de Equivalencia + Valores Límite (BVA)** | Válido típico, `min`, `min - 1`, `max`, `max + 1`, `0`, vacío, espacios en blanco, caracteres especiales/UTF-8 (`ñ`, tildes, emojis). |
| Múltiples reglas de negocio combinadas             | **Tabla de Decisión**                                | Combinaciones clave de condiciones (ej. _Cliente VIP × Cupón vencido × Stock=0_) sin omitir conflictos de reglas.                     |
| Flujos con ciclo de vida (pedidos, tickets, pagos) | **Transición de Estados**                            | Transiciones válidas + intentos de transiciones prohibidas (ej. saltar de `Borrador` directo a `Pagado` o editar un `Anulado`).       |
| Muchos parámetros o filtros combinables            | **Combinatoria (Pairwise)**                          | Conjunto mínimo de combinaciones que cubre todos los pares de valores críticos.                                                       |
| Permisos y multi-tenant                            | **Matriz RBAC**                                      | Tabla `Acción × Rol` (Admin, Operador, Solo lectura, Anónimo, Usuario de otra organización).                                          |

### 3. Reglas de calidad por caso de prueba

- **Trazabilidad:** vincula cada caso (`TC-001`, `TC-002`...) al criterio de aceptación o riesgo que cubre.
- **Priorización por riesgo:** etiqueta cada caso con `P0` (Smoke/Crítico), `P1` (Alto), `P2` (Medio) o `P3` (Bajo).
- **Datos concretos:** prohíbe descripciones vagas; especifica el valor exacto a ingresar.
- **Evaluación de automatización:** marca si cada caso conviene automatizarlo en **API**, **E2E** o dejarlo **Manual/Exploratorio**.

### 4. Plantillas asociadas

- Para matrices formales y Gherkin, usa estrictamente `templates/test-cases-matrix.md`.
- Para sesiones exploratorias acotadas por tiempo (_Session-Based Test Management_), usa `templates/exploratory-charter.md`.
