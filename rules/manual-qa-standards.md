# Estándares de QA Manual

## Diseño de casos de prueba

- Cubre siempre estas 5 categorías mínimas por funcionalidad:
  1. **Camino feliz:** flujo principal con datos válidos.
  2. **Casos negativos:** campos vacíos, formatos inválidos, acciones no permitidas.
  3. **Valores límite (Boundary):** mínimo, mínimo - 1, máximo, máximo + 1, cero y nulos.
  4. **Permisos y sesiones:** rol autorizado, rol sin permisos, sesión expirada o usuario anónimo.
  5. **Resiliencia de UI/flujo:** doble clic en envío, recarga de página (F5), botón atrás y corte de red.
- Cada caso debe validar **un objetivo claro** (evitar mega-casos que prueban 10 cosas juntas).

## Redacción de pasos

- Usa verbos de acción concretos en imperativo o infinitivo (_Hacer clic en "Guardar"_, _Ingresar `test@correo.cl` en el campo Correo_).
- Un paso = una acción.
- Incluye datos de prueba explícitos; evita frases vagas como _"ingresar datos inválidos"_ sin dar el ejemplo exacto.
- El **Resultado esperado** debe ser observable y verificable (mensaje exacto, redirección, cambio de estado, código HTTP o registro en BD).

## Clasificación de bugs (Severidad vs. Prioridad)

- **Severidad (impacto técnico/negocio):**
  - **Crítica:** bloquea flujo principal, caída del sistema, pérdida/corrupción de datos o fallo de seguridad grave. Sin _workaround_.
  - **Alta:** funcionalidad principal rota o incorrecta, pero existe _workaround_ temporal o afecta a un segmento relevante.
  - **Media:** fallo funcional secundario o validación incorrecta que no impide completar el objetivo.
  - **Baja:** problema estético, texto mal alineado, error tipográfico o detalle menor de UX.
- **Prioridad (urgencia de corrección):** `P0` (inmediata / hotfix), `P1` (sprint actual), `P2` (próximo sprint), `P3` (backlog).

## Evidencia y privacidad

- Adjunta siempre captura de pantalla, video corto o extracto de consola/Network.
- Enmascara o reemplaza cualquier dato real de clientes, contraseñas, tokens o RUT/documentos antes de guardar evidencia.
