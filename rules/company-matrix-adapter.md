# Adaptador de Matriz de Casos de Prueba Corporativa

## Cuándo aplicar esta regla
Aplícala siempre que:
1. El usuario ejecute `/qa:matriz-empresa`, o
2. El usuario ejecute `/qa:casos` adjuntando una plantilla de empresa (`@ruta/archivo.xlsx`, `.csv`, `.md`) o pidiendo respetar el formato de su empresa, o
3. Exista un archivo `templates/company-matrix.*` en el workspace activo.

## Protocolo obligatorio de adaptación
1. **Inspección exacta del esquema corporativo:**
   - Si la plantilla entregada es `.xlsx`, `.csv` o `.md`, ejecuta `python "${extensionPath}/scripts/export_company_matrix.py" --inspect "<ruta_plantilla>"` (o léela directamente si es `.md`/`.csv`) para extraer:
     - Nombres exactos y orden de todas las columnas.
     - Prefijo y formato de IDs usado por la empresa (ej. `CP-001`, `TC_AUTH_01`, ` Caso 1`).
     - Catálogos o valores permitidos en columnas cerradas (ej. `Tipo de Prueba`, `Prioridad`, `Severidad`, `Estado`, `Automatizable`).
     - Separador usado en CSV (`;` o `,`).
2. **Mapeo fiel sin alterar el estándar de la empresa:**
   - **Prohibido** agregar, eliminar o renombrar columnas de la plantilla corporativa.
   - Si la empresa incluye columnas de ejecución futura (ej. `Resultado Obtenido`, `Estado Ejecución`, `Evidencia`, `Fecha Ejecución`, `Tester`), déjalas en blanco o con el valor inicial de la plantilla (ej. `Pendiente` / `No Ejecutado`), nunca inventes ejecuciones no realizadas.
   - Aplica igualmente cobertura de riesgo (Camino Feliz, Valores Límite BVA, Negativos, Seguridad y Concurrencia) dentro de las filas de esa matriz.
3. **Doble entregable en `reports/`:**
   - Guarda el reporte Markdown completo en `reports/qa-matriz-empresa-YYYYMMDD-HHMM.md` (el hook compilará automáticamente su versión ejecutiva `.html`).
   - Genera también el archivo CSV listo para abrir directamente en Microsoft Excel (`UTF-8-SIG` con `;`) en `reports/qa-matriz-empresa-YYYYMMDD-HHMM.csv` usando `WriteFile` o `export_company_matrix.py`.
   - En la terminal imprime únicamente el **Resumen Ejecutivo** (máximo 10 líneas) con las rutas de los archivos `.md`, `.html` y `.csv` generados.
