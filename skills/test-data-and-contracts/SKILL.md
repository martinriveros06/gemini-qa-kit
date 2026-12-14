---
name: test-data-and-contracts
description: Generación de fábricas de datos sintéticos deterministas (incluyendo RUT chileno Módulo 11, valores límite y payloads negativos) y pruebas de contrato OpenAPI/Swagger.
---

# Skill: Datos Sintéticos Deterministas y Contratos API

## Cuándo aplicar este skill
Actívalo al crear datasets de prueba reproducibles, generadores de datos locales o validadores estrictos de esquema JSON / OpenAPI.

## Patrones obligatorios

### 1. Datos Sintéticos Deterministas (Cero datos reales de producción)
- Usa siempre semillas fijas (`Faker.seed(42)` o generadores deterministas) para que todo fallo sea 100% reproducible.
- **Formato RUT Chileno (Módulo 11):** Incluye funciones puras que generen RUTs válidos con dígito verificador exacto (`0-9` o `K`), RUTs con formato con/sin puntos (`12.345.678-5` vs `12345678-5`) y RUTs con dígito verificador inválido para casos negativos.
- **Batería estándar de bordes:** Strings vacíos, espacios en blanco, longitud `min-1` / `min` / `max` / `max+1`, caracteres Unicode (`ñ`, tildes, emojis), fechas límite (`2024-02-29`, zona horaria UTC vs local) y payloads de seguridad inocuos (`' OR '1'='1`, `<script>alert(1)</script>`).

### 2. Pruebas de Contrato API (OpenAPI / JSON Schema)
- Valida tanto el código de estado HTTP como la estructura completa del JSON:
  - Tipos de datos estrictos (`int`, `str`, `bool`, `list`, `null`).
  - Campos obligatorios presentes (`required`).
  - Ausencia de fuga de campos internos sensibles (`password_hash`, `internal_secret`).
- En Python usa `pydantic` o `jsonschema` junto con `pytest`; en TypeScript usa `zod` o validación nativa en `@playwright/test`.
