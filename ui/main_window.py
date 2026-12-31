"""Controller PyQt6 per la finestra principale ui/main.ui."""

from __future__ import annotations

import logging
import threading
from datetime import date, datetime
from pathlib import Path

from PyQt6 import QtCore, QtGui, QtWidgets

from core.analisi_notifications import AnalisiNotificationService
from core.analisi_services import AnalisiService
from core.config import AppConfig
from core.csv_sync import (
    export_analisi_csv,
    export_farmaci_csv,
    export_ricette_csv,
    export_visite_csv,
)
from core.ignore_list import load_ignored_farmaci
from core.models import AnalisiDTO, RicettaDTO, VisitaDTO
from core.notifications import (
    GmailSmtpSender,
    NotificationService,
    load_smtp_settings,
    save_smtp_credentials,
)
from core.services import FarmaciService
from core.task_scheduler import ensure_notification_task_registered
from core.version import __version__
from core.visite_notifications import VisiteNotificationService
from core.visite_services import VisiteService
from ui.inserisci_analisi_dialog import InserisciAnalisiDialog
from ui.inserisci_ricetta_dialog import InserisciRicettaDialog
from ui.inserisci_visita_dialog import InserisciVisitaDialog
from ui.ui_loader import load_ui_safe

logger = logging.getLogger(__name__)


def _fmt_date(value: date | None) -> str:
    return value.strftime("%d/%m/%Y") if value is not None else ""


def _fmt_datetime(value: datetime | None) -> str:
    if value is None:
        return ""
    if value.hour == 0 and value.minute == 0:
        return value.strftime("%d/%m/%Y")
    return value.strftime("%d/%m/%Y %H:%M")


