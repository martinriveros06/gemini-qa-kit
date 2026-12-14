# Matriz de Casos de Prueba — <Nombre del Módulo / Historia>

- **Referencia:** `<Ticket / Historia / PR>`
- **Alcance:** `<Qué entra en esta matriz>`
- **Fecha:** `<YYYY-MM-DD>`

## Resumen de casos

| ID     | Título                  | Tipo     | Prioridad | Precondiciones | Pasos resumidos | Datos de prueba   | Resultado esperado          | Automatizable |
| :----- | :---------------------- | :------- | :-------- | :------------- | :-------------- | :---------------- | :-------------------------- | :------------ |
| TC-001 | `<Escenario feliz>`     | Positivo | Alta      | `<Estado>`     | 1. ... 2. ...   | `<Datos>`         | `<Resultado verificable>`   | Sí (E2E/API)  |
| TC-002 | `<Validación de campo>` | Negativo | Alta      | `<Estado>`     | 1. ... 2. ...   | `<Dato inválido>` | `<Mensaje de error exacto>` | Sí (API/Unit) |
| TC-003 | `<Valor límite>`        | Borde    | Media     | `<Estado>`     | 1. ... 2. ...   | `<Máximo + 1>`    | `<Comportamiento esperado>` | Sí            |

## Escenarios en formato Gherkin (BDD)

```gherkin
Feature: <Nombre de funcionalidad la>

  Background:
    Given <precondición común>

  Scenario: <Nombre del escenario principal>
    Given <contexto inicial>
    When <acción del usuario o sistema>
    Then <resultado observable y verificable>
```

## Supuestos y dudas abiertas

- `<Listar cualquier ambigüedad detectada en el requisito>`
