---
name: security-qa
description: Auditoría práctica de seguridad funcional para QA basada en OWASP Top 10 (control de acceso IDOR/BOLA, RBAC, sesiones, validación de entradas, exposición de datos sensibles y condiciones de carrera en lógica de negocio).
---

# Skill: Seguridad Funcional para QA (Defensive Security Testing)

## Cuándo aplicar este skill

Actívalo cuando audites nuevas funcionalidades críticas (autenticación, pagos, roles, carga de archivos, APIs multi-usuario) o cuando el usuario invoque `/qa:security-check`.

## Regla de autorización obligatoria

- Ejecuta y diseña pruebas **exclusivamente** para entornos locales, QA o Staging debidamente autorizados.
- Prohibido generar payloads destructivos, pruebas de denegación de servicio (DoS) o ataques contra producción.

## Matriz OWASP práctica para QA

| Vector                                     | Qué probar concretamente                                                                                                                                             | Resultado seguro esperado                                                                                                    |
| :----------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :--------------------------------------------------------------------------------------------------------------------------- |
| **IDOR / BOLA (A01)**                      | Usuario A solicita `GET/PUT/DELETE /api/orders/{id_de_usuario_B}` modificando el ID en URL, query o body.                                                            | HTTP `403 Forbidden` o `404 Not Found` sin exponer metadatos del recurso ajeno.                                              |
| **Escalada vertical / RBAC (A01)**         | Usuario estándar invoca endpoints administrativos o envía `"role": "admin"` en un `PATCH /profile` (_Mass Assignment_).                                              | HTTP `403` o campo ignorado de forma estricta en servidor; nunca cambia el rol.                                              |
| **Autenticación y sesiones (A07)**         | Reusar token tras _logout_, manipular payload JWT, enviar token expirado, probar límite de intentos fallidos en login.                                               | Token rechazado con `401`, cookies con flags `HttpOnly`, `Secure` y `SameSite`, bloqueo/rate-limit activo.                   |
| **Inyección y XSS (A03)**                  | Ingresar cadenas de prueba benignas (`' OR '1'='1`, `<script>alert(1)</script>`, `"><img src=x>`) en formularios, buscadores y parámetros JSON.                      | Entrada rechazada o escapada correctamente; nunca se ejecuta código en el navegador ni aparecen errores SQL en la respuesta. |
| **Carga de archivos (A04/A05)**            | Subir archivo con doble extensión (`foto.php.jpg`), MIME falsificado, tamaño excedido o nombre con _path traversal_ (`../../test.txt`).                              | Validación server-side por contenido/firma, límite de tamaño aplicado y renombrado seguro en servidor.                       |
| **Fuga de datos sensibles (A02)**          | Revisar respuestas JSON, headers, consola del navegador, URLs y `localStorage`.                                                                                      | Cero contraseñas, hashes, tokens internos, secretos o stacktraces expuestos al cliente.                                      |
| **Lógica de negocio y concurrencia (A04)** | Enviar cantidades o montos negativos (`-100`), saltarse pasos de un flujo multi-paso o disparar 2 peticiones simultáneas para canjear el mismo cupón de un solo uso. | Servidor rechaza valores fuera de dominio y aplica bloqueo transaccional/idempotencia (solo 1 canje exitoso).                |

## Criterio de severidad en hallazgos de seguridad

- Toda fuga de datos entre usuarios (IDOR), bypass de autenticación o ejecución de script almacenado (Stored XSS) se clasifica automáticamente como **Severidad Crítica / Prioridad P0**.
