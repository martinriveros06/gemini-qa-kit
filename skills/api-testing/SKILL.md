---
name: api-testing
description: Diseño y automatización de pruebas de API REST/GraphQL (validación de contratos JSON, códigos HTTP, casos negativos, RBAC/IDOR, idempotencia y aislamiento de datos) en Python (pytest/httpx) y TypeScript (Playwright APIRequestContext).
---

# Skill: Ingeniería de Pruebas de API y Contratos

## Cuándo aplicar este skill

Actívalo para diseñar o automatizar pruebas sobre endpoints REST/GraphQL, analizar especificaciones OpenAPI/Swagger, validar respuestas JSON o construir suites de regresión rápidas en la capa de servicios.

## Capas obligatorias de verificación por endpoint

### 1. Contrato estricto (Schema & Types)

- No te limites a verificar `assert response.status_code == 200`.
- Valida el esquema completo con `pydantic` (Python) o tipos/aserciones estructurales (TypeScript): campos obligatorios, tipos exactos, formatos (`ISO-8601`, `UUID`, `email`) y reglas de nulabilidad.
- Verifica explícitamente que **no existan fugas de campos internos** (`password`, `password_hash`, `secret`, `stacktrace`, `sql_error`).

### 2. Matriz mínima de escenarios por operación CRUD

- **POST (Creación):** `201 Created`, recurso persistido (confirmar con `GET`), payload inválido (`400`/`422`), campos faltantes, tipos incorrectos y duplicado (`409 Conflict`).
- **GET (Consulta):** `200 OK`, recurso inexistente (`404`), paginación límite (`page=0`, `limit=0`, `limit=10000`), filtros sin coincidencias (lista vacía `[]`, nunca `500`) y ordenamiento.
- **PUT / PATCH (Actualización):** `200 OK`, actualización parcial sin borrar campos no enviados, conflicto de concurrencia si aplica (`409`/`412`), validación de campos inmutables (ej. `id`, `role`, `created_at`).
- **DELETE (Eliminación):** `200`/`204`, segundo `DELETE` consecutivo (idempotencia controlada o `404`), verificación de que el `GET` posterior ya no expone el recurso.

### 3. Seguridad funcional de API

- **Sin autenticación:** `401 Unauthorized` (y nunca `500` ni datos parciales).
- **Token malformado o expirado:** `401 Unauthorized`.
- **Autorización por rol (RBAC):** rol inferior ejecutando acción administrativa -> `403 Forbidden`.
- **IDOR / BOLA:** usuario A intentando leer, editar o borrar un recurso perteneciente a usuario B -> `403` o `404`.

### 4. Patrón de aislamiento y limpieza

- Usa fixtures/helpers que creen sus propios datos con sufijos únicos (`f"qa-{uuid4().hex[:8]}"`) y ejecuten limpieza automática en `finally` o `yield` (pytest) / `afterEach` (Playwright).
- Lee `QA_BASE_URL` y tokens siempre desde variables de entorno; aplica `rules/api-standards.md`.