class SmtpCredentialsDialog(QtWidgets.QDialog):
    """Dialog per salvare email mittente e password per le app nel file .env."""

    def __init__(
        self,
        ui_path: Path,
        current_user: str,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        load_ui_safe(ui_path, self)
        self.editUser.setText(current_user)
        self.checkMostraPassword.toggled.connect(self._on_toggle_password)
        self.buttonSalva.clicked.connect(self.accept)
        self.buttonAnnulla.clicked.connect(self.reject)

    def _on_toggle_password(self, checked: bool) -> None:
        mode = (
            QtWidgets.QLineEdit.EchoMode.Normal
            if checked
            else QtWidgets.QLineEdit.EchoMode.Password
        )
        self.editPassword.setEchoMode(mode)


class MainWindow(QtWidgets.QMainWindow):
    """Finestra principale dell'applicazione collegata a FarmaciService."""

    def __init__(
        self,
        service: FarmaciService,
        config: AppConfig,
        analisi_service: AnalisiService | None = None,
        visite_service: VisiteService | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._service = service
        self._analisi_service = analisi_service
        self._visite_service = visite_service
        self._config = config
        self._filtro_titolare: str | None = None
        self._mostra_storico: bool = False
        self._solo_attesa: bool = False
        self._visite_solo_attesa: bool = False
        self._ricette_by_id: dict[int, RicettaDTO] = {}
        self._analisi_by_id: dict[int, AnalisiDTO] = {}
        self._visite_by_id: dict[int, VisitaDTO] = {}
        self._notify_lock = threading.Lock()

        ui_path = self._config.resource_path("ui", "main.ui")
        load_ui_safe(ui_path, self)
        self.setWindowTitle(f"Scadenziario Salute v{__version__}")

        self._load_images()
        self._configure_tables()
        self._init_notification_settings()
        self._connect_signals()
        self.tabWidget.setCurrentIndex(0)
        self._on_tab_changed(0)
        self.refresh_farmaci()
        self.refresh_analisi()
        self.refresh_visite()
        self._ensure_task_in_background()

    def _sync_farmaci_csv(self) -> None:
        try:
            export_ricette_csv(self._service.list_ricette(), self._config.csv_dir / "scadenziario.csv")
            export_farmaci_csv(self._service.list_farmaci(), self._config.csv_dir / "elenco-farmaci.csv")
        except Exception:
            logger.exception("Errore sincronizzazione CSV Farmaci")

    def _sync_analisi_csv(self) -> None:
        if self._analisi_service is None:
            return
        try:
            export_analisi_csv(self._analisi_service.list_analisi(), self._config.csv_dir / "Analisi.csv")
        except Exception:
            logger.exception("Errore sincronizzazione CSV Analisi")

    def _sync_visite_csv(self) -> None:
        if self._visite_service is None:
            return
        try:
            export_visite_csv(self._visite_service.list_visite(), self._config.csv_dir / "visite.csv")
        except Exception:
            logger.exception("Errore sincronizzazione CSV Visite")

    def _ensure_task_in_background(self) -> None:
        """Verifica in background che il task pianificato Windows alle 08:00 sia registrato."""
        base_dir = self._config.base_dir
        threading.Thread(
            target=ensure_notification_task_registered,
            args=(base_dir,),
            daemon=True,
            name="EnsureNotificationTask",
        ).start()

    def _trigger_background_notifications(self, section: str) -> None:
        """Invia in background le notifiche dovute subito dopo un salvataggio, senza bloccare la GUI."""

        def _worker() -> None:
            with self._notify_lock:
                try:
                    smtp_cfg = load_smtp_settings(self._config.base_dir / ".env")
                    if not smtp_cfg.user or not smtp_cfg.app_password:
                        return
                    recipient = self._service.get_notification_recipient(default=smtp_cfg.recipient)
                    if not recipient.strip():
                        return
                    sender = GmailSmtpSender(smtp_cfg)
                    if section == "analisi" and self._analisi_service is not None:
                        due, _, _ = AnalisiNotificationService(
                            repository=self._analisi_service.repository,
                            sender=sender,
                        ).notify_due_analisi(recipient=recipient)
                        if due:
                            logger.info("Email immediata Analisi inviata a %s (%d voci).", recipient, len(due))
                    elif section == "visite" and self._visite_service is not None:
                        due, _, _ = VisiteNotificationService(
                            repository=self._visite_service.repository,
                            sender=sender,
                        ).notify_due_visite(recipient=recipient)
                        if due:
                            logger.info("Email immediata Visite inviata a %s (%d voci).", recipient, len(due))
                    elif section == "farmaci":
                        days_before = self._service.get_notification_days(default=smtp_cfg.days_before)
                        ignored = load_ignored_farmaci(self._config.csv_dir / "farmaci-ignore.csv")
                        due, _, _ = NotificationService(
                            repository=self._service.repository,  # type: ignore[arg-type]
                            sender=sender,
                        ).notify_due_ricette(
                            recipient=recipient,
                            days_before=days_before,
                            ignored_names=ignored,
                        )
                        if due:
                            logger.info("Email immediata Farmaci inviata a %s (%d voci).", recipient, len(due))
                except Exception as exc:
                    logger.warning("Invio email immediato (%s) rinviato al task delle 08:00: %s", section, exc)

        threading.Thread(
            target=_worker,
            daemon=True,
            name=f"NotifyImmediate-{section}",
        ).start()

    def _load_images(self) -> None:
        """Carica icona e immagini da disco o bundle (PyQt6 non usa .qrc compilati)."""
        ico_path = self._config.resource_path("Immagini", "Icone", "Caduceo.ico")
        if ico_path.is_file():
            self.setWindowIcon(QtGui.QIcon(str(ico_path)))

        caduceo_path = self._config.resource_path("Immagini", "Caduceo.jpg")
        if caduceo_path.is_file():
            self.frameCaduceo.setStyleSheet(f'image: url("{caduceo_path.as_posix()}");')

        logo_path = self._config.resource_path("Immagini", "Logo-Jorgian-Development.png")
        if logo_path.is_file():
            self.lblLogo.setStyleSheet(f'image: url("{logo_path.as_posix()}");')

    def _configure_tables(self) -> None:
        for table in (self.tableFarmaci, self.tableAnalisi, self.tableVisite):
            table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
            table.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.SingleSelection)
            table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
            table.horizontalHeader().setStretchLastSection(True)

    def _init_notification_settings(self) -> None:
        options = [1, 3, 5, 7, 10, 14, 21, 30]
        saved = self._service.get_notification_days(default=7)
        if saved not in options:
            options = sorted(set(options + [saved]))
        self.comboPreavvisoGiorni.blockSignals(True)
        self.comboPreavvisoGiorni.clear()
        for days in options:
            label = f"{days} giorno" if days == 1 else f"{days} giorni"
            self.comboPreavvisoGiorni.addItem(label, days)
        idx = self.comboPreavvisoGiorni.findData(saved)
        if idx >= 0:
            self.comboPreavvisoGiorni.setCurrentIndex(idx)
        self.comboPreavvisoGiorni.blockSignals(False)

        smtp_fallback = load_smtp_settings(self._config.base_dir / ".env").recipient
        saved_email = self._service.get_notification_recipient(default=smtp_fallback)
        self.lineEditEmailNotifiche.setText(saved_email)

    def _connect_signals(self) -> None:
        self.tabWidget.currentChanged.connect(self._on_tab_changed)
        self.comboPreavvisoGiorni.currentIndexChanged.connect(self._on_preavviso_changed)
        self.lineEditEmailNotifiche.editingFinished.connect(self._on_email_notifiche_changed)
        self.btnConfiguraEmail.clicked.connect(self._on_configura_email)
        # Pagina 0: Farmaci
        self.btnSelezionaUtente.clicked.connect(self._on_seleziona_utente)
        self.btnMostraStorico.toggled.connect(self._on_mostra_storico_toggled)
        self.btnInserisciRicetta.clicked.connect(self._on_inserisci_ricetta)
        self.btnVisualizzaRicetta.clicked.connect(self._on_visualizza_ricetta)
        self.btnRitirato.clicked.connect(self._on_ritirato)
        self.btnEliminaRecord.clicked.connect(self._on_elimina_record)
        self.btnModificaRecord.clicked.connect(self._on_modifica_record)
        self.btnEsci.clicked.connect(self.close)

        # Pagina 1: Analisi
        self.btnAnalisiUtente.clicked.connect(self._on_seleziona_utente)
        self.btnAnalisiSoloAttesa.toggled.connect(self._on_analisi_solo_attesa_toggled)
        self.btnAnalisiInserisci.clicked.connect(self._on_analisi_inserisci)
        self.btnAnalisiPrescrizione.clicked.connect(self._on_analisi_prescrizione)
        self.btnAnalisiEsito.clicked.connect(self._on_analisi_esito)
        self.btnAnalisiAggiorna.clicked.connect(self._on_analisi_aggiorna)
        self.btnAnalisiElimina.clicked.connect(self._on_analisi_elimina)
        self.btnAnalisiEsci.clicked.connect(self.close)

        # Pagina 2: Visite
        self.btnVisiteUtente.clicked.connect(self._on_seleziona_utente)
        self.btnVisiteSoloAttesa.toggled.connect(self._on_visite_solo_attesa_toggled)
        self.btnVisiteInserisci.clicked.connect(self._on_visite_inserisci)
        self.btnVisitePrescrizione.clicked.connect(self._on_visite_prescrizione)
        self.btnVisiteReferto.clicked.connect(self._on_visite_referto)
        self.btnVisiteAggiorna.clicked.connect(self._on_visite_aggiorna)
        self.btnVisiteElimina.clicked.connect(self._on_visite_elimina)
        self.btnVisiteEsci.clicked.connect(self.close)

    def refresh_farmaci(self) -> None:
        try:
            ignored = (
                None
                if self._mostra_storico
                else load_ignored_farmaci(self._config.csv_dir / "farmaci-ignore.csv")
            )
            rows: list[RicettaDTO] = self._service.list_ricette(
                titolare=self._filtro_titolare,
                ignored_names=ignored,
                latest_only=not self._mostra_storico,
            )
        except Exception as exc:
            logger.exception("Errore durante il caricamento delle ricette")
            QtWidgets.QMessageBox.critical(
                self,
                "Errore database",
                f"Impossibile leggere le ricette dal database:\n{exc}",
            )
            return

        self._ricette_by_id = {r.id: r for r in rows if r.id is not None}
        self.tableFarmaci.setRowCount(len(rows))

        for row_idx, item in enumerate(rows):
            values = [
                item.titolare,
                item.farmaco,
                item.mg,
                item.quantita,
                str(item.confezioni_prescritte),
                item.tipologia,
                _fmt_date(item.ultima_ricetta),
                _fmt_date(item.prossima_ricetta),
                "Sì" if item.ritirato else "No",
                item.ricetta,
            ]
            for col_idx, text in enumerate(values):
                cell = QtWidgets.QTableWidgetItem(text)
                if col_idx == 0 and item.id is not None:
                    cell.setData(QtCore.Qt.ItemDataRole.UserRole, item.id)
                self.tableFarmaci.setItem(row_idx, col_idx, cell)

        self.tableFarmaci.resizeColumnsToContents()

    def _on_tab_changed(self, index: int) -> None:
        if 0 <= index < self.stackedBottoni.count():
            self.stackedBottoni.setCurrentIndex(index)

    def refresh_analisi(self) -> None:
        if self._analisi_service is None:
            return
        try:
            rows = self._analisi_service.list_analisi(
                titolare=self._filtro_titolare,
                only_pending=self._solo_attesa,
            )
        except Exception as exc:
            logger.exception("Errore durante il caricamento delle analisi")
            QtWidgets.QMessageBox.critical(
                self,
                "Errore database",
                f"Impossibile leggere le analisi dal database:\n{exc}",
            )
            return

        self._analisi_by_id = {a.id: a for a in rows if a.id is not None}
        self.tableAnalisi.setRowCount(len(rows))
        for row_idx, item in enumerate(rows):
            values = [
                item.titolare,
                item.prescrizione,
                item.esame,
                item.zona,
                item.specifico,
                item.struttura,
                _fmt_date(item.data_prescrizione),
                _fmt_datetime(item.data_appuntamento),
                item.esito if item.esito else ("ANNULLATA" if item.annullata else ""),
            ]
            for col_idx, text in enumerate(values):
                cell = QtWidgets.QTableWidgetItem(text)
                if col_idx == 0 and item.id is not None:
                    cell.setData(QtCore.Qt.ItemDataRole.UserRole, item.id)
                self.tableAnalisi.setItem(row_idx, col_idx, cell)
        self.tableAnalisi.resizeColumnsToContents()

    def _selected_analisi(self) -> AnalisiDTO | None:
        row = self.tableAnalisi.currentRow()
        if row < 0:
            return None
        item = self.tableAnalisi.item(row, 0)
        if item is None:
            return None
        analisi_id = item.data(QtCore.Qt.ItemDataRole.UserRole)
        if analisi_id is None:
            return None
        return self._analisi_by_id.get(int(analisi_id))

    def _selected_ricetta(self) -> RicettaDTO | None:
        row = self.tableFarmaci.currentRow()
        if row < 0:
            return None
        item = self.tableFarmaci.item(row, 0)
        if item is None:
            return None
        ricetta_id = item.data(QtCore.Qt.ItemDataRole.UserRole)
        if ricetta_id is None:
            return None
        return self._ricette_by_id.get(int(ricetta_id))

    def _on_preavviso_changed(self, index: int) -> None:
        days = self.comboPreavvisoGiorni.itemData(index)
        if days is None:
            return
        try:
            self._service.set_notification_days(int(days))
        except Exception as exc:
            logger.exception("Errore salvataggio giorni di preavviso")
            QtWidgets.QMessageBox.warning(
                self,
                "Errore salvataggio",
                f"Impossibile salvare i giorni di preavviso:\n{exc}",
            )

    def _on_email_notifiche_changed(self) -> None:
        email = self.lineEditEmailNotifiche.text().strip()
        try:
            self._service.set_notification_recipient(email)
        except ValueError as exc:
            QtWidgets.QMessageBox.warning(self, "Email non valida", str(exc))
            self.lineEditEmailNotifiche.setText(self._service.get_notification_recipient())
        except Exception as exc:
            logger.exception("Errore salvataggio email notifiche")
            QtWidgets.QMessageBox.warning(
                self,
                "Errore salvataggio",
                f"Impossibile salvare l'indirizzo email:\n{exc}",
            )

    def _on_configura_email(self) -> None:
        env_path = self._config.base_dir / ".env"
        current = load_smtp_settings(env_path)
        ui_path = self._config.resource_path("ui", "credenziali-smtp.ui")
        try:
            dialog = SmtpCredentialsDialog(ui_path=ui_path, current_user=current.user, parent=self)
        except FileNotFoundError as exc:
            logger.exception("File .ui mancante")
            QtWidgets.QMessageBox.critical(self, "Errore interfaccia", str(exc))
            return
        if dialog.exec() != QtWidgets.QDialog.DialogCode.Accepted:
            return
        try:
            save_smtp_credentials(
                env_path=env_path,
                user=dialog.editUser.text(),
                app_password=dialog.editPassword.text(),
                recipient=self.lineEditEmailNotifiche.text().strip() or None,
            )
        except (ValueError, OSError) as exc:
            logger.exception("Errore salvataggio credenziali SMTP")
            QtWidgets.QMessageBox.warning(self, "Credenziali non salvate", str(exc))
            return
        QtWidgets.QMessageBox.information(
            self,
            "Credenziali salvate",
            "Credenziali SMTP salvate nel file locale .env.",
        )

    def _on_seleziona_utente(self) -> None:
        try:
            titolari = ["Tutti"] + self._service.list_titolari()
        except Exception as exc:
            logger.exception("Errore lettura titolari")
            QtWidgets.QMessageBox.warning(self, "Errore database", f"Impossibile leggere i titolari:\n{exc}")
            return

        current_idx = 0
        if self._filtro_titolare and self._filtro_titolare in titolari:
            current_idx = titolari.index(self._filtro_titolare)

        scelta, ok = QtWidgets.QInputDialog.getItem(
            self,
            "Seleziona Utente",
            "Filtra per titolare:",
            titolari,
            current_idx,
            False,
        )
        if not ok:
            return
        self._filtro_titolare = None if scelta == "Tutti" else scelta
        self.refresh_farmaci()
        self.refresh_analisi()
        self.refresh_visite()

    def _on_mostra_storico_toggled(self, checked: bool) -> None:
        self._mostra_storico = checked
        self.refresh_farmaci()

    def _on_analisi_solo_attesa_toggled(self, checked: bool) -> None:
        self._solo_attesa = checked
        self.refresh_analisi()

    def _on_inserisci_ricetta(self) -> None:
        try:
            dialog = InserisciRicettaDialog(self._service, self._config, parent=self)
        except FileNotFoundError as exc:
            logger.exception("File .ui mancante")
            QtWidgets.QMessageBox.critical(self, "Errore interfaccia", str(exc))
            return
        if dialog.exec() == QtWidgets.QDialog.DialogCode.Accepted:
            self.refresh_farmaci()
            self._sync_farmaci_csv()
            self._trigger_background_notifications("farmaci")

    def _on_ritirato(self) -> None:
        dto = self._selected_ricetta()
        if dto is None or dto.id is None:
            QtWidgets.QMessageBox.information(self, "Selezione richiesta", "Seleziona prima una riga.")
            return
        try:
            self._service.mark_ritirato(dto.id, not dto.ritirato)
        except Exception as exc:
            logger.exception("Errore aggiornamento stato ritirato")
            QtWidgets.QMessageBox.warning(
                self,
                "Errore salvataggio",
                f"Impossibile aggiornare lo stato ritirato:\n{exc}",
            )
            return
        self.refresh_farmaci()
        self._sync_farmaci_csv()

    def _on_elimina_record(self) -> None:
        dto = self._selected_ricetta()
        if dto is None or dto.id is None:
            QtWidgets.QMessageBox.information(self, "Selezione richiesta", "Seleziona prima una riga da eliminare.")
            return
        reply = QtWidgets.QMessageBox.question(
            self,
            "Conferma eliminazione",
            "Vuoi eliminare definitivamente la ricetta selezionata?",
            QtWidgets.QMessageBox.StandardButton.Yes | QtWidgets.QMessageBox.StandardButton.No,
        )
        if reply != QtWidgets.QMessageBox.StandardButton.Yes:
            return
        try:
            self._service.delete_ricetta(dto.id)
        except Exception as exc:
            logger.exception("Errore eliminazione ricetta")
            QtWidgets.QMessageBox.warning(
                self,
                "Errore eliminazione",
                f"Impossibile eliminare la ricetta:\n{exc}",
            )
            return
        self.refresh_farmaci()
        self._sync_farmaci_csv()

    def _open_pdf(self, raw_pdf: str, subfolder: str, empty_message: str) -> None:
        cleaned = raw_pdf.strip()
        if not cleaned:
            QtWidgets.QMessageBox.information(self, "PDF non presente", empty_message)
            return
        candidate = Path(cleaned)
        if not candidate.is_absolute():
            candidate = self._config.pdf_dir / subfolder / cleaned
        if not candidate.is_file():
            QtWidgets.QMessageBox.warning(self, "File non trovato", f"File PDF non trovato:\n{candidate}")
            return
        if not QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(candidate))):
            QtWidgets.QMessageBox.warning(
                self,
                "Impossibile aprire il PDF",
                f"Nessuna applicazione predefinita trovata per aprire:\n{candidate}",
            )

    def _on_visualizza_ricetta(self) -> None:
        dto = self._selected_ricetta()
        if dto is None:
            QtWidgets.QMessageBox.information(self, "Selezione richiesta", "Seleziona prima una riga.")
            return
        self._open_pdf(dto.ricetta, "prescrizioni", "Nessun file ricetta associato a questa riga.")

    def _on_modifica_record(self) -> None:
        dto = self._selected_ricetta()
        if dto is None:
            QtWidgets.QMessageBox.information(self, "Selezione richiesta", "Seleziona prima una riga da modificare.")
            return
        try:
            dialog = InserisciRicettaDialog(
                self._service,
                self._config,
                ricetta_to_edit=dto,
                parent=self,
            )
        except FileNotFoundError as exc:
            logger.exception("File .ui mancante")
            QtWidgets.QMessageBox.critical(self, "Errore interfaccia", str(exc))
            return
        if dialog.exec() == QtWidgets.QDialog.DialogCode.Accepted:
            self.refresh_farmaci()
            self._sync_farmaci_csv()
            self._trigger_background_notifications("farmaci")

    def _on_analisi_inserisci(self) -> None:
        if self._analisi_service is None:
            return
        try:
            dialog = InserisciAnalisiDialog(self._analisi_service, self._config, parent=self)
        except FileNotFoundError as exc:
            logger.exception("File .ui mancante")
            QtWidgets.QMessageBox.critical(self, "Errore interfaccia", str(exc))
            return
        if dialog.exec() == QtWidgets.QDialog.DialogCode.Accepted:
            self.refresh_analisi()
            self._sync_analisi_csv()
            self._trigger_background_notifications("analisi")

    def _on_analisi_prescrizione(self) -> None:
        dto = self._selected_analisi()
        if dto is None:
            QtWidgets.QMessageBox.information(self, "Selezione richiesta", "Seleziona prima una riga.")
            return
        self._open_pdf(dto.prescrizione, "prescrizioni", "Nessun file prescrizione associato a questa analisi.")

    def _on_analisi_esito(self) -> None:
        dto = self._selected_analisi()
        if dto is None:
            QtWidgets.QMessageBox.information(self, "Selezione richiesta", "Seleziona prima una riga.")
            return
        self._open_pdf(dto.esito, "esiti", "Nessun file esito associato a questa analisi.")

    def _on_analisi_aggiorna(self) -> None:
        if self._analisi_service is None:
            return
        dto = self._selected_analisi()
        if dto is None:
            QtWidgets.QMessageBox.information(self, "Selezione richiesta", "Seleziona prima una riga da aggiornare.")
            return
        try:
            dialog = InserisciAnalisiDialog(
                self._analisi_service,
                self._config,
                analisi_to_edit=dto,
                parent=self,
            )
        except FileNotFoundError as exc:
            logger.exception("File .ui mancante")
            QtWidgets.QMessageBox.critical(self, "Errore interfaccia", str(exc))
            return
        if dialog.exec() == QtWidgets.QDialog.DialogCode.Accepted:
            self.refresh_analisi()
            self._sync_analisi_csv()
            self._trigger_background_notifications("analisi")

    def _on_analisi_elimina(self) -> None:
        if self._analisi_service is None:
            return
        dto = self._selected_analisi()
        if dto is None or dto.id is None:
            QtWidgets.QMessageBox.information(self, "Selezione richiesta", "Seleziona prima una riga da eliminare.")
            return
        reply = QtWidgets.QMessageBox.question(
            self,
            "Conferma eliminazione",
            "Vuoi eliminare definitivamente l'analisi selezionata?",
            QtWidgets.QMessageBox.StandardButton.Yes | QtWidgets.QMessageBox.StandardButton.No,
        )
        if reply != QtWidgets.QMessageBox.StandardButton.Yes:
            return
        try:
            self._analisi_service.delete_analisi(dto.id)
        except Exception as exc:
            logger.exception("Errore eliminazione analisi")
            QtWidgets.QMessageBox.warning(
                self,
                "Errore eliminazione",
                f"Impossibile eliminare l'analisi:\n{exc}",
            )
            return
        self.refresh_analisi()
        self._sync_analisi_csv()

    def refresh_visite(self) -> None:
        if self._visite_service is None:
            return
        try:
            rows = self._visite_service.list_visite(
                titolare=self._filtro_titolare,
                only_pending=self._visite_solo_attesa,
            )
        except Exception as exc:
            logger.exception("Errore durante il caricamento delle visite")
            QtWidgets.QMessageBox.critical(
                self,
                "Errore database",
                f"Impossibile leggere le visite dal database:\n{exc}",
            )
            return

        self._visite_by_id = {v.id: v for v in rows if v.id is not None}
        self.tableVisite.setRowCount(len(rows))
        for row_idx, item in enumerate(rows):
            values = [
                item.titolare,
                item.specialita,
                item.medico,
                item.struttura,
                item.motivo,
                _fmt_date(item.data_prescrizione),
                _fmt_datetime(item.data_appuntamento),
                item.prescrizione,
                item.referto if item.referto else ("ANNULLATA" if item.annullata else ""),
            ]
            for col_idx, text in enumerate(values):
                cell = QtWidgets.QTableWidgetItem(text)
                if col_idx == 0 and item.id is not None:
                    cell.setData(QtCore.Qt.ItemDataRole.UserRole, item.id)
                self.tableVisite.setItem(row_idx, col_idx, cell)
        self.tableVisite.resizeColumnsToContents()

    def _selected_visita(self) -> VisitaDTO | None:
        row = self.tableVisite.currentRow()
        if row < 0:
            return None
        item = self.tableVisite.item(row, 0)
        if item is None:
            return None
        visita_id = item.data(QtCore.Qt.ItemDataRole.UserRole)
        if visita_id is None:
            return None
        return self._visite_by_id.get(int(visita_id))

    def _on_visite_solo_attesa_toggled(self, checked: bool) -> None:
        self._visite_solo_attesa = checked
        self.refresh_visite()

    def _on_visite_inserisci(self) -> None:
        if self._visite_service is None:
            return
        try:
            dialog = InserisciVisitaDialog(self._visite_service, self._config, parent=self)
        except FileNotFoundError as exc:
            logger.exception("File .ui mancante")
            QtWidgets.QMessageBox.critical(self, "Errore interfaccia", str(exc))
            return
        if dialog.exec() == QtWidgets.QDialog.DialogCode.Accepted:
            self.refresh_visite()
            self._sync_visite_csv()
            self._trigger_background_notifications("visite")

    def _on_visite_prescrizione(self) -> None:
        dto = self._selected_visita()
        if dto is None:
            QtWidgets.QMessageBox.information(self, "Selezione richiesta", "Seleziona prima una riga.")
            return
        self._open_pdf(dto.prescrizione, "prescrizioni", "Nessun file prescrizione associato a questa visita.")

    def _on_visite_referto(self) -> None:
        dto = self._selected_visita()
        if dto is None:
            QtWidgets.QMessageBox.information(self, "Selezione richiesta", "Seleziona prima una riga.")
            return
        self._open_pdf(dto.referto, "esiti", "Nessun file referto associato a questa visita.")

    def _on_visite_aggiorna(self) -> None:
        if self._visite_service is None:
            return
        dto = self._selected_visita()
        if dto is None:
            QtWidgets.QMessageBox.information(self, "Selezione richiesta", "Seleziona prima una riga da aggiornare.")
            return
        try:
            dialog = InserisciVisitaDialog(
                self._visite_service,
                self._config,
                visita_to_edit=dto,
                parent=self,
            )
        except FileNotFoundError as exc:
            logger.exception("File .ui mancante")
            QtWidgets.QMessageBox.critical(self, "Errore interfaccia", str(exc))
            return
        if dialog.exec() == QtWidgets.QDialog.DialogCode.Accepted:
            self.refresh_visite()
            self._sync_visite_csv()
            self._trigger_background_notifications("visite")

    def _on_visite_elimina(self) -> None:
        if self._visite_service is None:
            return
        dto = self._selected_visita()
        if dto is None or dto.id is None:
            QtWidgets.QMessageBox.information(self, "Selezione richiesta", "Seleziona prima una riga da eliminare.")
            return
        reply = QtWidgets.QMessageBox.question(
            self,
            "Conferma eliminazione",
            "Vuoi eliminare definitivamente la visita selezionata?",
            QtWidgets.QMessageBox.StandardButton.Yes | QtWidgets.QMessageBox.StandardButton.No,
        )
        if reply != QtWidgets.QMessageBox.StandardButton.Yes:
            return
        try:
            self._visite_service.delete_visita(dto.id)
        except Exception as exc:
            logger.exception("Errore eliminazione visita")
            QtWidgets.QMessageBox.warning(
                self,
                "Errore eliminazione",
                f"Impossibile eliminare la visita:\n{exc}",
            )
            return
        self.refresh_visite()
        self._sync_visite_csv()
