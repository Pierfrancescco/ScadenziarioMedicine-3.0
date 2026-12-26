"""Script CLI headless per inviare promemoria email sulle ricette in scadenza."""

from __future__ import annotations

import argparse
import logging
import smtplib
import ssl
import sys
from email.message import EmailMessage
from pathlib import Path

from core.config import load_config
from core.ignore_list import load_ignored_farmaci
from core.notifications import NotificationService, SmtpSettings, load_smtp_settings
from storage.database import db, init_database
from storage.repository import PeeweeFarmaciRepository

logger = logging.getLogger(__name__)


def _setup_logging(log_dir: Path) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "notifications.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


class GmailSmtpSender:
    """Invia email tramite SMTP SSL (es. smtp.gmail.com:465)."""

    def __init__(self, settings: SmtpSettings) -> None:
        self._settings = settings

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
        with smtplib.SMTP_SSL(self._settings.host, self._settings.port, context=context) as server:
            server.login(self._settings.user, self._settings.app_password)
            server.send_message(msg)


def main() -> int:
    parser = argparse.ArgumentParser(description="Notifica scadenze ricette via email.")
    parser.add_argument("--dry-run", action="store_true", help="Mostra il riepilogo senza inviare email.")
    parser.add_argument("--days", type=int, default=None, help="Giorni di anticipo (default da DB/.env o 7).")
    parser.add_argument("--to", type=str, default=None, help="Destinatario email (override DB/.env).")
    args = parser.parse_args()

    try:
        cfg = load_config()
        cfg.ensure_directories()
        _setup_logging(cfg.log_dir)
        smtp_cfg = load_smtp_settings(cfg.base_dir / ".env")
        init_database(cfg.db_path)
    except Exception as exc:
        print(f"Errore di inizializzazione: {exc}", file=sys.stderr)
        return 1

    try:
        repo = PeeweeFarmaciRepository()
        days_before = args.days if args.days is not None else repo.get_notification_days(default=smtp_cfg.days_before)
        recipient = args.to or repo.get_notification_recipient(default=smtp_cfg.recipient)
        ignored = load_ignored_farmaci(cfg.csv_dir / "farmaci-ignore.csv")

        service = NotificationService(
            repository=repo,
            sender=GmailSmtpSender(smtp_cfg),
        )
        due, subject, body = service.notify_due_ricette(
            recipient=recipient,
            days_before=days_before,
            dry_run=args.dry_run,
            ignored_names=ignored,
        )
        if not due:
            logger.info("Nessuna ricetta in scadenza da notificare (preavviso=%d giorni).", days_before)
            return 0

        if args.dry_run:
            logger.info("[DRY-RUN] Destinatario: %s | Oggetto: %s", recipient or "<non impostato>", subject)
            print(body)
        else:
            logger.info("Email inviata a %s per %d ricette.", recipient, len(due))
        return 0
    except (smtplib.SMTPException, OSError, RuntimeError, ValueError) as exc:
        logger.exception("Errore durante l'invio delle notifiche: %s", exc)
        return 1
    finally:
        if not db.is_closed():
            db.close()


if __name__ == "__main__":
    raise SystemExit(main())
