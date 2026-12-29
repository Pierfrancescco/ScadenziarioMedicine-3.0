"""Logica pura per il rilevamento scadenze ricette e composizione notifiche email."""

from __future__ import annotations

import logging
import os
import smtplib
import ssl
from dataclasses import dataclass
from datetime import date, timedelta
from email.message import EmailMessage
from pathlib import Path
from typing import Protocol

from core.config import runtime_base_dir
from core.models import RicettaDTO
from core.services import FarmaciRepository

logger = logging.getLogger(__name__)
MIN_SMTP_PASSWORD_LENGTH = 8


@dataclass(frozen=True)
class SmtpSettings:
    """Parametri SMTP caricati da variabili d'ambiente o file .env."""

    host: str
    port: int
    user: str
    app_password: str
    recipient: str
    days_before: int = 7


def _parse_dotenv(env_path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not env_path.is_file():
        return values
    try:
        raw_text = env_path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        logger.warning("Impossibile leggere il file .env (%s): %s", env_path, exc)
        return values
    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        values[key.strip()] = val.strip().strip('"').strip("'")
    return values


def _safe_int(raw: str, default: int, name: str) -> int:
    try:
        return int(raw)
    except (TypeError, ValueError):
        logger.warning("Valore non numerico per %s=%r nel file .env; uso default %d.", name, raw, default)
        return default


def load_smtp_settings(env_path: Path | None = None) -> SmtpSettings:
    """Carica le impostazioni SMTP da .env (se presente) con precedenza alle env var."""
    file_vars = _parse_dotenv(env_path or (runtime_base_dir() / ".env"))

    def _get(key: str, default: str = "") -> str:
        return os.getenv(key) or file_vars.get(key) or default

    return SmtpSettings(
        host=_get("SMTP_HOST", "smtp.gmail.com"),
        port=_safe_int(_get("SMTP_PORT", "465"), 465, "SMTP_PORT"),
        user=_get("SMTP_USER", ""),
        app_password=_get("SMTP_APP_PASSWORD", ""),
        recipient=_get("NOTIFY_TO", ""),
        days_before=_safe_int(_get("NOTIFY_DAYS_BEFORE", "7"), 7, "NOTIFY_DAYS_BEFORE"),
    )


def save_smtp_credentials(
    env_path: Path,
    user: str,
    app_password: str,
    recipient: str | None = None,
) -> None:
    """Salva o aggiorna le credenziali SMTP nel file locale .env in modo atomico e sicuro."""
    if any(ch in (user or "") for ch in ("\r", "\n")):
        raise ValueError("L'indirizzo email mittente contiene caratteri non validi.")
    if any(ch in (app_password or "") for ch in ("\r", "\n")):
        raise ValueError("La password contiene caratteri non validi.")
    if recipient is not None and any(ch in recipient for ch in ("\r", "\n")):
        raise ValueError("L'indirizzo destinatario contiene caratteri non validi.")

    clean_user = user.strip()
    clean_pwd = "".join(app_password.split())
    if not clean_user or "@" not in clean_user:
        raise ValueError("Inserisci un indirizzo email mittente (SMTP_USER) valido.")
    if not clean_pwd or len(clean_pwd) < MIN_SMTP_PASSWORD_LENGTH:
        raise ValueError(
            f"La password deve contenere almeno {MIN_SMTP_PASSWORD_LENGTH} caratteri."
        )

    existing = _parse_dotenv(env_path)
    existing.setdefault("SMTP_HOST", "smtp.gmail.com")
    existing.setdefault("SMTP_PORT", "465")
    existing.setdefault("NOTIFY_DAYS_BEFORE", "7")
    existing["SMTP_USER"] = clean_user
    existing["SMTP_APP_PASSWORD"] = clean_pwd
    if recipient is not None and recipient.strip():
        existing["NOTIFY_TO"] = recipient.strip()

    lines = [f"{k}={v}" for k, v in existing.items()]
    content = "\n".join(lines) + "\n"
    env_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = env_path.with_name(f"{env_path.name}.tmp")
    tmp_path.write_text(content, encoding="utf-8")
    os.replace(tmp_path, env_path)


def select_due_ricette(
    ricette: list[RicettaDTO],
    today: date,
    days_before: int = 7,
    include_overdue: bool = True,
    ignored_names: set[str] | None = None,
) -> list[RicettaDTO]:
    """Filtra le ricette non ritirate in scadenza entro ``days_before`` giorni e non ancora notificate."""
    horizon = today + timedelta(days=days_before)
    normalized_ignored = {n.strip().upper() for n in (ignored_names or set()) if n.strip()}
    due: list[RicettaDTO] = []
    for item in ricette:
        if item.farmaco.strip().upper() in normalized_ignored:
            continue
        if item.ritirato or item.prossima_ricetta is None:
            continue
        if item.ultima_notifica_inviata is not None:
            continue
        if item.prossima_ricetta > horizon:
            continue
        if not include_overdue and item.prossima_ricetta < today:
            continue
        due.append(item)
    return sorted(due, key=lambda r: (r.prossima_ricetta or date.max, r.titolare, r.farmaco))


def build_notification_email(due_ricette: list[RicettaDTO], today: date) -> tuple[str, str]:
    """Compone oggetto e corpo testuale dell'email riepilogativa delle scadenze."""
    count = len(due_ricette)
    subject = f"[Scadenziario Salute] {count} ricett{'a' if count == 1 else 'e'} in scadenza"
    lines = [
        f"Promemoria Scadenziario Salute ({today.strftime('%d/%m/%Y')}):",
        "",
        "Le seguenti ricette risultano in scadenza entro la soglia configurata e non ancora ritirate:",
        "",
    ]
    for item in due_ricette:
        scadenza = item.prossima_ricetta.strftime("%d/%m/%Y") if item.prossima_ricetta else "-"
        delta = (item.prossima_ricetta - today).days if item.prossima_ricetta else 0
        if delta < 0:
            stato = f"SCADUTA da {-delta} giorni"
        elif delta == 0:
            stato = "SCADE OGGI"
        else:
            stato = f"tra {delta} giorni"
        dose = f" ({item.mg})" if item.mg else ""
        lines.append(
            f"- {item.titolare}: {item.farmaco}{dose} | Conf: {item.confezioni_prescritte} | "
            f"Prossima ricetta: {scadenza} ({stato})"
        )
    lines.extend(["", "Questa email è stata inviata automaticamente da Scadenziario Salute."])
    return subject, "\n".join(lines)


class NotificationRepository(FarmaciRepository, Protocol):
    """Estende FarmaciRepository con il tracciamento delle notifiche inviate."""

    def mark_notified(self, ricetta_ids: list[int], sent_on: date) -> int: ...


class EmailSender(Protocol):
    """Astrazione per l'invio email (utile per test senza SMTP reale)."""

    def send(self, subject: str, body: str, recipient: str) -> None: ...


class GmailSmtpSender:
    """Invia email tramite SMTP SSL (es. smtp.gmail.com:465) con timeout esplicito."""

    def __init__(self, settings: SmtpSettings, timeout: int = 30) -> None:
        self._settings = settings
        self._timeout = timeout

    def send(self, subject: str, body: str, recipient: str) -> None:
        if not self._settings.user or not self._settings.app_password:
            raise RuntimeError(
                "Credenziali SMTP mancanti: configura SMTP_USER e SMTP_APP_PASSWORD nel file .env."
            )
        if not recipient.strip():
            raise ValueError("Nessun indirizzo email destinatario configurato.")
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = self._settings.user
        msg["To"] = recipient.strip()
        msg.set_content(body)

        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(
            self._settings.host,
            self._settings.port,
            timeout=self._timeout,
            context=context,
        ) as server:
            server.login(self._settings.user, self._settings.app_password)
            server.send_message(msg)


class NotificationService:
    """Coordina selezione scadenze, invio email e tracciamento anti-duplicato."""

    def __init__(self, repository: NotificationRepository, sender: EmailSender) -> None:
        self._repo = repository
        self._sender = sender

    def notify_due_ricette(
        self,
        recipient: str,
        today: date | None = None,
        days_before: int = 7,
        dry_run: bool = False,
        ignored_names: set[str] | None = None,
    ) -> tuple[list[RicettaDTO], str, str]:
        ref_date = today or date.today()
        all_ricette = self._repo.list_ricette()
        due = select_due_ricette(
            all_ricette,
            today=ref_date,
            days_before=days_before,
            ignored_names=ignored_names,
        )
        if not due:
            return [], "", ""

        subject, body = build_notification_email(due, today=ref_date)
        if not dry_run:
            self._sender.send(subject=subject, body=body, recipient=recipient)
            ids = [r.id for r in due if r.id is not None]
            if ids:
                self._repo.mark_notified(ids, ref_date)
        return due, subject, body
