# Skill: SaldoBoek GUI/MVVM-ontwikkeling

> Specifieke instructies voor het bouwen en repareren van PySide6-onderdelen
> in `saldoboek/gui/`.

## Structuur

```
gui/
├── app.py              # Entry point + ThemeManager (QSettings-thema)
├── main_window.py      # Navigatie, menu, service-initialisatie
├── views/              # Één view per domein (transacties, import, ...)
├── viewmodels/         # Één ViewModel per view; signaal/slot-brug
├── widgets/            # Herbruikbare widgets (StatCard in gebruik;
│                       #  BedragLabel/CategoryComboBox/LoadingOverlay dood)
└── dialogs/            # Modal dialogen (user selection, settings)
```

## Pattern: nieuwe view + viewmodel

```python
# viewmodels/voorbeel_viewmodel.py
from PySide6.QtCore import QObject, Signal

class VoorbeeldViewModel(QObject):
    data_geladen = Signal(list)
    error_occurred = Signal(str)

    def __init__(self, service):
        super().__init__()
        self._service = service
        self._gebruiker_id = None

    def set_gebruiker_id(self, gebruiker_id):
        self._gebruiker_id = gebruiker_id

    def load(self):
        try:
            data = self._service.get_dingen(self._gebruiker_id)
            self.data_geladen.emit(data)
        except Exception as e:
            logger.exception("Laden mislukt")
            self.error_occurred.emit(str(e))
```

```python
# views/voorbeeld_view.py — ALLEEN UI
class VoorbeeldView(QWidget):
    def __init__(self, viewmodel, parent=None):
        super().__init__()
        self._viewmodel = viewmodel
        self._setup_ui()
        self._connect_signals()

    def _connect_signals(self):
        self._viewmodel.data_geladen.connect(self._render)
        self._viewmodel.error_occurred.connect(self._on_error)

    def _on_error(self, error_msg):
        self._status_label.setText(f"Fout: {error_msg}")
        self._status_label.setVisible(True)
```

Regels:
- View bouwt NOOIT zelf data; alles via het viewmodel.
- Elke zware load start `QTimer.singleShot(0, ...)` ná renderering
  (voorkomt freeze bij opstarten — zie `main_window._update_views`).
- Fouten:NOOIT stil slikken; altijd `error_occurred` + zichtbaar label.
- Lange operaties (import, rapport, grote loads) horen in een `QThread`-
  worker (zie `ReportWorker` in `reports_viewmodel.py`) — let op:
  custom `finished`-signaal mag niet `QThread.finished` shadowen;
  noem het anders (bijv. `generated`).

## Signaal-hygiëne

- `disconnect` of `WA_DeleteOnClose` + `deleteLater()` bij dialogen die
  verbinding maken met langlevende viewmodels (zie
  `LinkTransactionsDialog`-lek in `ANALYSE.md` §3.2 #9).
- Emit een KOPIE van lijsten (`list(x)`), niet de interne referentie.
- IDs altijd via `Qt.UserRole`, nooit via tekst-parsing.

## Thema's

- `ThemeManager` (app.py) beheert licht/donker via QSettings-sleutel
  `SaldoBoek/theme`. Nieuwe styling: objectNames + stylesheet, niet
  per-widget `setStyleSheet`-strings (zie duplicatie in settings_dialog).
- Bij een instellingendialoog: wijzigingen pas toepassen bij "Opslaan",
  niet bij dropdown-selectie (annuleerbaar moeten blijven).

## Bekende GUI-schulden (worklist)

Zie `docs/ANALYSE.md` §3.2 voor de geprioriteerde lijst. Reclame-bug #1
(`exec() != dialog.accepted`) is gefixt; #7 (import op main thread) en #9
(signaal-lek) zijn de volgende aangrijpunten.