"""
SettingsDialog - Dialoog voor het beheren van applicatie-instellingen.
"""

import logging
from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from saldoboek.gui.app import ThemeManager
from saldoboek.services.settings_service import SettingsService

logger = logging.getLogger(__name__)


class SettingsDialog(QDialog):
    """
    Dialoog voor het beheren van applicatie-instellingen.

    Opties:
    - Interne IBANs voor interne overboekingen (per gebruiker)
    - Thema
    - Export instellingen
    """

    settings_changed = Signal()

    def __init__(self, parent=None, gebruiker_id=None, settings_manager=None):
        """
        Initialiseer SettingsDialog.

        Args:
            parent: Parent widget
            gebruiker_id: ID van de huidige gebruiker (voor per-user settings)
            settings_manager: Optioneel SettingsManager voor folders etc.
        """
        super().__init__(parent)
        self._gebruiker_id = gebruiker_id
        self._yaml_settings = settings_manager  # Voor folders etc.
        self._db_settings = SettingsService(gebruiker_id=gebruiker_id)
        self._setup_ui()
        self._load_settings()

    def _setup_ui(self):
        """Bouwt de UI op."""
        self.setWindowTitle("Instellingen")
        self.setMinimumSize(500, 400)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        # Kleuren voor light/dark mode
        is_dark = ThemeManager.is_dark_mode()
        text_color = "#E5E7EB" if is_dark else "#4B5563"
        muted_color = "#9CA3AF" if is_dark else "#6B7280"
        frame_bg = "#2D2D2D" if is_dark else "#F3F4F6"
        input_bg = "#404040" if is_dark else "#FFFFFF"
        input_color = "#FFFFFF" if is_dark else "#000000"

        # Interne rekeningen sectie
        intern_frame = QFrame()
        intern_frame.setObjectName("section_intern")
        intern_frame.setFrameShape(QFrame.StyledPanel)
        if is_dark:
            intern_frame.setStyleSheet(
                f"background-color: {frame_bg}; border-radius: 4px; padding: 5px;"
            )
        intern_layout = QVBoxLayout(intern_frame)
        intern_layout.setContentsMargins(10, 10, 10, 10)

        intern_title = QLabel("<b>Interne Rekeningen</b>")
        intern_title.setStyleSheet(f"color: {text_color};")
        intern_layout.addWidget(intern_title)

        intern_desc = QLabel(
            "IBANs van je eigen rekeningen voor automatische herkenning "
            "van interne overboekingen."
        )
        intern_desc.setStyleSheet(f"color: {muted_color}; font-size: 11px;")
        intern_desc.setWordWrap(True)
        intern_layout.addWidget(intern_desc)

        form_layout = QFormLayout()
        form_layout.setSpacing(10)

        # Betaalrekening
        self._betaalrekening_input = QLineEdit()
        self._betaalrekening_input.setPlaceholderText("NL93SNSB...")
        self._betaalrekening_input.setMinimumWidth(250)
        self._betaalrekening_input.setStyleSheet(
            f"background-color: {input_bg}; color: {input_color}; "
            "border: 1px solid #555555; border-radius: 3px; padding: 8px; "
            "min-height: 30px;"
        )
        form_layout.addRow("Betaalrekening:", self._betaalrekening_input)

        # Spaarrekening
        self._spaarrekening_input = QLineEdit()
        self._spaarrekening_input.setPlaceholderText("NL89SNSB...")
        self._spaarrekening_input.setMinimumWidth(250)
        self._spaarrekening_input.setStyleSheet(
            f"background-color: {input_bg}; color: {input_color}; "
            "border: 1px solid #555555; border-radius: 3px; padding: 8px; "
            "min-height: 30px;"
        )
        form_layout.addRow("Spaarrekening:", self._spaarrekening_input)

        intern_layout.addLayout(form_layout)

        intern_help = QLabel(
            "💡 Tip: Interne overboekingen tussen deze rekeningen worden "
            "automatisch herkend."
        )
        intern_help.setStyleSheet(f"color: {muted_color}; font-size: 10px;")
        intern_help.setWordWrap(True)
        intern_layout.addWidget(intern_help)

        layout.addWidget(intern_frame)

        # Thema sectie
        theme_frame = QFrame()
        theme_frame.setObjectName("section_theme")
        theme_frame.setFrameShape(QFrame.StyledPanel)
        if is_dark:
            theme_frame.setStyleSheet(
                f"background-color: {frame_bg}; border-radius: 4px; padding: 5px;"
            )
        theme_layout = QVBoxLayout(theme_frame)
        theme_layout.setContentsMargins(10, 10, 10, 10)

        theme_title = QLabel("<b>Uiterlijk</b>")
        theme_title.setStyleSheet(f"color: {text_color};")
        theme_layout.addWidget(theme_title)

        theme_form = QFormLayout()
        theme_form.setSpacing(10)

        self._theme_combo = QComboBox()
        self._theme_combo.addItems(["Licht", "Donker", "Automatisch (systeem)"])
        self._theme_combo.setStyleSheet(
            f"background-color: {input_bg}; color: {input_color}; "
            "border: 1px solid #555555; border-radius: 3px; padding: 4px;"
        )
        self._theme_combo.currentIndexChanged.connect(self._on_theme_changed)
        theme_form.addRow("Thema:", self._theme_combo)

        theme_layout.addLayout(theme_form)
        layout.addWidget(theme_frame)

        # Export sectie
        export_frame = QFrame()
        export_frame.setObjectName("section_export")
        export_frame.setFrameShape(QFrame.StyledPanel)
        if is_dark:
            export_frame.setStyleSheet(
                f"background-color: {frame_bg}; border-radius: 4px; padding: 5px;"
            )
        export_layout = QVBoxLayout(export_frame)
        export_layout.setContentsMargins(10, 10, 10, 10)

        export_title = QLabel("<b>Export</b>")
        export_title.setStyleSheet(f"color: {text_color};")
        export_layout.addWidget(export_title)

        export_form = QFormLayout()
        export_form.setSpacing(10)

        self._export_format_combo = QComboBox()
        self._export_format_combo.addItems(["xlsx", "csv"])
        self._export_format_combo.setStyleSheet(
            f"background-color: {input_bg}; color: {input_color}; "
            "border: 1px solid #555555; border-radius: 3px; padding: 4px;"
        )
        export_form.addRow("Bestandsformaat:", self._export_format_combo)

        export_layout.addLayout(export_form)

        # Export folder
        self._export_folder_input = QLineEdit()
        self._export_folder_input.setPlaceholderText("/pad/naar/exports")
        self._export_folder_input.setMinimumWidth(250)
        self._export_folder_input.setStyleSheet(
            f"background-color: {input_bg}; color: {input_color}; "
            "border: 1px solid #555555; border-radius: 3px; padding: 8px; "
            "min-height: 30px;"
        )

        folder_btn_layout = QHBoxLayout()
        folder_btn_layout.addWidget(self._export_folder_input)
        self._browse_btn = QPushButton("...")
        self._browse_btn.setFixedWidth(40)
        self._browse_btn.setStyleSheet(
            f"background-color: {input_bg}; color: {input_color}; "
            "border: 1px solid #555555; border-radius: 3px; padding: 8px; "
            "min-height: 30px;"
        )
        self._browse_btn.clicked.connect(self._on_browse_export_folder)
        folder_btn_layout.addWidget(self._browse_btn)

        export_form.addRow("Export folder:", folder_btn_layout)

        export_layout.addLayout(export_form)
        layout.addWidget(export_frame)

        layout.addStretch()

        # Buttons
        button_layout = QHBoxLayout()

        self._cancel_btn = QPushButton("Annuleren")
        self._cancel_btn.setStyleSheet(
            f"background-color: {input_bg}; color: {input_color}; "
            "border: 1px solid #555555; border-radius: 3px; padding: 6px 16px;"
        )
        self._cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self._cancel_btn)

        button_layout.addStretch()

        self._save_btn = QPushButton("Opslaan")
        self._save_btn.setDefault(True)
        self._save_btn.setStyleSheet(
            "background-color: #3B82F6; color: white; "
            "border: none; border-radius: 3px; padding: 6px 16px;"
        )
        self._save_btn.clicked.connect(self._on_save)
        button_layout.addWidget(self._save_btn)

        layout.addLayout(button_layout)

    def _load_settings(self):
        """Laad huidige settings."""
        # Interne IBANs (per gebruiker)
        ibans = self._db_settings.get_intern_ibans()
        if ibans.get("betaalrekening"):
            self._betaalrekening_input.setText(ibans["betaalrekening"])
        if ibans.get("spaarrekening"):
            self._spaarrekening_input.setText(ibans["spaarrekening"])

        # Thema
        theme = ThemeManager.get_theme()
        theme_map = {"light": 0, "dark": 1, "auto": 2}
        self._theme_combo.setCurrentIndex(theme_map.get(theme, 2))

        # Export formaat
        export_format = self._db_settings.get_export_format()
        self._export_format_combo.setCurrentText(export_format)

        # Export folder (uit YAML settings)
        if self._yaml_settings:
            export_path = self._yaml_settings.get_export_path()
            self._export_folder_input.setText(str(export_path))

    def _on_theme_changed(self, index):
        """Preview het thema bij dropdown-selectie (sla NIET op).

        De keuze wordt pas definitief in _on_save via ThemeManager.set_theme;
        bij annuleren herstelt done() het opgeslagen thema.
        """
        theme_map = {0: "light", 1: "dark", 2: "auto"}
        theme = theme_map.get(index, "auto")
        ThemeManager.apply_preview(theme)

        # Herbuild UI met nieuwe kleuren - forceer complete reset
        self._rebuild_ui_for_theme()

    def done(self, result):
        """Bij annuleren/sluiten zonder opslaan: herstel het opgeslagen thema."""
        if result != QDialog.DialogCode.Accepted:
            ThemeManager.apply_preview(ThemeManager.get_theme())
        super().done(result)

    def _preview_is_dark(self):
        """Bepaal of de huidige (thema)-selectie dark mode betekent."""
        theme_map = {0: "light", 1: "dark", 2: "auto"}
        theme = theme_map.get(self._theme_combo.currentIndex(), "auto")
        if theme == "dark":
            return True
        if theme == "light":
            return False
        return ThemeManager._is_system_dark_mode()

    def _rebuild_ui_for_theme(self):
        """Herbouw UI elementen met de kleuren van de themaselectie."""
        is_dark = self._preview_is_dark()
        text_color = "#E5E7EB" if is_dark else "#4B5563"
        muted_color = "#9CA3AF" if is_dark else "#6B7280"
        frame_bg = "#2D2D2D" if is_dark else "#F3F4F6"
        input_bg = "#404040" if is_dark else "#FFFFFF"
        input_color = "#FFFFFF" if is_dark else "#000000"

        # Dialoog achtergrond - clear eerst
        self.setStyleSheet("")
        self.setStyleSheet(f"background-color: {'#2D2D2D' if is_dark else '#FFFFFF'};")

        # Update alle children widgets met object name matching
        for frame in self.findChildren(QFrame):
            if frame.objectName().startswith("section_"):
                frame.setStyleSheet("")
                frame.setStyleSheet(
                    f"background-color: {frame_bg}; border-radius: 4px; padding: 5px;"
                )

        for label in self.findChildren(QLabel):
            if label.text().startswith("<b>"):
                label.setStyleSheet(f"color: {text_color};")
            else:
                label.setStyleSheet(f"color: {muted_color}; font-size: 11px;")

        for inp in self.findChildren(QLineEdit):
            # Clear en re-apply om stacking te voorkomen
            inp.setStyleSheet("")
            inp.setStyleSheet(
                f"background-color: {input_bg}; color: {input_color}; "
                "border: 1px solid #555555; border-radius: 3px; padding: 6px;"
            )

        for combo in self.findChildren(QComboBox):
            combo.setStyleSheet("")
            combo.setStyleSheet(
                f"background-color: {input_bg}; color: {input_color}; "
                "border: 1px solid #555555; border-radius: 3px; padding: 4px;"
            )

        if hasattr(self, "_cancel_btn"):
            self._cancel_btn.setStyleSheet("")
            self._cancel_btn.setStyleSheet(
                f"background-color: {input_bg}; color: {input_color}; "
                "border: 1px solid #555555; border-radius: 3px; padding: 6px 16px;"
            )
        if hasattr(self, "_browse_btn"):
            self._browse_btn.setStyleSheet("")
            self._browse_btn.setStyleSheet(
                f"background-color: {input_bg}; color: {input_color}; "
                "border: 1px solid #555555; border-radius: 3px; padding: 6px;"
            )

        self.update()

    def _on_save(self):
        """Handle save button."""
        # Valideer IBANs
        betaal = self._betaalrekening_input.text().strip()
        sparen = self._spaarrekening_input.text().strip()

        if betaal and not betaal.startswith("NL"):
            QMessageBox.warning(
                self,
                "Ongeldig IBAN",
                "Betaalrekening moet beginnen met 'NL'.",
            )
            return

        if sparen and not sparen.startswith("NL"):
            QMessageBox.warning(
                self,
                "Ongeldig IBAN",
                "Spaarrekening moet beginnen met 'NL'.",
            )
            return

        # Sla interne IBANs op in database
        if betaal:
            self._db_settings.set_intern_iban("betaalrekening", betaal)
        else:
            self._db_settings.delete("intern.betaalrekening")

        if sparen:
            self._db_settings.set_intern_iban("spaarrekening", sparen)
        else:
            self._db_settings.delete("intern.spaarrekening")

        # Thema opslaan via ThemeManager (QSettings) en direct toepassen
        theme_map = {0: "light", 1: "dark", 2: "auto"}
        theme = theme_map.get(self._theme_combo.currentIndex(), "auto")
        ThemeManager.set_theme(theme, app=QApplication.instance())

        # Export formaat opslaan in database
        self._db_settings.set_export_format(self._export_format_combo.currentText())

        # Export folder opslaan in YAML
        if self._yaml_settings:
            folder = self._export_folder_input.text().strip()
            if folder:
                self._yaml_settings.set_export_path(folder)

        self.settings_changed.emit()
        self.accept()

        logger.info("Settings opgeslagen")

    def _on_browse_export_folder(self):
        """Open folder picker voor export folder."""
        folder = QFileDialog.getExistingDirectory(
            self,
            "Selecteer export folder",
            self._export_folder_input.text() or str(Path.home()),
        )
        if folder:
            self._export_folder_input.setText(folder)
