"""Gestione sicura degli allegati PDF con archiviazione e deduplica (1).pdf."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path


def _sha256(file_path: Path) -> str:
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def archive_pdf(raw_path: str, target_dir: Path) -> str:
    """Copia un PDF in ``target_dir`` evitando sovrascritture e restituisce il nome file relativo.

    - Se ``raw_path`` è vuoto, restituisce ``""``.
    - Se il file è già dentro ``target_dir``, restituisce il suo nome senza ricopiarlo.
    - Se esiste un file omonimo con contenuto identico, lo riutilizza; se diverso, genera ``nome (1).pdf``.
    """
    text = raw_path.strip()
    if not text:
        return ""

    target_dir.mkdir(parents=True, exist_ok=True)
    target_resolved = target_dir.resolve()
    source = Path(text)
    if not source.is_absolute():
        candidate = (target_resolved / source).resolve()
        if candidate.parent == target_resolved and candidate.is_file():
            return candidate.name

    if not source.is_file():
        raise ValueError(f"File PDF non trovato: {text}")

    source_resolved = source.resolve()
    if source_resolved.parent == target_resolved:
        return source_resolved.name

    src_hash = _sha256(source_resolved)
    stem = source_resolved.stem
    suffix = source_resolved.suffix or ".pdf"

    counter = 0
    while True:
        candidate_name = f"{stem}{suffix}" if counter == 0 else f"{stem} ({counter}){suffix}"
        dest = target_resolved / candidate_name
        if not dest.exists():
            shutil.copy2(source_resolved, dest)
            return dest.name
        if _sha256(dest) == src_hash:
            return dest.name
        counter += 1
