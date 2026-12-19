"""ImportViewModel - ViewModel voor transactie import."""

import logging
import os

from PySide6.QtCore import QObject, QThread, Signal

logger = logging.getLogger(__name__)


class ImportWorker(QThread):
    """Worker thread voor CSV-import; houdt de main thread vrij."""

    progress = Signal(str)
    completed = Signal(object)  # tuple (totaal, ongecategoriseerd) of int
    error = Signal(str)

    def __init__(self, service, files, gebruiker_id, account_type):
        """
        Initialiseer ImportWorker.

        Args:
            service: TransactionService instantie
            files: List van bestandspaden
            gebruiker_id: ID van de te importeren gebruiker
            account_type: 'betaalrekening' of 'spaarrekening'
        """
        super().__init__()
        self._service = service
        self._files = files
        self._gebruiker_id = gebruiker_id
        self._account_type = account_type

    def run(self):
        """Voer de import uit in de achtergrond."""
        try:
            self.progress.emit("Start met importeren...")
            resultaat = self._service.import_files(
                self._files, self._gebruiker_id, self._account_type
            )
            self.completed.emit(resultaat)
        except Exception as e:
            logger.error("Import fout: %s", e)
            self.error.emit(str(e))


class ImportViewModel(QObject):
    """
    ViewModel voor het importeren van transacties.

    Verantwoordelijk voor:
    - Selecteren van bestanden
    - Starten van import via service (in een worker thread)
    - Bijhouden van import voortgang
    - Resultaten tonen

    Signal/slot communicatie met de View.
    """

    # Signals voor communicatie met View
    import_started = Signal()
    import_progress = Signal(str)  # Status bericht
    import_finished = Signal(int, list)  # aantal, ongecategoriseerd
    import_error = Signal(str)  # Error bericht
    files_changed = Signal(list)  # Lijst van geselecteerde bestanden

    def __init__(self, transaction_service, parent=None):
        """
        Initialiseer ImportViewModel.

        Args:
            transaction_service: TransactionService instantie
            parent: Parent QObject
        """
        super().__init__(parent)
        self._service = transaction_service
        self._gebruiker_id = None
        self._selected_files = []
        self._account_type = "betaalrekening"  # betaalrekening, spaarrekening
        self._worker = None

    def set_gebruiker_id(self, gebruiker_id: int) -> None:
        """Stel de gebruiker ID in."""
        self._gebruiker_id = gebruiker_id

    def get_selected_files(self) -> list:
        """Geef de geselecteerde bestanden terug."""
        return self._selected_files.copy()

    def set_selected_files(self, files: list) -> None:
        """
        Stel de geselecteerde bestanden in.

        Args:
            files: Lijst van bestandspaden
        """
        self._selected_files = files
        self.files_changed.emit(self._selected_files)

    def add_files(self, files: list) -> None:
        """
        Voeg bestanden toe aan de selectie.

        Args:
            files: Lijst van bestandspaden om toe te voegen
        """
        for f in files:
            if f not in self._selected_files:
                self._selected_files.append(f)
        self.files_changed.emit(self._selected_files)

    def clear_files(self) -> None:
        """Wis alle geselecteerde bestanden."""
        self._selected_files = []
        self.files_changed.emit(self._selected_files)

    def has_files(self) -> bool:
        """Check of er bestanden geselecteerd zijn."""
        return len(self._selected_files) > 0

    def get_file_count(self) -> int:
        """Geef het aantal geselecteerde bestanden."""
        return len(self._selected_files)

    def start_import(self) -> None:
        """Start de import van geselecteerde bestanden (async, in worker)."""
        if not self._selected_files:
            self.import_error.emit("Geen bestanden geselecteerd")
            return

        if not self._service or not self._gebruiker_id:
            self.import_error.emit("Geen service of gebruiker ingesteld")
            return

        if self._worker is not None and self._worker.isRunning():
            self.import_error.emit("Er loopt al een import")
            return

        self.import_started.emit()

        self._worker = ImportWorker(
            self._service,
            list(self._selected_files),
            self._gebruiker_id,
            self._account_type,
        )
        self._worker.progress.connect(self.import_progress)
        self._worker.completed.connect(self._on_worker_completed)
        self._worker.error.connect(self.import_error)
        self._worker.start()

    def _on_worker_completed(self, resultaat) -> None:
        """Handle resultaat van de import-worker."""
        if isinstance(resultaat, tuple):
            totaal, ongecategoriseerd = resultaat
            self.import_finished.emit(totaal, ongecategoriseerd)
        else:
            self.import_finished.emit(resultaat, [])

    def get_file_names(self) -> list:
        """
        Geef alleen de bestandsnamen (zonder pad).

        Returns:
            Lijst van bestandsnamen
        """
        return [os.path.basename(f) for f in self._selected_files]

    def set_account_type(self, account_type: str) -> None:
        """
        Stel het account type in (betaalrekening of spaarrekening).

        Args:
            account_type: 'betaalrekening' of 'spaarrekening'
        """
        self._account_type = account_type

    def get_account_type(self) -> str:
        """Geef het ingestelde account type terug."""
        return self._account_type