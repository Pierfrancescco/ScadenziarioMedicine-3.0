"""Gestione connessione SQLite (Peewee) e backup sicuro del database."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from peewee import SqliteDatabase

db = SqliteDatabase(None)


def init_database(db_path: Path | str) -> SqliteDatabase:
    """Inizializza il database SQLite, attiva le foreign key e crea le tabelle."""
    from core.visite_services import DEFAULT_SPECIALITA
    from storage.models import (
        Analisi,
        AppSetting,
        Esame,
        Farmaco,
        Ricetta,
        Specialita,
        Tipologia,
        Titolare,
        Visita,
        Zona,
    )

    path_str = str(db_path)
    if path_str != ":memory:":
        Path(path_str).parent.mkdir(parents=True, exist_ok=True)

    if not db.is_closed():
        db.close()

    db.init(
        path_str,
        pragmas={
            "journal_mode": "wal" if path_str != ":memory:" else "memory",
            "foreign_keys": 1,
        },
    )
    db.connect(reuse_if_open=True)
    db.create_tables(
        [Titolare, Tipologia, Farmaco, Ricetta, AppSetting, Esame, Zona, Analisi, Specialita, Visita],
        safe=True,
    )
    _ensure_schema_migrations()
    if Specialita.select().count() == 0:
        with db.atomic():
            for nome in DEFAULT_SPECIALITA:
                Specialita.get_or_create(nome=nome)
    return db


def _ensure_schema_migrations() -> None:
    """Aggiunge colonne introdotte dopo la creazione iniziale senza perdere dati."""
    titolari_cols = {row[1] for row in db.execute_sql("PRAGMA table_info(titolari);").fetchall()}
    if "cartella_pdf" not in titolari_cols:
        db.execute_sql("ALTER TABLE titolari ADD COLUMN cartella_pdf VARCHAR(512) NOT NULL DEFAULT '';")
    if "cartella_analisi_pdf" not in titolari_cols:
        db.execute_sql("ALTER TABLE titolari ADD COLUMN cartella_analisi_pdf VARCHAR(512) NOT NULL DEFAULT '';")
    if "cartella_visite_pdf" not in titolari_cols:
        db.execute_sql("ALTER TABLE titolari ADD COLUMN cartella_visite_pdf VARCHAR(512) NOT NULL DEFAULT '';")

    ricette_cols = {row[1] for row in db.execute_sql("PRAGMA table_info(ricette);").fetchall()}
    if "ultima_notifica_inviata" not in ricette_cols:
        db.execute_sql("ALTER TABLE ricette ADD COLUMN ultima_notifica_inviata DATE;")

    analisi_cols = {row[1] for row in db.execute_sql("PRAGMA table_info(analisi);").fetchall()}
    if "annullata" not in analisi_cols:
        db.execute_sql("ALTER TABLE analisi ADD COLUMN annullata INTEGER NOT NULL DEFAULT 0;")
    if "notifiche_inviate" not in analisi_cols:
        db.execute_sql("ALTER TABLE analisi ADD COLUMN notifiche_inviate VARCHAR(255) NOT NULL DEFAULT '';")


def backup_database(db_path: Path, backup_dir: Path) -> Path | None:
    """Crea una copia di backup consistente (WAL-safe) del file SQLite tramite SQLite Backup API."""
    if not db_path.is_file():
        return None
    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = backup_dir / f"{db_path.stem}_{timestamp}{db_path.suffix}"
    src_conn = sqlite3.connect(str(db_path))
    try:
        dst_conn = sqlite3.connect(str(dest))
        try:
            src_conn.backup(dst_conn)
        finally:
            dst_conn.close()
    finally:
        src_conn.close()
    return dest
