# Estándares de Automatización — Python + pytest + Selenium

## Arquitectura (Page Object Model)

- Separa estrictamente la estructura en:
  - `pages/`: selectores y acciones de usuario sobre cada pantalla. Sin `assert` de negocio dentro de los Page Objects.
  - `tests/`: flujos de prueba y aserciones (`assert`). Sin llamadas directas a `driver.find_element(...)`.
  - `conftest.py`: fixtures de configuración del navegador, ambiente y hooks de reporte/capturas.

## Selectores (orden de prioridad)

1. Atributos dedicados de prueba: `[data-testid='...']` o `[data-cy='...']`
2. `By.ID` estable (nunca IDs autogenerados con hashes)
3. `By.NAME` o atributos ARIA (`[aria-label='...']`)
4. `By.CSS_SELECTOR` corto y semántico
5. `By.XPATH` relativo solo cuando no exista alternativa. **Prohibido XPath absoluto** (`/html/body/...`).

## Sincronización y esperas

- **Prohibido** usar `time.sleep()` para esperar carga de elementos.
- **No mezcles** `driver.implicitly_wait()` con `WebDriverWait`. Usa solo esperas explícitas (`WebDriverWait` + `expected_conditions`).
- Encapsula las acciones comunes (`click`, `fill`, `get_text`, `is_visible`) en una clase `BasePage`.

```python
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


class BasePage:
    def __init__(self, driver, timeout: int = 15) -> None:
        self.driver = driver
        self.wait = WebDriverWait(driver, timeout)

    def click(self, locator: tuple[str, str]) -> None:
        self.wait.until(EC.element_to_be_clickable(locator)).click()

    def fill(self, locator: tuple[str, str], text: str) -> None:
        element = self.wait.until(EC.visibility_of_element_located(locator))
        element.clear()
        element.send_keys(text)
```

## Ejecución y calidad

- Lee `QA_BASE_URL`, `HEADLESS` y `DEFAULT_TIMEOUT_MS` desde variables de entorno (`.env`).
- Captura pantalla automáticamente al fallar un test mediante el hook `pytest_runtest_makereport`.
- Usa _type hints_, nombres descriptivos (`test_<funcionalidad>_<escenario>_<resultado>`) y valida sintaxis/estilo con `ruff`.
