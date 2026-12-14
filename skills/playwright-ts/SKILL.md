---
name: playwright-ts
description: Arquitectura enterprise de automatización E2E y API con TypeScript y Playwright (Fixtures personalizados, Page Objects, autenticación con storageState, sincronización de red, mocking y trazas en CI).
---

# Skill: Automatización Enterprise — TypeScript + Playwright

## Cuándo aplicar este skill

Actívalo al crear, migrar o estabilizar suites E2E, de componentes o de API usando `@playwright/test` en TypeScript.

## Arquitectura recomendada

```text
proyecto/
├── playwright.config.ts
├── fixtures/
│   └── test.fixture.ts      # Inyección de Page Objects y contextos por rol
├── pages/
│   └── login.page.ts        # Locators resilientes y acciones de negocio
└── tests/
    ├── auth.setup.ts        # Genera storageState reutilizable
    └── checkout.spec.ts     # Specs atómicos con aserciones web-first
```

## Patrones enterprise obligatorios

### 1. Inyección de Page Objects con Fixtures

Evita instanciar `new LoginPage(page)` repetidamente en cada test; inyecta los Page Objects desde un fixture tipado:

```typescript
import { test as base } from "@playwright/test";
import { LoginPage } from "../pages/login.page";

type QaFixtures = {
  loginPage: LoginPage;
};

export const test = base.extend<QaFixtures>({
  loginPage: async ({ page }, use) => {
    await use(new LoginPage(page));
  },
});

export { expect } from "@playwright/test";
```

### 2. Sincronización determinista (Cero `waitForTimeout`)

- Usa siempre aserciones _web-first_: `await expect(locator).toBeVisible()`, `toHaveText()`, `toBeEnabled()`, `toHaveURL()`.
- Para validar efectos dependientes de backend, registra la espera de red **antes** de disparar la acción:

```typescript
const [response] = await Promise.all([
  page.waitForResponse(
    (res) =>
      res.url().includes("/api/v1/orders") && res.request().method() === "POST",
  ),
  page.getByRole("button", { name: "Confirmar pedido" }).click(),
]);
expect(response.status()).toBe(201);
```

### 3. Autenticación veloz y pruebas aisladas

- Usa proyectos de _setup_ con `storageState` para reutilizar sesiones válidas en suites grandes; prueba el flujo de login real solo en su spec dedicado.
- Usa `page.route()` solo para simular errores controlados de terceros (ej. `500`, `503`, timeouts), nunca para ocultar fallos reales de tu propio backend en pruebas E2E críticas.
- Respeta siempre la prioridad de _locators_ y configuración de trazas de `rules/ts-playwright.md`.
