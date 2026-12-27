"""Gestione della lista farmaci sospesi/dismessi in csv/farmaci-ignore.csv."""

from __future__ import annotations

import csv
from pathlib import Path


def load_ignored_farmaci(csv_path: Path) -> set[str]:
    """Restituisce i nomi (in maiuscolo) dei farmaci presenti in farmaci-ignore.csv."""
    if not csv_path.is_file():
        return set()
    raw = csv_path.read_text(encoding="utf-8-sig", errors="replace")
    lines = [ln for ln in raw.splitlines() if ln.strip()]
    if not lines:
        return set()

    rows = list(csv.reader(lines, delimiter=","))
    start_idx = 1 if rows and rows[0] and rows[0][0].strip().lower() == "nome" else 0
    return {r[0].strip().upper() for r in rows[start_idx:] if r and r[0].strip()}


def save_ignored_farmaci(csv_path: Path, names: set[str]) -> None:
    """Salva l'elenco ordinato dei farmaci ignorati su CSV con intestazione 'nome'."""
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    sorted_names = sorted({n.strip().upper() for n in names if n.strip()})
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter=",")
        writer.writerow(["nome"])
        for name in sorted_names:
            writer.writerow([name])


def toggle_ignored_farmaco(csv_path: Path, nome: str) -> bool:
    """Aggiunge o rimuove un farmaco da farmaci-ignore.csv. Ritorna True se ora è sospeso."""
    key = nome.strip().upper()
    if not key:
        raise ValueError("Nome farmaco non valido.")
    current = load_ignored_farmaci(csv_path)
    if key in current:
        current.remove(key)
        is_ignored = False
    else:
        current.add(key)
        is_ignored = True
    save_ignored_farmaci(csv_path, current)
    return is_ignored
