---
name: selenium-python
description: Arquitectura enterprise de automatización E2E con Python, pytest y Selenium 4 (Page Object Model, esperas explícitas, auditoría automática de red vía CDP, captura en fallo, ejecución paralela y configuración headless).
---

# Skill: Automatización Enterprise — Python + pytest + Selenium 4

## Cuándo aplicar este skill

Actívalo al crear, refactorizar o depurar pruebas de interfaz web en Python con Selenium y pytest.

## Arquitectura obligatoria

```text
proyecto/
├── conftest.py          # Fixtures de driver, auditoría de red CDP, headless y captura en fallo
├── pages/
│   ├── base_page.py     # Acciones encapsuladas con WebDriverWait explícito
│   └── login_page.py    # Selectores y acciones de la vista (cero asserts de negocio)
└── tests/
    └── test_login.py    # Flujos de negocio y aserciones pytest
```

## Patrones obligatorios

### 1. Driver limpio con auditoría automática de red en `conftest.py`

- Usa Selenium 4 (Selenium Manager gestiona el driver automáticamente sin binarios manuales).
- Activa `goog:loggingPrefs` (`performance`) para capturar respuestas HTTP `>= 400` en segundo plano y fallar el test aunque la pantalla muestre un mensaje aparente de éxito.
- Guarda evidencia en `reports/network_<test>.json` y captura de pantalla en `screenshots/` cuando hay fallo.

```python
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

IGNORED_URL_SUFFIXES = ("favicon.ico",)


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, f"rep_{rep.when}", rep)


def collect_network_errors(browser: webdriver.Chrome, test_name: str) -> list[dict[str, object]]:
    """Extrae respuestas HTTP 4xx/5xx desde los logs de Chrome DevTools Protocol."""
    errors: list[dict[str, object]] = []
    try:
        raw_logs = browser.get_log("performance")
    except Exception:  # noqa: BLE001
        return errors

    for entry in raw_logs:
        try:
            message = json.loads(entry["message"])["message"]
        except (KeyError, json.JSONDecodeError):
            continue

        if message.get("method") != "Network.responseReceived":
            continue

        response = message.get("params", {}).get("response", {})
        status = int(response.get("status", 0))
        url = str(response.get("url", ""))

        if status >= 400 and not url.lower().endswith(IGNORED_URL_SUFFIXES):
            errors.append(
                {
                    "test": test_name,
                    "url": url,
                    "status": status,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            )
    return errors


@pytest.fixture
def driver(request: pytest.FixtureRequest):
    options = Options()
    if os.getenv("HEADLESS", "true").lower() == "true":
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.set_capability("goog:loggingPrefs", {"performance": "ALL"})

    browser = webdriver.Chrome(options=options)
    yield browser

    network_errors = collect_network_errors(browser, request.node.name)
    rep_call = getattr(request.node, "rep_call", None)
    test_failed = bool(rep_call and rep_call.failed) or bool(network_errors)

    if test_failed:
        out_dir = Path("screenshots")
        out_dir.mkdir(exist_ok=True)
        browser.save_screenshot(str(out_dir / f"{request.node.name}.png"))

    browser.quit()

    if network_errors:
        reports_dir = Path("reports")
        reports_dir.mkdir(exist_ok=True)
        (reports_dir / f"network_{request.node.name}.json").write_text(
            json.dumps(network_errors, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        pytest.fail(f"Errores HTTP 4xx/5xx detectados en segundo plano: {network_errors}")
```

### 2. Sincronización estricta

- **Nunca** uses `time.sleep()`.
- **Nunca** combines `implicitly_wait()` con `WebDriverWait`.
- Encapsula todas las interacciones (`click`, `fill`, `wait_visible`, `wait_url_contains`, `wait_invisible`) dentro de `BasePage`.
- Ante `StaleElementReferenceException` en tablas o SPA dinámicas, re-localiza el elemento mediante el _locator_ (`tuple[str, str]`), nunca guardando referencias a `WebElement` en atributos de instancia.

### 3. Paralelismo y aislamiento

- Diseña cada test para ejecutarse en paralelo con `pytest -n auto` (`pytest-xdist`).
- Respeta siempre las prioridades de selectores y convenciones definidas en `rules/python-selenium.md`.
