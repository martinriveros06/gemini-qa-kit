---
name: ci-docker-qa
description: Contenerización de suites QA con Docker y pipelines CI/CD en GitHub Actions (ejecución headless, sharding/paralelismo, reportes JUnit/HTML/Allure, subida de evidencias en fallo y Quality Gates).
---

# Skill: QA en CI/CD y Docker (Continuous Testing)

## Cuándo aplicar este skill

Actívalo cuando necesites empaquetar pruebas automatizadas en Docker, crear workflows de GitHub Actions, configurar Quality Gates en Pull Requests o automatizar la publicación de reportes y capturas de fallos.

## Estándares para Docker en QA

- **Imágenes base reproducibles:** fijar versión exacta (ej. `python:3.12-slim` o `mcr.microsoft.com/playwright:v1.50.0-noble`), nunca `:latest` en pipelines enterprise.
- **Ejecución sin root:** crear usuario no privilegiado en el `Dockerfile` cuando sea posible.
- **Memoria compartida:** en contenedores con Chromium/Chrome usar `--ipc=host` o `--shm-size=1gb` (además de `--disable-dev-shm-usage`) para evitar caídas aleatorias del navegador (`Target crashed`).
- **Secretos fuera de la imagen:** inyectar `QA_BASE_URL`, tokens y credenciales únicamente en tiempo de ejecución vía variables de entorno, nunca con `COPY .env` ni `ENV SECRET=...`.

## Estándares para GitHub Actions (Enterprise Pipeline)

1. **Separación por velocidad y riesgo:**
   - **En cada Pull Request:** _lint_ (`ruff` / `eslint`) + pruebas unitarias/API + Smoke E2E rápido (< 5-10 min).
   - **Nightly / Pre-release (`schedule` o `workflow_dispatch`):** suite completa de regresión E2E con _sharding_ en paralelo.
2. **Evidencia garantizada siempre (`if: always()`):**
   - Subir reportes (`junit.xml`, `playwright-report/`, `allure-results/`) y capturas/trazas de fallo mediante `actions/upload-artifact@v4` con `retention-days: 14`, incluso cuando el paso de pruebas falle.
3. **Cancelación de corridas obsoletas:**
   - Configurar `concurrency` por rama/PR para evitar colas innecesarias en CI.
4. **Calidad y trazabilidad:**
   - Usar códigos de salida reales (`0` pasa, `!= 0` bloquea el merge) en los _Quality Gates_.
   - Evitar `continue-on-error: true` en pruebas críticas (solo permitido de forma explícita en suites etiquetadas en cuarentena).

```yaml
name: QA Gate

on:
  pull_request:
  workflow_dispatch:

concurrency:
  group: qa-${{ github.ref }}
  cancel-in-progress: true

jobs:
  qa-suite:
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Instalar dependencias
        run: pip install -r requirements.txt
      - name: Ejecutar QA Gate
        env:
          QA_ENV: qa
          QA_BASE_URL: ${{ secrets.QA_BASE_URL }}
          HEADLESS: "true"
        run: pytest -n auto --junitxml=reports/junit.xml
      - name: Subir evidencia y reportes
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: qa-artifacts-${{ github.run_id }}
          path: |
            reports/
            screenshots/
          retention-days: 14
```
