# Registro Institucional de Patrones Flaky y Cuarentena

Este archivo actúa como la memoria de estabilidad de las suites automatizadas. Antes de marcar un fallo como "bug del producto" o "error puntual de red", contrasta el síntoma contra este catálogo.

---

## Taxonomía estándar de causas Flaky

| Código   | Categoría                                     | Síntoma típico                                                                                        | Solución definitiva (prohibido usar `sleep`)                                                          |
| :------- | :-------------------------------------------- | :---------------------------------------------------------------------------------------------------- | :---------------------------------------------------------------------------------------------------- |
| `FLK-01` | **Condición de carrera en DOM/Hidratación**   | El elemento existe en el DOM pero aún no tiene listeners activos (clic sin efecto en React/Vue/Next). | Esperar estado interactivo real (`toBeEnabled()`, atributo de hidratación o respuesta de red previa). |
| `FLK-02` | **Animación / Transición CSS**                | `ElementClickInterceptedException` o coordenadas desplazadas durante modales/drawers.                 | Esperar fin de transición o estabilidad de bounding box antes de interactuar.                         |
| `FLK-03` | **Dependencia de red / Latencia variable**    | Timeout intermitente esperando un spinner o cambio de vista tras `POST`/`PUT`.                        | Sincronizar explícitamente con `waitForResponse` / predicado de red sobre el endpoint específico.     |
| `FLK-04` | **Contaminación de datos entre tests**        | Pasa ejecutado solo (`pytest test_x.py`), falla en paralelo (`-n auto` / `fullyParallel`).            | Aislar datos por test usando identificadores únicos (`uuid4` / timestamp) y limpieza en _teardown_.   |
| `FLK-05` | **Orden de ejecución / Estado global**        | Falla según el orden en que corren los archivos (cookies, `localStorage`, caché compartida).          | Reiniciar contexto de navegador/sesión por test o usar `storageState` inmutable de solo lectura.      |
| `FLK-06` | **Tiempo, zona horaria o fechas borde**       | Falla cerca de medianoche, cambio de mes o en CI (UTC) vs. local (`America/Santiago`).                | Inyectar reloj determinista (`page.clock` / `freezegun`) o normalizar aserciones a UTC.               |
| `FLK-07` | **Selector acoplado a texto/estilo dinámico** | Falla por cambios menores de copy, i18n o clases autogeneradas (`css-1a2b3c`).                        | Migrar a `data-testid` o roles ARIA semánticos (`getByRole`).                                         |

---

## Protocolo Enterprise de Cuarentena

1. **Detección:** Todo test que falle y pase al reintentar en CI entra en observación.
2. **Clasificación:** Se etiqueta con `@pytest.mark.flaky` (Python) o `test.fixme` / tag `@quarantine` (Playwright) con enlace al ticket de deuda técnica.
3. **SLA de reparación:** Un test en cuarentena **no bloquea despliegues**, pero debe corregirse o eliminarse en un máximo de **5 días hábiles**; nunca se ignora indefinidamente.

---

## Bitácora de incidentes registrados

> Agregar nuevas entradas al final siguiendo este formato cuando se resuelva un fallo intermitente en un proyecto.

### `[FLK-EJEMPLO-001]` Timeout intermitente en listado tras guardar registro

- **Fecha:** 2026-12-14
- **Stack / Suite:** E2E Web (`tests/e2e/orders/`)
- **Código taxonomía:** `FLK-03`
- **Síntoma:** El test validaba la tabla inmediatamente después de hacer clic en "Guardar", antes de que respondiera `POST /api/v1/orders`.
- **Causa raíz:** La UI mostraba estado optimista parcial mientras el backend aún procesaba la transacción.
- **Resolución aplicada:** Se sincronizó la acción de guardado con la espera explícita de `POST /api/v1/orders` con status `201` antes de afirmar sobre la tabla.
