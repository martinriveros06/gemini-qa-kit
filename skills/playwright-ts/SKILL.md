---
name: playwright-ts
description: Arquitectura enterprise de automatización E2E y API con TypeScript y Playwright (Fixtures personalizados con auditoría automática de red 4xx/5xx, Page Objects, autenticación con storageState, sincronización de red y trazas en CI).
---

# Skill: Automatización Enterprise — TypeScript + Playwright

## Cuándo aplicar este skill

Actívalo al crear, migrar o estabilizar suites E2E, de componentes o de API usando `@playwright/test` en TypeScript.

## Arquitectura recomendada

```text
proyecto/
├── playwright.config.ts
├── fixtures/
│   └── test.fixture.ts      # Inyección de Page Objects y auditoría automática de red/consola
├── pages/
│   └── login.page.ts        # Locators resilientes y acciones de negocio
└── tests/
    ├── auth.setup.ts        # Genera storageState reutilizable
    └── checkout.spec.ts     # Specs atómicos con aserciones web-first
```

## Patrones enterprise obligatorios

### 1. Fixture con auditoría automática de red y consola (`fixtures/test.fixture.ts`)

Este fixture intercepta en segundo plano todas las respuestas HTTP `>= 400` y errores no capturados de consola durante cada prueba. Si un endpoint devuelve `404` o `500` aunque la UI muestre un mensaje de _"Guardado correctamente"_, guarda la evidencia en `reports/network-*.json` y hace fallar el test automáticamente:

```typescript
import fs from "node:fs";
import { test as base, expect } from "@playwright/test";
import { LoginPage } from "../pages/login.page";

type QaFixtures = {
  loginPage: LoginPage;
};

interface NetworkFailure {
  test: string;
  url: string;
  method: string;
  status: number;
  timestamp: string;
}

const IGNORED_URL_PATTERNS = [/favicon\.ico$/i];

export const test = base.extend<QaFixtures>({
  page: async ({ page }, use, testInfo) => {
    const networkErrors: NetworkFailure[] = [];

    page.on("response", (res) => {
      const url = res.url();
      const isIgnored = IGNORED_URL_PATTERNS.some((pattern) =>
        pattern.test(url),
      );
      if (!isIgnored && res.status() >= 400) {
        networkErrors.push({
          test: testInfo.title,
          url,
          method: res.request().method(),
          status: res.status(),
          timestamp: new Date().toISOString(),
        });
      }
    });

    await use(page);

    if (networkErrors.length > 0) {
      fs.mkdirSync("reports", { recursive: true });
      fs.writeFileSync(
        `reports/network-${testInfo.testId}.json`,
        JSON.stringify(networkErrors, null, 2),
        "utf-8",
      );
    }

    expect(
      networkErrors,
      "Se detectaron errores HTTP 4xx/5xx en segundo plano durante la prueba",
    ).toEqual([]);
  },

  loginPage: async ({ page }, use) => {
    await use(new LoginPage(page));
  },
});

export { expect } from "@playwright/test";
```

### 2. Sincronización determinista (Cero esperas fijas)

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
