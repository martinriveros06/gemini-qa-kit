# Guía de Instalación y Operación en Windows (PowerShell + VS Code)

## Prerrequisitos

- **Python 3.11+** en `PATH` (`python --version`)
- **Node.js 20+** y `npx` (`node -v`)
- **Gemini CLI** instalado globalmente:

```powershell
npm install -g @google/gemini-cli
```

- **Opcionales recomendados para QA en Python:**

```powershell
pip install pytest ruff httpx selenium pydantic
```

---

## Instalación paso a paso

Abre una terminal PowerShell en la raíz del proyecto (`C:\gemini-qa-kit`):

### 1. Simular instalación (sin modificar nada)

```powershell
.\scripts\install.ps1 -DryRun
```

### 2. Instalar y enlazar la extensión en Gemini CLI

```powershell
.\scripts\install.ps1
```

Este script ejecuta automáticamente:

1. `python scripts/doctor.py` para verificar integridad de JSON, TOML, _skills_ y _hooks_.
2. Crea `.env` desde `.env.example` si aún no existe.
3. Ejecuta `gemini extensions link .` para registrar el kit en modo desarrollo local (cualquier cambio que hagas en el repo se refleja de inmediato).

---

## Configuración obligatoria de seguridad (`.env`)

Edita tu archivo `.env` local (nunca lo subas a Git) y agrega los dominios reales de producción de tu empresa o clientes en `QA_FORBIDDEN_DOMAINS`:

```dotenv
QA_ENV=qa
QA_BASE_URL=[https://qa.tu-empresa.cl](https://qa.tu-empresa.cl)
QA_FORBIDDEN_DOMAINS=prod.,production,mi-empresa.cl,api.mi-empresa.cl
```

El hook `hooks/block_prod.py` leerá esa lista automáticamente y bloqueará cualquier comando o script que apunte a esos dominios.

---

## Activar servidores MCP (opcional)

Para darle acceso a Gemini al navegador real, GitHub o Jira:

1. Abre `mcp/mcp-templates.json`.
2. Copia únicamente los bloques que vayas a utilizar dentro de `mcpServers` en `%USERPROFILE%\.gemini\settings.json`.
3. Mantén `"trust": false` para aprobar explícitamente cada acción externa sensible.

---

## Verificación y diagnóstico

Cada vez que agregues comandos, reglas o _hooks_, valida todo con:

```powershell
python scripts/doctor.py
python -m unittest discover -s tests -v
```

### Desactivar ejecución automática de tests al editar (si lo necesitas temporalmente)

```powershell
$env:QA_AUTO_RUN_TESTS = "false"
```

### Solución rápida si PowerShell bloquea `install.ps1`

Si Windows muestra un error de política de ejecución (_ExecutionPolicy_), ejecuta el instalador solo para esa sesión con:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1
```
