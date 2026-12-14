# Estándares de Pruebas de API

## Validaciones obligatorias por endpoint

1. **Código de estado HTTP exacto** (`200`, `201`, `204`, `400`, `401`, `403`, `404`, `409`, `422`).
2. **Contrato y tipos de datos:** valida estructura JSON, campos obligatorios, tipos (`string`, `int`, `bool`, `array`) y ausencia de campos inesperados o sensibles (ej. `password`, `hash`, stacktraces internos).
3. **Headers relevantes:** `Content-Type`, cabeceras de paginación, correlación (`X-Request-Id`) o caché cuando aplique.
4. **Tiempo de respuesta:** define un umbral razonable para detectar degradaciones graves.

## Cobertura mínima por recurso

- **Autenticación y autorización:** sin token (`401`), token expirado/inválido (`401`), rol sin permiso (`403`) y acceso a recursos de otro usuario (prueba IDOR).
- **Validación de entrada:** campos requeridos faltantes, tipos erróneos, strings vacíos, longitudes límite y caracteres especiales (`400` / `422`).
- **Estado del recurso:** recurso inexistente (`404`), creación duplicada (`409`), actualización parcial vs. completa e idempotencia en `PUT`/`DELETE`.
- **Listados y filtros:** lista vacía, paginación fuera de rango (`page=0`, `page=99999`), ordenamiento y filtros combinados.

## Independencia y datos de prueba

- Cada prueba debe crear sus propios datos en _setup_ (o usar sufijos únicos como UUID/timestamp) y limpiarlos en _teardown_.
- Nunca dependas de IDs estáticos (`id=1`) que puedan cambiar o desaparecer en QA.
- En Python prioriza `pytest` + `requests` o `httpx` + validación de esquemas (`pydantic` o `jsonschema`). En TypeScript prioriza `APIRequestContext` de Playwright.
