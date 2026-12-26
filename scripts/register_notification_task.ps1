param(
    [string]$TaskName = "ScadenziarioSaluteNotifiche",
    [string]$Time = "08:30"
)

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$PythonExe = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$ScriptPath = Join-Path $ProjectRoot "notify_expirations.py"

if (-not (Test-Path $PythonExe)) {
    Write-Error "Python venv non trovato: $PythonExe"
    exit 1
}

$Action = New-ScheduledTaskAction -Execute $PythonExe -Argument "`"$ScriptPath`"" -WorkingDirectory $ProjectRoot
$Trigger = New-ScheduledTaskTrigger -Daily -At $Time
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries

Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Description "Controllo giornaliero scadenze ricette Scadenziario Salute" -Force | Out-Null
Write-Host "Attivita '$TaskName' registrata ogni giorno alle $Time (StartWhenAvailable attivo)."
