---
name: a11y-and-performance
description: Auditoría automatizada de accesibilidad WCAG 2.2 AA (ARIA, contraste, etiquetas de formulario, navegación por teclado) y Core Web Vitals (LCP, CLS, TTFB, FCP) con Playwright.
---

# Skill: Accesibilidad (WCAG 2.2 AA) y Core Web Vitals

## Cuándo aplicar este skill
Actívalo al auditar calidad de interfaz, cumplimiento de accesibilidad web o tiempos de carga en vistas críticas de QA/Staging.

## Checklist técnico obligatorio

### 1. Accesibilidad Web (WCAG 2.2 Nivel AA)
- **Imágenes y medios:** Todo `<img>` informativo debe tener atributo `alt` descriptivo.
- **Formularios:** Todo `<input>`, `<select>` y `<textarea>` debe tener `<label for="...">` asociado, `aria-label` o `aria-labelledby`.
- **Semántica y estructura:** Jerarquía lógica de encabezados (`<h1>` único seguido de `<h2>`, `<h3>`), botones reales `<button>` en lugar de `<div>` con `onclick`.
- **Teclado y foco:** Navegación completa con `Tab` y foco visible sin trampas de teclado.

### 2. Core Web Vitals y Métricas de Carga
- **TTFB (Time to First Byte):** Objetivo `< 800 ms`.
- **FCP (First Contentful Paint):** Objetivo `< 1.8 s`.
- **LCP (Largest Contentful Paint):** Objetivo `< 2.5 s`.
- **CLS (Cumulative Layout Shift):** Objetivo `< 0.1`.
- **Peso y errores de recursos:** Identificar assets pesados (`> 1 MB`) o recursos bloqueantes que fallen en red.
