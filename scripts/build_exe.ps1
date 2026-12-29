param(
    [string]$AppName = "ScadenziarioSalute"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$PythonExe = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$IconPath = Join-Path $ProjectRoot "Immagini\Icone\Caduceo.ico"
$EntryPoint = Join-Path $ProjectRoot "main.py"

if (-not (Test-Path $PythonExe)) {
    Write-Error "Ambiente virtuale .venv non trovato: $PythonExe"
    exit 1
}
if (-not (Test-Path $IconPath)) {
    Write-Error "Icona non trovata: $IconPath"
    exit 1
}

Push-Location $ProjectRoot
try {
    & $PythonExe -m PyInstaller `
        --noconfirm `
        --clean `
        --onedir `
        --windowed `
        --name $AppName `
        --icon $IconPath `
        --add-data "ui;ui" `
        --add-data "Immagini;Immagini" `
        $EntryPoint

    $ExePath = Join-Path $ProjectRoot "dist\$AppName\$AppName.exe"
    if (-not (Test-Path $ExePath)) {
        Write-Error "Build terminata ma eseguibile non trovato: $ExePath"
        exit 1
    }
    Write-Host "Eseguibile creato con successo: $ExePath"
} finally {
    Pop-Location
}
