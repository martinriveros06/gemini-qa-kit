---
name: bug-reporting
description: Redacción forense de reportes de defectos (bugs) a partir de capturas, logs, HAR o notas rápidas, con sanitización de secretos, matriz de severidad/prioridad y aislamiento de pasos mínimos reproducibles.
---

# Skill: Reporte Forense de Defectos (Enterprise Bug Reporting)

## Cuándo aplicar este skill

Actívalo cuando se detecte un defecto en pruebas manuales o automatizadas, cuando el usuario comparta logs/capturas de error o cuando se necesite redactar un ticket listo para Jira, Azure DevOps o GitHub Issues.

## Estándar de calidad del reporte

### 1. Título accionable (Fórmula obligatoria)

Usa el formato:
`[MÓDULO/PANTALLA] <Acción o condición> provoca <síntoma concreto>`

- **Mal ejemplo:** `Error en el login`
- **Buen ejemplo:** `[AUTH] Iniciar sesión con contraseña válida tras expiración de sesión devuelve HTTP 500 y deja pantalla en blanco`

### 2. Reducción al Camino Mínimo Reproducible (Minimal Repro)

- Elimina clics irrelevantes previos que no afectan la reproducción.
- Asegura que cualquier desarrollador pueda reproducir el fallo en menos de 2 minutos siguiendo los pasos de forma literal.
- Indica siempre la **tasa de reproducción** (`3/3 intentos`, `2/5 intentos`) para alertar de inmediato si hay componente intermitente.

### 3. Separación estricta: Hechos vs. Hipótesis

- En **Resultado actual**, describe únicamente evidencia verificable (código HTTP, mensaje exacto en pantalla, excepción en consola).
- En **Análisis preliminar**, señala qué capa parece originar el problema (Frontend, API, BD, caché, datos) dejando claro que es una hipótesis basada en la evidencia disponible.
- Nunca inventes datos faltantes (build, navegador, ambiente): márcalos como `Pendiente de confirmar`.

### 4. Sanitización obligatoria (Cero fugas)

Antes de emitir el reporte, reemplaza por `[REDACTED]` cualquier:

- Token `Bearer`, cookie de sesión, API key o secreto en headers/URLs.
- Contraseña real o credenciales de entorno.
- Datos personales reales de clientes (RUT/DNI, correos productivos, teléfonos, números de tarjeta).

### 5. Formato de salida

Respeta estrictamente las secciones de `templates/bug-report.md` y la clasificación de severidad/prioridad definida en `rules/manual-qa-standards.md`.
