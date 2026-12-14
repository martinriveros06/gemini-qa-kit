---
name: selenium-python
description: Arquitectura enterprise de automatización E2E con Python, pytest y Selenium 4 (Page Object Model, esperas explícitas, fixtures con captura automática en fallo, ejecución paralela y configuración headless).
---

# Skill: Automatización Enterprise — Python + pytest + Selenium 4

## Cuándo aplicar este skill

Actívalo al crear, refactorizar o depurar pruebas de interfaz web en Python con Selenium y pytest.

## Arquitectura obligatoria

```text
proyecto/
├── conftest.py          # Fixtures de driver, ambiente, opciones headless y captura en fallo
├── pages/
│   ├── base_page.py     # Acciones encapsuladas con WebDriverWait explícito
│   └── login_page.py    # Selectores y acciones de la vista (cero asserts de negocio)
└── tests/
    └── test_login.py    # Flujos de negocio y aserciones pytest
```

## Patrones obligatorios

### 1. Driver limpio y configurable en `conftest.py`

- Usa Selenium 4 (Selenium Manager gestiona el driver automáticamente sin binarios manuales).
- Configura `HEADLESS`, `QA_BASE_URL` y `DEFAULT_TIMEOUT_MS` desde variables de entorno.
- Incluye flags de estabilidad para CI/Docker (`--no-sandbox`, `--disable-dev-shm-usage`, `--window-size=1920,1080`).
- Adjunta captura de pantalla automática en `pytest_runtest_makereport` solo cuando `report.failed` sea verdadero.

```python
import os
from pathlib import Path
import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


@pytest.fixture
def driver(request: pytest.FixtureRequest):
    options = Options()
    if os.getenv("HEADLESS", "true").lower() == "true":
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    browser = webdriver.Chrome(options=options)
    yield browser

    rep_call = getattr(request.node, "rep_call", None)
    if rep_call and rep_call.failed:
        out_dir = Path("screenshots")
        out_dir.mkdir(exist_ok=True)
        browser.save_screenshot(str(out_dir / f"{request.node.name}.png"))
    browser.quit()
```

### 2. Sincronización estricta

- **Nunca** uses `time.sleep()`.
- **Nunca** combines `implicitly_wait()` con `WebDriverWait`.
- Encapsula todas las interacciones (`click`, `fill`, `wait_visible`, `wait_url_contains`, `wait_invisible`) dentro de `BasePage`.
- Ante `StaleElementReferenceException` en tablas o SPA dinámicas, re-localiza el elemento mediante el _locator_ (`tuple[str, str]`), nunca guardando referencias a `WebElement` en atributos de instancia.

### 3. Paralelismo y aislamiento

- Diseña cada test para ejecutarse en paralelo con `pytest -n auto` (`pytest-xdist`).
- Respeta siempre las prioridades de selectores y convenciones definidas en `rules/python-selenium.md`.
