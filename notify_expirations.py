"""Script CLI headless per inviare promemoria email sulle ricette in scadenza."""

from __future__ import annotations

import argparse
import smtplib
import ssl
from email.message import EmailMessage

from core.config import load_config
from core.notifications import NotificationService, SmtpSettings, load_smtp_settings
from storage.database import db, init_database
from storage.repository import PeeweeFarmaciRepository


class GmailSmtpSender:
    """Invia email tramite SMTP SSL (es. smtp.gmail.com:465)."""

    def __init__(self, settings: SmtpSettings) -> None:
        self._settings = settings

    def send(self, subject: str, body: str, recipient: str) -> None:
        if not self._settings.user or not self._settings.app_password:
            raise RuntimeError(
                "Credenziali SMTP mancanti: configura SMTP_USER e SMTP_APP_PASSWORD nel file .env."
            )
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = self._settings.user
        msg["To"] = recipient
        msg.set_content(body)

        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(self._settings.host, self._settings.port, context=context) as server:
            server.login(self._settings.user, self._settings.app_password)
            server.send_message(msg)


def main() -> int:
    parser = argparse.ArgumentParser(description="Notifica scadenze ricette via email.")
    parser.add_argument("--dry-run", action="store_true", help="Mostra il riepilogo senza inviare email.")
    parser.add_argument("--days", type=int, default=None, help="Giorni di anticipo (default da .env o 7).")
    parser.add_argument("--to", type=str, default=None, help="Destinatario email (override .env).")
    args = parser.parse_args()

    cfg = load_config()
    smtp_cfg = load_smtp_settings(cfg.base_dir / ".env")
    recipient = args.to or smtp_cfg.recipient

    init_database(cfg.db_path)
    try:
        repo = PeeweeFarmaciRepository()
        days_before = args.days if args.days is not None else repo.get_notification_days(default=smtp_cfg.days_before)
        service = NotificationService(
            repository=repo,
            sender=GmailSmtpSender(smtp_cfg),
        )
        due, subject, body = service.notify_due_ricette(
            recipient=recipient,
            days_before=days_before,
            dry_run=args.dry_run,
        )
        if not due:
            print("Nessuna ricetta in scadenza da notificare.")
            return 0

        if args.dry_run:
            print(f"[DRY-RUN] Destinatario: {recipient}")
            print(f"[DRY-RUN] Oggetto: {subject}")
            print(body)
        else:
            print(f"Email inviata a {recipient} per {len(due)} ricette.")
        return 0
    finally:
        if not db.is_closed():
            db.close()


if __name__ == "__main__":
    raise SystemExit(main())
