"""Logica pura per le notifiche email della Tab Analisi (prenotazione, scadenze e annullamento)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

from core.analisi_services import AnalisiRepository
from core.models import AnalisiDTO
from core.notifications import EmailSender

_MESI_IT = (
    "",
    "gennaio",
    "febbraio",
    "marzo",
    "aprile",
    "maggio",
    "giugno",
    "luglio",
    "agosto",
    "settembre",
    "ottobre",
    "novembre",
    "dicembre",
)


@dataclass(frozen=True)
class AnalisiNotificationItem:
    """Rappresenta una singola notifica dovuta per un'analisi."""

    analisi: AnalisiDTO
    tag: str
    messaggio: str


def parse_sent_tags(raw: str) -> set[str]:
    return {t.strip().lower() for t in raw.split(",") if t.strip()}


def format_sent_tags(tags: set[str]) -> str:
    return ",".join(sorted({t.strip().lower() for t in tags if t.strip()}))


def format_appuntamento_it(dt: datetime) -> str:
    """Formatta data e ora in italiano chiaro: giorno, mese e ora."""
    mese = _MESI_IT[dt.month]
    if dt.hour == 0 and dt.minute == 0:
        return f"{dt.day} {mese} {dt.year}"
    return f"{dt.day} {mese} {dt.year} alle ore {dt.strftime('%H:%M')}"


def collect_due_analisi_notifications(
    analisi_list: list[AnalisiDTO],
    today: date,
) -> list[AnalisiNotificationItem]:
    """Determina tutte le notifiche da inviare per la Tab Analisi senza duplicati."""
    items: list[AnalisiNotificationItem] = []

    for item in analisi_list:
        if item.esito.strip():
            continue

        sent = parse_sent_tags(item.notifiche_inviate)

        # 1. Analisi / visita annullata -> una sola notifica di annullamento, poi stop
        if item.annullata:
            if "annullata" not in sent:
                when = (
                    f" (prevista per il {format_appuntamento_it(item.data_appuntamento)})"
                    if item.data_appuntamento is not None
                    else ""
                )
                items.append(
                    AnalisiNotificationItem(
                        analisi=item,
                        tag="annullata",
                        messaggio=f"ANNULLATA: {item.titolare} - {item.esame}{when}",
                    )
                )
            continue

        # 2. Senza appuntamento fissato -> promemoria da prenotare
        if item.data_appuntamento is None:
            if "da_prenotare" not in sent:
                spec = f" ({item.specifico})" if item.specifico else ""
                items.append(
                    AnalisiNotificationItem(
                        analisi=item,
                        tag="da_prenotare",
                        messaggio=f"DA PRENOTARE: {item.titolare} - {item.esame}{spec}",
                    )
                )
            continue

        # 3. Con appuntamento fissato -> conferma + soglie 30g, 10g, 5g, 0g
        app_date = item.data_appuntamento.date()
        delta = (app_date - today).days
        if delta < 0:
            continue

        when_str = format_appuntamento_it(item.data_appuntamento)
        spec = f" ({item.specifico})" if item.specifico else ""

        if "conferma" not in sent:
            items.append(
                AnalisiNotificationItem(
                    analisi=item,
                    tag="conferma",
                    messaggio=f"PRENOTAZIONE CONFERMATA: {item.titolare} - {item.esame}{spec} il {when_str}",
                )
            )

        if delta == 0 and "0g" not in sent:
            items.append(
                AnalisiNotificationItem(
                    analisi=item,
                    tag="0g",
                    messaggio=f"OGGI (promemoria ore 08:00): {item.titolare} - {item.esame}{spec} il {when_str}",
                )
            )
        elif 1 <= delta <= 5 and "5g" not in sent:
            items.append(
                AnalisiNotificationItem(
                    analisi=item,
                    tag="5g",
                    messaggio=f"TRA {delta} GIORNI (avviso 5g): {item.titolare} - {item.esame}{spec} il {when_str}",
                )
            )
        elif 6 <= delta <= 10 and "10g" not in sent:
            items.append(
                AnalisiNotificationItem(
                    analisi=item,
                    tag="10g",
                    messaggio=f"TRA {delta} GIORNI (avviso 10g): {item.titolare} - {item.esame}{spec} il {when_str}",
                )
            )
        elif 11 <= delta <= 30 and "30g" not in sent:
            items.append(
                AnalisiNotificationItem(
                    analisi=item,
                    tag="30g",
                    messaggio=f"TRA {delta} GIORNI (avviso 1 mese): {item.titolare} - {item.esame}{spec} il {when_str}",
                )
            )

    return items


def build_analisi_email(
    items: list[AnalisiNotificationItem],
    today: date,
) -> tuple[str, str]:
    """Compone oggetto e corpo dell'email riepilogativa per la Tab Analisi."""
    count = len(items)
    subject = f"[Scadenziario Salute] {count} notific{'a' if count == 1 else 'he'} analisi/visite"
    lines = [
        f"Promemoria Analisi e Visite ({today.strftime('%d/%m/%Y')}):",
        "",
    ]
    for entry in items:
        lines.append(f"- {entry.messaggio}")
    lines.extend(["", "Questa email è stata inviata automaticamente da Scadenziario Salute."])
    return subject, "\n".join(lines)


class AnalisiNotificationService:
    """Coordina raccolta notifiche analisi, invio email e tracciamento anti-duplicato."""

    def __init__(self, repository: AnalisiRepository, sender: EmailSender) -> None:
        self._repo = repository
        self._sender = sender

    def notify_due_analisi(
        self,
        recipient: str,
        today: date | None = None,
        dry_run: bool = False,
    ) -> tuple[list[AnalisiNotificationItem], str, str]:
        ref_date = today or date.today()
        all_analisi = self._repo.list_analisi()
        due_items = collect_due_analisi_notifications(all_analisi, today=ref_date)
        if not due_items:
            return [], "", ""

        subject, body = build_analisi_email(due_items, today=ref_date)
        if not dry_run:
            self._sender.send(subject=subject, body=body, recipient=recipient)
            by_id: dict[int, set[str]] = {}
            for entry in due_items:
                if entry.analisi.id is not None:
                    existing_tags = parse_sent_tags(entry.analisi.notifiche_inviate)
                    by_id.setdefault(entry.analisi.id, existing_tags).add(entry.tag)
            for analisi_id, tags in by_id.items():
                self._repo.mark_analisi_notified(analisi_id, tags)
        return due_items, subject, body
