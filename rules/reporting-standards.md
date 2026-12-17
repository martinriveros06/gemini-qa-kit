# Estándares de Reportabilidad Senior QA

## 1. Regla de Entrega en Disco vs. Terminal (Cero Ruido en Consola)

Cuando ejecutes comandos de análisis, diseño o auditoría (`/qa:casos`, `/qa:bug`, `/qa:triage`, `/qa:test-plan`, `/qa:regresion`, `/qa:security-check`, `/qa:auditar-red`, `/qa:a11y-perf`, `/qa:diff-review`):

1. **Guarda siempre el entregable completo únicamente en Markdown (`.md`)** usando `WriteFile` dentro de la carpeta `reports/` del workspace activo, con nombre descriptivo y marca de tiempo:
   - `reports/qa-casos-YYYYMMDD-HHMM.md`
   - `reports/qa-bug-YYYYMMDD-HHMM.md`
   - `reports/qa-triage-YYYYMMDD-HHMM.md`
   - `reports/qa-test-plan-YYYYMMDD-HHMM.md`
   - `reports/qa-regresion-YYYYMMDD-HHMM.md`
   - `reports/qa-security-check-YYYYMMDD-HHMM.md`
   - `reports/qa-auditoria-red-YYYYMMDD-HHMM.md`
   - `reports/qa-a11y-perf-YYYYMMDD-HHMM.md`
2. **Prohibido crear archivos `.html` manualmente con `WriteFile`:** El sistema compila automáticamente el reporte ejecutivo oficial `.html` a partir del archivo `.md` guardado en `reports/`. Crear un `.html` aparte genera duplicados inconsistentes.
3. **Prohibido imprimir el reporte completo en la terminal.** En pantalla entrega únicamente un **Resumen Ejecutivo Senior QA** (máximo 10 líneas) con:
   - **Veredicto / Estado general** (1 línea clara de impacto o readiness).
   - **Métricas clave** (total de casos/hallazgos y desglose por severidad/prioridad `P0`, `P1`, `P2`).
   - **Riesgos o bloqueantes principales** (máximo 3 puntos concretos).
   - **Entregables generados:** rutas exactas del archivo `.md` y del reporte ejecutivo `.html` compilado automáticamente.

## 2. Estructura Obligatoria y Presupuesto de Extensión

Todo archivo guardado en `reports/` debe completarse íntegramente de principio a fin sin truncarse:

1. **Encabezado de Control:** Título técnico, Fecha, Ambiente evaluado, Alcance y Estado/Veredicto.
2. **Resumen Ejecutivo e Impacto de Negocio:** Síntesis de 3–5 líneas orientada a Ingeniería y Producto.
3. **Tablero de Métricas:** Tabla compacta con conteos por severidad, prioridad o estado.
4. **Detalle Técnico / Matriz / Hallazgos:** Tablas con celdas concisas (máximo 12–15 filas por matriz; pasos resumidos en 1–2 líneas por celda para evitar truncamiento del archivo).
5. **Escenarios BDD (Gherkin) o Criterios de Salida:** Cierra siempre todos los bloques ` ```gherkin ` y finaliza con las acciones concretas asignables a Desarrollo y QA.

## 3. Regla de Integridad de Evidencia

- Nunca inventes versiones de build, navegadores, usuarios, payloads ni cuerpos de respuesta HTTP que no estén presentes en la evidencia del workspace o en la salida real de MCP.
- Cualquier metadato ausente debe declararse explícitamente como `Pendiente de confirmar`.
