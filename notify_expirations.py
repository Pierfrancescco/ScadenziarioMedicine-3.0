"""Script CLI headless per inviare promemoria email sulle scadenze (Farmaci, Analisi, Visite)."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from core.analisi_notifications import AnalisiNotificationService
from core.config import load_config
from core.ignore_list import load_ignored_farmaci
from core.notifications import GmailSmtpSender, NotificationService, load_smtp_settings
from core.visite_notifications import VisiteNotificationService
from storage.analisi_repository import PeeweeAnalisiRepository
from storage.database import db, init_database
from storage.repository import PeeweeFarmaciRepository
from storage.visite_repository import PeeweeVisiteRepository

logger = logging.getLogger(__name__)


def _setup_logging(log_dir: Path) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "notifications.log"
    handlers: list[logging.Handler] = [logging.FileHandler(log_file, encoding="utf-8")]
    if sys.stdout is not None:
        handlers.append(logging.StreamHandler(sys.stdout))
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=handlers,
    )


def run_notifications(
    dry_run: bool = False,
    days: int | None = None,
    recipient_override: str | None = None,
) -> int:
    """Esegue il controllo e l'invio delle notifiche per Farmaci, Analisi e Visite."""
    try:
        cfg = load_config()
        cfg.ensure_directories()
        _setup_logging(cfg.log_dir)
        smtp_cfg = load_smtp_settings(cfg.base_dir / ".env")
        init_database(cfg.db_path)
    except Exception as exc:
        if sys.stderr is not None:
            print(f"Errore di inizializzazione: {exc}", file=sys.stderr)
        return 1

    had_errors = False
    try:
        repo = PeeweeFarmaciRepository()
        days_before = days if days is not None else repo.get_notification_days(default=smtp_cfg.days_before)
        recipient = recipient_override or repo.get_notification_recipient(default=smtp_cfg.recipient)
        sender = GmailSmtpSender(smtp_cfg)

        try:
            ignored = load_ignored_farmaci(cfg.csv_dir / "farmaci-ignore.csv")
            service = NotificationService(repository=repo, sender=sender)
            due, subject, body = service.notify_due_ricette(
                recipient=recipient,
                days_before=days_before,
                dry_run=dry_run,
                ignored_names=ignored,
            )
            if not due:
                logger.info("Nessuna ricetta Farmaci in scadenza da notificare (preavviso=%d giorni).", days_before)
            elif dry_run:
                logger.info("[DRY-RUN Farmaci] Destinatario: %s | Oggetto: %s", recipient or "<non impostato>", subject)
                print(body)
            else:
                logger.info("Email Farmaci inviata a %s per %d ricette.", recipient, len(due))
        except Exception as exc:
            had_errors = True
            logger.exception("Errore durante la notifica Farmaci: %s", exc)

        try:
            analisi_service = AnalisiNotificationService(
                repository=PeeweeAnalisiRepository(),
                sender=sender,
            )
            due_an, subj_an, body_an = analisi_service.notify_due_analisi(
                recipient=recipient,
                dry_run=dry_run,
            )
            if not due_an:
                logger.info("Nessuna notifica Analisi/Visite da inviare.")
            elif dry_run:
                logger.info("[DRY-RUN Analisi] Destinatario: %s | Oggetto: %s", recipient or "<non impostato>", subj_an)
                print(body_an)
            else:
                logger.info("Email Analisi inviata a %s per %d notifiche.", recipient, len(due_an))
        except Exception as exc:
            had_errors = True
            logger.exception("Errore durante la notifica Analisi: %s", exc)

        try:
            visite_service = VisiteNotificationService(
                repository=PeeweeVisiteRepository(),
                sender=sender,
            )
            due_vis, subj_vis, body_vis = visite_service.notify_due_visite(
                recipient=recipient,
                dry_run=dry_run,
            )
            if not due_vis:
                logger.info("Nessuna notifica Visite Specialistiche da inviare.")
            elif dry_run:
                logger.info("[DRY-RUN Visite] Destinatario: %s | Oggetto: %s", recipient or "<non impostato>", subj_vis)
                print(body_vis)
            else:
                logger.info("Email Visite inviata a %s per %d notifiche.", recipient, len(due_vis))
        except Exception as exc:
            had_errors = True
            logger.exception("Errore durante la notifica Visite: %s", exc)

        return 1 if had_errors else 0
    except Exception as exc:
        logger.exception("Errore imprevisto durante l'esecuzione delle notifiche: %s", exc)
        return 1
    finally:
        if not db.is_closed():
            db.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Notifica scadenze ricette via email.")
    parser.add_argument("--dry-run", action="store_true", help="Mostra il riepilogo senza inviare email.")
    parser.add_argument("--days", type=int, default=None, help="Giorni di anticipo (default da DB/.env o 7).")
    parser.add_argument("--to", type=str, default=None, help="Destinatario email (override DB/.env).")
    args = parser.parse_args()
    return run_notifications(
        dry_run=args.dry_run,
        days=args.days,
        recipient_override=args.to,
    )


if __name__ == "__main__":
    raise SystemExit(main())
