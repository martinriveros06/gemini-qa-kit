# Plan de Pruebas — <Proyecto / Release / Módulo>

## 1. Objetivo y contexto

- **Referencia:** `<PR / Epic / Release>`
- **Objetivo:** `<Qué se valida y qué riesgo de negocio se mitiga>`

## 2. Alcance

### Dentro del alcance (In Scope)

- `<Funcionalidad o flujo 1>`
- `<Funcionalidad o flujo 2>`

### Fuera del alcance (Out of Scope)

- `<Qué NO se probará en este ciclo y por qué>`

## 3. Estrategia y tipos de prueba

| Tipo de prueba     | Herramienta / Enfoque             | Nivel de prioridad |
| :----------------- | :-------------------------------- | :----------------- |
| Funcional / Manual | Casos críticos + exploratoria     | Alta               |
| API / Contratos    | pytest / Playwright API / Postman | Alta               |
| E2E / UI           | Playwright / Selenium             | Media              |
| Regresión          | Smoke + módulos impactados        | Alta               |
| Seguridad básica   | Roles, permisos, validaciones     | Media              |

## 4. Matriz de riesgos

| Riesgo                         | Impacto | Probabilidad | Mitigación en pruebas                            |
| :----------------------------- | :------ | :----------- | :----------------------------------------------- |
| `<Ej: fallo en pagos o login>` | Alto    | Media        | `<Suite smoke automatizada + pruebas negativas>` |

## 5. Ambiente y datos de prueba

- **Ambiente:** `<QA / Staging>`
- **Roles / Usuarios requeridos:** `<Admin, Usuario estándar, Sin permisos>`
- **Dependencias externas:** `<APIs de terceros, mocks, feature flags>`

## 6. Criterios de entrada y salida

- **Entrada:** Build desplegado en QA, smoke básico en verde, criterios de aceptación definidos.
- **Salida:** 100% de casos críticos ejecutados, 0 bugs Críticos/Bloqueantes abiertos, bugs Medios/Bajos documentados y aceptados.
