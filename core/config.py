"""Gestione della configurazione esterna (JSON + variabili d'ambiente)."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent


def runtime_base_dir() -> Path:
    """Restituisce la cartella operativa: quella dell'.exe se frozen, altrimenti la root del progetto."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return _PROJECT_ROOT


def bundle_dir() -> Path:
    """Restituisce la directory delle risorse integrate da PyInstaller (_MEIPASS) o la root del progetto."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass).resolve()
    return _PROJECT_ROOT


@dataclass(frozen=True)
class AppConfig:
    """Percorsi configurabili dell'applicazione risolti rispetto alla root di progetto."""

    base_dir: Path
    db_path: Path
    csv_dir: Path
    pdf_dir: Path
    backup_dir: Path
    log_dir: Path

    def resource_path(self, *parts: str) -> Path:
        """Risolve una risorsa (es. ui/*.ui, Immagini/*) cercando prima accanto all'.exe, poi nel bundle."""
        local_candidate = self.base_dir.joinpath(*parts)
        if local_candidate.exists():
            return local_candidate
        bundled = bundle_dir().joinpath(*parts)
        if bundled.exists():
            return bundled
        return local_candidate

    def ensure_directories(self) -> None:
        """Crea le cartelle operative mancanti in modo sicuro."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.pdf_dir.mkdir(parents=True, exist_ok=True)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        self.log_dir.mkdir(parents=True, exist_ok=True)


def _resolve_path(base_dir: Path, raw_value: str) -> Path:
    candidate = Path(raw_value)
    return candidate if candidate.is_absolute() else (base_dir / candidate).resolve()


def load_config(config_path: Path | None = None, base_dir: Path | None = None) -> AppConfig:
    """Carica la configurazione da JSON (config.json o config.example.json) e override env."""
    root = (base_dir or runtime_base_dir()).resolve()
    defaults = {
        "db_path": "Sqlite/scadenziario.db",
        "csv_dir": "csv",
        "pdf_dir": "pdf",
        "backup_dir": "backups",
        "log_dir": "logs",
    }

    chosen_file: Path | None = config_path
    if chosen_file is None:
        local_cfg = root / "config.json"
        example_cfg = root / "config.example.json"
        if local_cfg.is_file():
            chosen_file = local_cfg
        elif example_cfg.is_file():
            chosen_file = example_cfg

    if chosen_file is not None and chosen_file.is_file():
        try:
            data = json.loads(chosen_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"File di configurazione non valido ({chosen_file.name}): {exc}") from exc
        if not isinstance(data, dict):
            raise ValueError(f"File di configurazione non valido ({chosen_file.name}): atteso oggetto JSON.")
        for key in defaults:
            if key in data and str(data[key]).strip():
                defaults[key] = str(data[key]).strip()

    env_map = {
        "db_path": "SCADENZIARIO_DB_PATH",
        "csv_dir": "SCADENZIARIO_CSV_DIR",
        "pdf_dir": "SCADENZIARIO_PDF_DIR",
        "backup_dir": "SCADENZIARIO_BACKUP_DIR",
        "log_dir": "SCADENZIARIO_LOG_DIR",
    }
    for key, env_var in env_map.items():
        val = os.getenv(env_var)
        if val and val.strip():
            defaults[key] = val.strip()

    return AppConfig(
        base_dir=root,
        db_path=_resolve_path(root, defaults["db_path"]),
        csv_dir=_resolve_path(root, defaults["csv_dir"]),
        pdf_dir=_resolve_path(root, defaults["pdf_dir"]),
        backup_dir=_resolve_path(root, defaults["backup_dir"]),
        log_dir=_resolve_path(root, defaults["log_dir"]),
    )
