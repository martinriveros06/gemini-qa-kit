# Estándares de Reportabilidad Senior QA

## 1. Regla de Entrega en Disco vs. Terminal (Cero Ruido en Consola)

Cuando ejecutes comandos de análisis, diseño o auditoría (`/qa:casos`, `/qa:bug`, `/qa:triage`, `/qa:test-plan`, `/qa:regresion`, `/qa:security-check`, `/qa:auditar-red`):

1. **Guarda siempre el entregable completo en disco** usando `WriteFile` dentro de la carpeta `reports/` del workspace activo, con nombre descriptivo y marca de tiempo:
   - `reports/qa-casos-YYYYMMDD-HHMM.md`
   - `reports/qa-bug-YYYYMMDD-HHMM.md`
   - `reports/qa-triage-YYYYMMDD-HHMM.md`
   - `reports/qa-test-plan-YYYYMMDD-HHMM.md`
   - `reports/qa-regresion-YYYYMMDD-HHMM.md`
   - `reports/qa-security-YYYYMMDD-HHMM.md`
   - `reports/qa-auditoria-red-YYYYMMDD-HHMM.md`
2. **Prohibido imprimir el reporte completo en la terminal.** En pantalla entrega únicamente un **Resumen Ejecutivo Senior QA** (máximo 10 líneas) con:
   - **Veredicto / Estado general** (1 línea clara de impacto o readiness).
   - **Métricas clave** (total de casos/hallazgos y desglose por severidad/prioridad `P0`, `P1`, `P2`).
   - **Riesgos o bloqueantes principales** (máximo 3 puntos concretos).
   - **Entregables generados:** rutas exactas del archivo `.md` y del reporte ejecutivo `.html` compilado automáticamente.

## 2. Estructura Obligatoria de Todo Reporte Senior QA

Todo archivo guardado en `reports/` debe seguir esta arquitectura ejecutiva:

1. **Encabezado de Control:** Título técnico, Fecha, Ambiente evaluado, Alcance y Estado/Veredicto.
2. **Resumen Ejecutivo e Impacto de Negocio:** Síntesis orientada a Ingeniería y Producto (qué funciona, qué bloquea salida a producción y nivel de riesgo).
3. **Tablero de Métricas:** Tabla compacta con conteos por severidad, prioridad o estado.
4. **Detalle Técnico / Matriz / Hallazgos:** Tablas estructuradas, evidencia sanitizada (`[REDACTED]` en credenciales) y trazabilidad exacta.
5. **Criterios de Salida y Próximos Pasos:** Acciones concretas asignables a Desarrollo, QA o DevOps.

## 3. Regla de Integridad de Evidencia

- Nunca inventes versiones de build, navegadores, usuarios, payloads ni cuerpos de respuesta HTTP que no estén presentes en la evidencia del workspace o en la salida real de MCP.
- Cualquier metadato ausente debe declararse explícitamente como `Pendiente de confirmar`.
