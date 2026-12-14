# Lecciones Aprendidas y Prevención de Fuga de Defectos (Defect Escape Log)

Bitácora de ingeniería QA para convertir incidentes, bugs escapados y hallazgos de auditoría en reglas preventivas permanentes.

---

## Protocolo de Análisis de Causa Raíz (RCA — 5 Porqués)

Cada vez que un defecto llegue a Staging/Producción o se detecte tarde en el ciclo, documenta:

1. **Qué falló** (síntoma técnico y de negocio).
2. **Por qué ocurrió en el código** (causa raíz de ingeniería).
3. **Por qué no lo detectó QA antes** (brecha de cobertura, datos de prueba irreales, falta de validación de contrato o entorno desalineado).
4. **Barrera preventiva implementada** (nuevo caso en regresión, validación de esquema, regla en `rules/` o _hook_ determinista).

---

## Registro de aprendizajes

> Mantener actualizado por proyecto o módulo crítico.

### `[RCA-EJEMPLO-001]` Diferencia de permisos entre rol Administrador y Operador en endpoints PATCH

- **Fecha:** 2026-12-14
- **Módulo:** Gestión de Usuarios / API
- **Brecha detectada:** Se probó el flujo completo de edición con usuario Administrador y solo el listado con usuario Operador, asumiendo que el backend bloqueaba `PATCH` por herencia.
- **Acción preventiva:** Toda matriz de pruebas de API o UI con múltiples roles debe incluir una **tabla cruzada de permisos (Matriz RBAC: Acción × Rol)** verificando explícitamente respuestas `403 Forbidden`.
