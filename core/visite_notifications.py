"""Logica pura per le notifiche email della Tab Visite (6 fasi + annullamento)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from core.analisi_notifications import format_appuntamento_it, parse_sent_tags
from core.models import VisitaDTO
from core.notifications import EmailSender
from core.visite_services import VisiteRepository


@dataclass(frozen=True)
class VisitaNotificationItem:
    """Rappresenta una singola notifica dovuta per una visita specialistica."""

    visita: VisitaDTO
    tag: str
    messaggio: str


def collect_due_visite_notifications(
    visite_list: list[VisitaDTO],
    today: date,
) -> list[VisitaNotificationItem]:
    """Determina le notifiche da inviare per la Tab Visite senza duplicati."""
    items: list[VisitaNotificationItem] = []

    for item in visite_list:
        if item.referto.strip():
            continue

        sent = parse_sent_tags(item.notifiche_inviate)
        dove = f" presso {item.medico_struttura}" if item.medico_struttura.strip() else ""

        if item.annullata:
            if "annullata" not in sent:
                when = (
                    f" (prevista per il {format_appuntamento_it(item.data_appuntamento)})"
                    if item.data_appuntamento is not None
                    else ""
                )
                items.append(
                    VisitaNotificationItem(
                        visita=item,
                        tag="annullata",
                        messaggio=f"VISITA ANNULLATA: {item.titolare} - {item.specialita}{dove}{when}",
                    )
                )
            continue

        if item.data_appuntamento is None:
            if "da_prenotare" not in sent:
                items.append(
                    VisitaNotificationItem(
                        visita=item,
                        tag="da_prenotare",
                        messaggio=f"VISITA DA PRENOTARE: {item.titolare} - {item.specialita}{dove}",
                    )
                )
            continue

        app_date = item.data_appuntamento.date()
        delta = (app_date - today).days
        if delta < 0:
            continue

        when_str = format_appuntamento_it(item.data_appuntamento)

        if "conferma" not in sent:
            items.append(
                VisitaNotificationItem(
                    visita=item,
                    tag="conferma",
                    messaggio=f"VISITA CONFERMATA: {item.titolare} - {item.specialita}{dove} il {when_str}",
                )
            )

        if delta == 0 and "0g" not in sent:
            items.append(
                VisitaNotificationItem(
                    visita=item,
                    tag="0g",
                    messaggio=f"OGGI (promemoria ore 08:00): {item.titolare} - Visita {item.specialita}{dove} il {when_str}",
                )
            )
        elif 1 <= delta <= 5 and "5g" not in sent:
            items.append(
                VisitaNotificationItem(
                    visita=item,
                    tag="5g",
                    messaggio=f"TRA {delta} GIORNI (avviso 5g): {item.titolare} - Visita {item.specialita}{dove} il {when_str}",
                )
            )
        elif 6 <= delta <= 10 and "10g" not in sent:
            items.append(
                VisitaNotificationItem(
                    visita=item,
                    tag="10g",
                    messaggio=f"TRA {delta} GIORNI (avviso 10g): {item.titolare} - Visita {item.specialita}{dove} il {when_str}",
                )
            )
        elif 11 <= delta <= 30 and "30g" not in sent:
            items.append(
                VisitaNotificationItem(
                    visita=item,
                    tag="30g",
                    messaggio=f"TRA {delta} GIORNI (avviso 1 mese): {item.titolare} - Visita {item.specialita}{dove} il {when_str}",
                )
            )

    return items


def build_visite_email(items: list[VisitaNotificationItem], today: date) -> tuple[str, str]:
    count = len(items)
    subject = f"[Scadenziario Salute] {count} notific{'a' if count == 1 else 'he'} visite specialistiche"
    lines = [
        f"Promemoria Visite Specialistiche ({today.strftime('%d/%m/%Y')}):",
        "",
    ]
    for entry in items:
        lines.append(f"- {entry.messaggio}")
    lines.extend(["", "Questa email è stata inviata automaticamente da Scadenziario Salute."])
    return subject, "\n".join(lines)


class VisiteNotificationService:
    """Coordina raccolta notifiche visite, invio email e tracciamento anti-duplicato."""

    def __init__(self, repository: VisiteRepository, sender: EmailSender) -> None:
        self._repo = repository
        self._sender = sender

    def notify_due_visite(
        self,
        recipient: str,
        today: date | None = None,
        dry_run: bool = False,
    ) -> tuple[list[VisitaNotificationItem], str, str]:
        ref_date = today or date.today()
        all_visite = self._repo.list_visite()
        due_items = collect_due_visite_notifications(all_visite, today=ref_date)
        if not due_items:
            return [], "", ""

        subject, body = build_visite_email(due_items, today=ref_date)
        if not dry_run:
            self._sender.send(subject=subject, body=body, recipient=recipient)
            by_id: dict[int, set[str]] = {}
            for entry in due_items:
                if entry.visita.id is not None:
                    existing_tags = parse_sent_tags(entry.visita.notifiche_inviate)
                    by_id.setdefault(entry.visita.id, existing_tags).add(entry.tag)
            for visita_id, tags in by_id.items():
                self._repo.mark_visita_notified(visita_id, tags)
        return due_items, subject, body
