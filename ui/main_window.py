"""Controller PyQt6 per la finestra principale ui/main.ui."""

from __future__ import annotations

import logging
from datetime import date
from pathlib import Path

from PyQt6 import QtCore, QtGui, QtWidgets

from core.config import AppConfig
from core.models import RicettaDTO
from core.notifications import load_smtp_settings, save_smtp_credentials
from core.services import FarmaciService
from ui.inserisci_ricetta_dialog import InserisciRicettaDialog
from ui.ui_loader import load_ui_safe

logger = logging.getLogger(__name__)


def _fmt_date(value: date | None) -> str:
    return value.strftime("%d/%m/%Y") if value is not None else ""


class SmtpCredentialsDialog(QtWidgets.QDialog):
    """Dialog compatto per salvare email mittente e password per le app nel file .env."""

    def __init__(self, current_user: str, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Credenziali SMTP Gmail")
        self.setMinimumWidth(420)

        layout = QtWidgets.QVBoxLayout(self)
        form = QtWidgets.QFormLayout()

        self.edit_user = QtWidgets.QLineEdit(current_user)
        self.edit_user.setPlaceholderText("es. tuoindirizzo@gmail.com")
        self.edit_password = QtWidgets.QLineEdit()
        self.edit_password.setEchoMode(QtWidgets.QLineEdit.EchoMode.Password)
        self.edit_password.setPlaceholderText("Password per le app Google (16 caratteri)")

        form.addRow("Email mittente:", self.edit_user)
        form.addRow("Password app:", self.edit_password)
        layout.addLayout(form)

        info = QtWidgets.QLabel(
            "Le credenziali vengono salvate solo nel file locale .env (escluso da Git)."
        )
        info.setStyleSheet("color: #475569; font-size: 11px;")
        info.setWordWrap(True)
        layout.addWidget(info)

        buttons = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.StandardButton.Save
            | QtWidgets.QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


class MainWindow(QtWidgets.QMainWindow):
    """Finestra principale dell'applicazione collegata a FarmaciService."""

    def __init__(
        self,
        service: FarmaciService,
        config: AppConfig,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._service = service
        self._config = config
        self._filtro_titolare: str | None = None
        self._ricette_by_id: dict[int, RicettaDTO] = {}

        ui_path = self._config.base_dir / "ui" / "main.ui"
        load_ui_safe(ui_path, self)

        self._load_images()
        self._configure_tables()
        self._init_notification_settings()
        self._connect_signals()
        self.refresh_farmaci()

    def _load_images(self) -> None:
        """Carica icona e immagini da disco (PyQt6 non usa .qrc compilati)."""
        ico_path = self._config.base_dir / "Immagini" / "Icone" / "Caduceo.ico"
        if ico_path.is_file():
            self.setWindowIcon(QtGui.QIcon(str(ico_path)))

        caduceo_path = (self._config.base_dir / "Immagini" / "Caduceo.jpg").as_posix()
        if Path(caduceo_path).is_file():
            self.frameCaduceo.setStyleSheet(f"image: url({caduceo_path});")

        logo_path = (self._config.base_dir / "Immagini" / "Logo-Jorgian-Development.png").as_posix()
        if Path(logo_path).is_file():
            self.lblLogo.setStyleSheet(f"image: url({logo_path});")

    def _configure_tables(self) -> None:
        self.tableFarmaci.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
        self.tableFarmaci.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.SingleSelection)
        self.tableFarmaci.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tableFarmaci.horizontalHeader().setStretchLastSection(True)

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
        self.comboPreavvisoGiorni.currentIndexChanged.connect(self._on_preavviso_changed)
        self.lineEditEmailNotifiche.editingFinished.connect(self._on_email_notifiche_changed)
        self.btnConfiguraEmail.clicked.connect(self._on_configura_email)
        self.btnSelezionaUtente.clicked.connect(self._on_seleziona_utente)
        self.btnInserisciRicetta.clicked.connect(self._on_inserisci_ricetta)
        self.btnVisualizzaRicetta.clicked.connect(self._on_visualizza_ricetta)
        self.btnRitirato.clicked.connect(self._on_ritirato)
        self.btnEliminaRecord.clicked.connect(self._on_elimina_record)
        self.btnModificaRecord.clicked.connect(self._on_modifica_record)
        self.btnEsci.clicked.connect(self.close)

    def refresh_farmaci(self) -> None:
        try:
            rows: list[RicettaDTO] = self._service.list_ricette(titolare=self._filtro_titolare)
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
        dialog = SmtpCredentialsDialog(current_user=current.user, parent=self)
        if dialog.exec() != QtWidgets.QDialog.DialogCode.Accepted:
            return
        try:
            save_smtp_credentials(
                env_path=env_path,
                user=dialog.edit_user.text(),
                app_password=dialog.edit_password.text(),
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

    def _on_inserisci_ricetta(self) -> None:
        try:
            dialog = InserisciRicettaDialog(self._service, self._config, parent=self)
        except FileNotFoundError as exc:
            logger.exception("File .ui mancante")
            QtWidgets.QMessageBox.critical(self, "Errore interfaccia", str(exc))
            return
        if dialog.exec() == QtWidgets.QDialog.DialogCode.Accepted:
            self.refresh_farmaci()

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

    def _on_visualizza_ricetta(self) -> None:
        dto = self._selected_ricetta()
        if dto is None:
            QtWidgets.QMessageBox.information(self, "Selezione richiesta", "Seleziona prima una riga.")
            return
        raw_pdf = dto.ricetta.strip()
        if not raw_pdf:
            QtWidgets.QMessageBox.information(self, "PDF non presente", "Nessun file ricetta associato a questa riga.")
            return
        candidate = Path(raw_pdf)
        if not candidate.is_absolute():
            candidate = self._config.pdf_dir / "prescrizioni" / raw_pdf
        if not candidate.is_file():
            QtWidgets.QMessageBox.warning(self, "File non trovato", f"File PDF non trovato:\n{candidate}")
            return
        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(candidate)))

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
