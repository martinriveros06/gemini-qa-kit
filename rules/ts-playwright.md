# Estándares de Automatización — TypeScript + Playwright

## Selectores (prioridad orientada al usuario)

1. `page.getByRole('button', { name: 'Guardar' })`
2. `page.getByLabel('Correo electrónico')`
3. `page.getByPlaceholder(...)` / `page.getByText(...)`
4. `page.getByTestId('submit-order')`
5. Selectores CSS/XPath únicamente como último recurso. **Nunca** uses `page.$()` ni `ElementHandle`; trabaja siempre con `Locator`.

## Sincronización y aserciones

- **Prohibido** usar `await page.waitForTimeout(...)`.
- Usa siempre aserciones _web-first_ con auto-reintento (`await expect(locator).toBeVisible()`, `toHaveText()`, `toHaveURL()`), nunca `expect(await locator.isVisible()).toBe(true)`.
- Para llamadas de red críticas, sincroniza con `Promise.all([page.waitForResponse(...), action])` en lugar de pausas fijas.

```typescript
import { expect, type Locator, type Page } from "@playwright/test";

export class LoginPage {
  readonly emailInput: Locator;
  readonly passwordInput: Locator;
  readonly submitButton: Locator;

  constructor(private readonly page: Page) {
    this.emailInput = page.getByLabel("Correo electrónico");
    this.passwordInput = page.getByLabel("Contraseña");
    this.submitButton = page.getByRole("button", { name: "Iniciar sesión" });
  }

  async login(email: string, password: string): Promise<void> {
    await this.emailInput.fill(email);
    await this.passwordInput.fill(password);
    await this.submitButton.click();
  }
}
```

## Aislamiento, velocidad y evidencia

- Mantén cada test independiente y apto para ejecución en paralelo (`fullyParallel: true`).
- Reutiliza autenticación mediante `storageState` en un proyecto de _setup_ cuando las pruebas no estén validando el login en sí.
- Configura evidencia automática en `playwright.config.ts`:
  - `trace: 'on-first-retry'`
  - `screenshot: 'only-on-failure'`
  - `video: 'retain-on-failure'`
