---
name: load-testing
description: Diseño e implementación de pruebas de carga, estrés y picos de concurrencia con k6 (JavaScript) o Locust (Python) con umbrales SLA y protección contra entornos productivos.
---

# Skill: Pruebas de Carga y Rendimiento Backend (k6 / Locust)

## Cuándo aplicar este skill
Actívalo al crear pruebas de rendimiento, concurrencia de usuarios virtuales (VUs), estrés o resistencia sobre APIs y flujos web en QA/Staging.

## Estándares obligatorios
1. **Protección de entorno:** Nunca apuntes scripts de carga a dominios de producción; parametriza siempre `BASE_URL` desde variables de entorno con valor por defecto local o de staging.
2. **Perfiles de carga realistas:**
   - **Smoke Test:** 1–3 VUs durante 30s para validar que el script no tiene errores funcionales.
   - **Load Test:** Ramp-up gradual hasta la carga esperada, meseta estable y ramp-down controlado, incluyendo `sleep()` realista entre peticiones de un mismo usuario virtual (think-time).
   - **Stress / Spike Test:** Escalado progresivo hasta detectar el punto de degradación o saturación.
3. **Umbrales SLA explícitos (Thresholds):**
   - Tasa de fallos HTTP (`http_req_failed`) `< 1%`.
   - Percentil 95 (`p(95)`) y percentil 99 (`p(99)`) acordes al endpoint (ej. `p(95) < 500ms` en lecturas, `< 1000ms` en escrituras).
