<#
.SYNOPSIS
    Instala y enlaza gemini-qa-kit como extension local de Gemini CLI en Windows.
.PARAMETER DryRun
    Simula los pasos sin modificar archivos ni ejecutar gemini extensions link.
#>
[CmdletBinding()]
param(
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Resolve-Path (Join-Path $ScriptDir "..")

Write-Host "=== Instalador Gemini QA Kit (Windows) ===" -ForegroundColor Cyan
Write-Host "Ruta del kit: $RepoRoot"

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Error "Python no esta disponible en PATH. Instala Python 3.11+ y vuelve a intentar."
    exit 1
}

Write-Host "`n[1/3] Ejecutando diagnostico (doctor.py)..." -ForegroundColor Yellow
Push-Location $RepoRoot
try {
    & python (Join-Path $RepoRoot "scripts\doctor.py")
    if ($LASTEXITCODE -ne 0) {
        Write-Error "doctor.py reporto errores criticos. Corrigelos antes de instalar."
        exit 1
    }

    Write-Host "`n[2/3] Verificando archivo .env local..." -ForegroundColor Yellow
    $EnvPath = Join-Path $RepoRoot ".env"
    $EnvExample = Join-Path $RepoRoot ".env.example"
    if (-not (Test-Path $EnvPath)) {
        if ($DryRun) {
            Write-Host "[DRY-RUN] Copiaria .env.example -> .env"
        } else {
            Copy-Item $EnvExample $EnvPath
            Write-Host "[OK] Archivo .env creado desde .env.example (revisa QA_BASE_URL y QA_FORBIDDEN_DOMAINS)." -ForegroundColor Green
        }
    } else {
        Write-Host "[OK] Archivo .env ya existe (se conserva sin cambios)." -ForegroundColor Green
    }

    Write-Host "`n[3/3] Enlazando extension en Gemini CLI..." -ForegroundColor Yellow
    $GeminiCmd = Get-Command gemini -ErrorAction SilentlyContinue
    if (-not $GeminiCmd) {
        Write-Warning "No se encontro el comando 'gemini' en PATH."
        Write-Host "Instala Gemini CLI con: npm install -g @google/gemini-cli"
        Write-Host "Luego ejecuta manualmente desde $RepoRoot : gemini extensions link ."
        exit 0
    }

    if ($DryRun) {
        Write-Host "[DRY-RUN] Ejecutaria: gemini extensions link ."
    } else {
        & gemini extensions link .
        if ($LASTEXITCODE -ne 0) {
            Write-Error "Fallo 'gemini extensions link .'. Revisa la salida anterior."
            exit 1
        }
        Write-Host "`n[LISTO] gemini-qa-kit instalado y enlazado correctamente." -ForegroundColor Green
        Write-Host "Abre Gemini CLI y prueba comandos como /qa:casos, /qa:bug o /qa:triage."
    }
} finally {
    Pop-Location
}
