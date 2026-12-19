"""
Settings Manager - Beheert applicatie-instellingen.
"""

import os
import platform
import subprocess
from pathlib import Path

import yaml


class SettingsManager:
    """Beheert applicatie-instellingen met auto-detectie en config file."""

    DEFAULT_SETTINGS = {
        "export": {
            "path": None,  # None = auto-detect
            "format": "xlsx",
        },
        "database": {
            "backup_enabled": True,
            "backup_path": None,  # None = same as export path
        },
        "ui": {
            "theme": "light",
        },
        "intern": {
            "betaalrekening": None,  # IBAN betaalrekening (NL93SNSB...)
            "spaarrekening": None,  # IBAN spaarrekening (NL89SNSB...)
        },
    }

    def __init__(self, config_dir=None):
        """
        Initialiseer SettingsManager.

        Args:
            config_dir: Pad naar config directory. None = default.
        """
        if config_dir is None:
            # Default config dir naast de saldoboek module
            self._config_dir = Path(__file__).parent.parent.parent / "config"
        else:
            self._config_dir = Path(config_dir)

        self._settings_file = self._config_dir / "settings.yaml"
        self._settings = None
        self._load_or_create()

    def _load_or_create(self):
        """Laad settings of creëer defaults."""
        if self._settings_file.exists():
            self._load()
        else:
            self._create_defaults()
            self._save()

    def _load(self):
        """Laad settings uit YAML bestand."""
        try:
            with open(self._settings_file, "r", encoding="utf-8") as f:
                loaded = yaml.safe_load(f)
                # Merge met defaults
                self._settings = self._merge_defaults(loaded)
        except Exception as e:
            print(f"Fout bij laden settings: {e}")
            self._settings = self._merge_defaults({})

    def _create_defaults(self):
        """Creëer default settings met auto-detectie."""
        documents_path = self._detect_documents_folder()
        saldoboek_folder = documents_path / "SaldoBoek"
        self._settings = {
            "export": {
                "path": str(saldoboek_folder / "Exports"),
                "format": "xlsx",
            },
            "database": {
                "backup_enabled": True,
                "backup_path": str(saldoboek_folder / "Backups"),
            },
            "ui": {
                "theme": "light",
            },
        }

    def _merge_defaults(self, loaded):
        """Merge geladen settings met defaults."""
        result = {}
        for key, default_val in self.DEFAULT_SETTINGS.items():
            if key in loaded and loaded[key]:
                result[key] = {**default_val, **loaded[key]}
            else:
                result[key] = (
                    default_val.copy() if isinstance(default_val, dict) else default_val
                )
        return result

    def _save(self):
        """Sla settings op naar YAML bestand."""
        try:
            self._config_dir.mkdir(parents=True, exist_ok=True)
            with open(self._settings_file, "w", encoding="utf-8") as f:
                yaml.safe_dump(
                    self._settings, f, default_flow_style=False, allow_unicode=True
                )
        except Exception as e:
            print(f"Fout bij opslaan settings: {e}")

    def _detect_documents_folder(self) -> Path:
        """
        Detecteer de Documents folder voor het huidige OS en locale.

        Returns:
            Path naar Documents folder
        """
        system = platform.system()

        if system == "Linux":
            return self._detect_linux_documents()
        elif system == "Windows":
            return self._detect_windows_documents()
        elif system == "Darwin":  # macOS
            return self._detect_macos_documents()
        else:
            # Fallback
            return Path.home() / "Documents"

    def _detect_linux_documents(self) -> Path:
        """Detecteer Documents folder op Linux."""
        # Probeer XDG_USER_DIRS eerst
        xdg_dirs = os.environ.get("XDG_DOCUMENTS_DIR")
        if xdg_dirs and Path(xdg_dirs).exists():
            return Path(xdg_dirs)

        # Probeer xdg-user-dir command
        try:
            result = subprocess.run(
                ["xdg-user-dir", "DOCUMENTS"],
                capture_output=True,
                text=True,
                timeout=2,
            )
            if result.returncode == 0:
                path = Path(result.stdout.strip())
                if path.exists():
                    return path
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass

        # Fallback naar NL locale check
        locale = os.environ.get("LANG", "")
        if "nl" in locale.lower():
            documents_nl = Path.home() / "Documenten"
            if documents_nl.exists():
                return documents_nl

        # Algemene fallback
        return Path.home() / "Documents"

    def _detect_windows_documents(self) -> Path:
        """Detecteer Documents folder op Windows via registry."""
        try:
            import winreg

            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders",
            )
            value, _ = winreg.QueryValueEx(key, "Personal")
            winreg.CloseKey(key)
            if value and Path(value).exists():
                return Path(value)
        except Exception:
            pass

        # Fallback
        return Path.home() / "Documents"

    def _detect_macos_documents(self) -> Path:
        """Detecteer Documents folder op macOS."""
        documents_path = Path.home() / "Documents"
        if documents_path.exists():
            return documents_path

        # Probeer osascript voor gelokaliseerde naam
        try:
            script = "POSIX path of (path to documents folder)"
            result = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True,
                text=True,
                timeout=2,
            )
            if result.returncode == 0:
                path = Path(result.stdout.strip())
                if path.exists():
                    return path
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass

        return Path.home() / "Documents"

    # Public API

    def get_export_path(self) -> Path:
        """Geef het geconfigureerde export pad."""
        path = self._settings.get("export", {}).get("path")
        if path:
            return Path(path).expanduser()
        return Path.home() / "Documents"

    def set_export_path(self, path: Path):
        """Stel het export pad in."""
        if "export" not in self._settings:
            self._settings["export"] = {}
        self._settings["export"]["path"] = str(path)
        self._save()

    def get_backup_path(self) -> Path:
        """Geef het geconfigureerde backup pad."""
        path = self._settings.get("database", {}).get("backup_path")
        if path:
            return Path(path).expanduser()
        # Fallback naar export path
        return self.get_export_path() / "SaldoBoek" / "Backups"

    def set_backup_path(self, path: Path):
        """Stel het backup pad in."""
        if "database" not in self._settings:
            self._settings["database"] = {}
        self._settings["database"]["backup_path"] = str(path)
        self._save()

    def is_backup_enabled(self) -> bool:
        """Check of backup enabled is."""
        return self._settings.get("database", {}).get("backup_enabled", True)

    def set_backup_enabled(self, enabled: bool):
        """Stel backup enabled status in."""
        if "database" not in self._settings:
            self._settings["database"] = {}
        self._settings["database"]["backup_enabled"] = enabled
        self._save()

    def get_export_format(self) -> str:
        """Geef het export formaat."""
        return self._settings.get("export", {}).get("format", "xlsx")

    def set_export_format(self, format: str):
        """Stel het export formaat in."""
        if "export" not in self._settings:
            self._settings["export"] = {}
        self._settings["export"]["format"] = format
        self._save()

    def get_detected_documents_path(self) -> Path:
        """Geef het auto-gedetecteerde Documents pad (voor referentie)."""
        return self._detect_documents_folder()

    # Interne rekeningen voor interne overboekingen

    def get_intern_ibans(self) -> dict:
        """
        Geef de interne IBANs voor interne overboekingen.

        Returns:
            Dict met 'betaalrekening' en 'spaarrekening' IBANs (of None).
        """
        return {
            "betaalrekening": self._settings.get("intern", {}).get("betaalrekening"),
            "spaarrekening": self._settings.get("intern", {}).get("spaarrekening"),
        }

    def get_all_intern_ibans(self) -> list:
        """Geef alle interne IBANs als lijst (voor validatie)."""
        ibans = []
        intern = self._settings.get("intern", {})
        if intern.get("betaalrekening"):
            ibans.append(intern["betaalrekening"])
        if intern.get("spaarrekening"):
            ibans.append(intern["spaarrekening"])
        return ibans

    def set_intern_iban(self, iban_type: str, iban: str):
        """
        Stel een interne IBAN in.

        Args:
            iban_type: 'betaalrekening' of 'spaarrekening'
            iban: Het IBAN nummer
        """
        if iban_type not in ("betaalrekening", "spaarrekening"):
            raise ValueError(f"Ongeldig iban_type: {iban_type}")
        if "intern" not in self._settings:
            self._settings["intern"] = {}
        self._settings["intern"][iban_type] = iban
        self._save()

    def is_internal_transfer(self, tegenrekening: str) -> bool:
        """
        Check of een tegenrekening een interne rekening is.

        Args:
            tegenrekening: IBAN van de tegenrekening

        Returns:
            True als het een interne rekening is.
        """
        if not tegenrekening:
            return False
        for intern_iban in self.get_all_intern_ibans():
            if intern_iban and intern_iban in tegenrekening:
                return True
        return False

    def reset_to_defaults(self):
        """Reset alle settings naar defaults."""
        self._create_defaults()
        self._save()
