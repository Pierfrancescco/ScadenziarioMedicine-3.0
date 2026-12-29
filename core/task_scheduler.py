"""Controllo e registrazione automatica del task pianificato Windows per le notifiche."""

from __future__ import annotations

import logging
import subprocess
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

DEFAULT_TASK_NAME = "ScadenziarioSaluteNotifiche"
DEFAULT_RUN_TIME = "08:00"
_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def build_notification_command(base_dir: Path) -> tuple[str, str]:
    """Restituisce ``(executable, arguments)`` per il task pianificato in modalità .exe o Python."""
    if getattr(sys, "frozen", False):
        return str(Path(sys.executable).resolve()), "--notify-only"

    pythonw_venv = base_dir / ".venv" / "Scripts" / "pythonw.exe"
    python_venv = base_dir / ".venv" / "Scripts" / "python.exe"
    if pythonw_venv.is_file():
        exe = str(pythonw_venv)
    elif python_venv.is_file():
        exe = str(python_venv)
    else:
        exe = sys.executable

    script_path = base_dir / "notify_expirations.py"
    return exe, f'"{script_path}"'


def is_notification_task_registered(task_name: str = DEFAULT_TASK_NAME) -> bool:
    """Verifica silenziosamente se il task pianificato Windows esiste già."""
    if sys.platform != "win32":
        return False
    try:
        result = subprocess.run(
            ["schtasks", "/Query", "/TN", task_name],
            capture_output=True,
            text=True,
            timeout=10,
            creationflags=_CREATE_NO_WINDOW,
        )
        return result.returncode == 0
    except (OSError, subprocess.SubprocessError) as exc:
        logger.warning("Impossibile verificare il task pianificato '%s': %s", task_name, exc)
        return False


def ensure_notification_task_registered(
    base_dir: Path,
    task_name: str = DEFAULT_TASK_NAME,
    run_time: str = DEFAULT_RUN_TIME,
) -> bool:
    """Registra il task pianificato Windows alle 08:00 se non ancora presente (senza finestra console)."""
    if sys.platform != "win32":
        return False
    if is_notification_task_registered(task_name):
        return True

    exe, arguments = build_notification_command(base_dir)
    ps_exe = exe.replace("'", "''")
    ps_args = arguments.replace("'", "''")
    ps_dir = str(base_dir.resolve()).replace("'", "''")
    ps_name = task_name.replace("'", "''")
    ps_time = run_time.replace("'", "''")

    ps_script = (
        f"$action = New-ScheduledTaskAction -Execute '{ps_exe}' -Argument '{ps_args}' -WorkingDirectory '{ps_dir}'; "
        f"$trigger = New-ScheduledTaskTrigger -Daily -At '{ps_time}'; "
        f"$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries; "
        f"Register-ScheduledTask -TaskName '{ps_name}' -Action $action -Trigger $trigger -Settings $settings "
        f"-Description 'Controllo giornaliero scadenze Scadenziario Salute' -Force | Out-Null"
    )
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_script],
            capture_output=True,
            text=True,
            timeout=20,
            creationflags=_CREATE_NO_WINDOW,
        )
        if result.returncode == 0:
            logger.info("Task pianificato '%s' registrato automaticamente alle %s.", task_name, run_time)
            return True
        logger.warning(
            "Registrazione automatica del task '%s' non riuscita (rc=%s): %s",
            task_name,
            result.returncode,
            (result.stderr or result.stdout).strip(),
        )
        return False
    except (OSError, subprocess.SubprocessError) as exc:
        logger.warning("Errore durante la registrazione automatica del task '%s': %s", task_name, exc)
        return False
