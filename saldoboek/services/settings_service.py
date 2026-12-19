"""
Settings Service - Beheert applicatie-instellingen in de database.

Deze service slaat settings op in de 'settings' tabel in de database,
met per-gebruiker isolatie voor gebruikers-specifieke settings.
"""

import json
import logging
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, Union

from saldoboek.core.database import DB_PATH

logger = logging.getLogger(__name__)


class SettingsService:
    """
    Beheert applicatie-instellingen met database als primaire opslag.

    Settings worden opgeslagen als key-value pairs met type informatie:
    - Key: namespaced met dots (bijv. 'intern.betaalrekening', 'ui.theme')
    - Value: JSON encoded voor complex types
    - Type: 'string', 'int', 'bool', 'json'
    - gebruiker_id: voor per-user settings (NULL voor globale settings)

    Er zijn twee soorten settings:
    1. Globale settings (gebruiker_id = NULL) - gelden voor iedereen
    2. Gebruiker-specifieke settings (gebruiker_id = user ID)
    """

    def __init__(self, db_path: Path = None, gebruiker_id: int = None):
        """
        Initialiseer SettingsService.

        Args:
            db_path: Pad naar database (optioneel)
            gebruiker_id: Gebruiker ID voor per-user settings (optioneel)
        """
        self.db_path = db_path or DB_PATH
        self._gebruiker_id = gebruiker_id
        self._ensure_settings_table()

    def _ensure_settings_table(self) -> None:
        """Zorg dat de settings tabel bestaat."""
        with sqlite3.connect(self.db_path) as conn:
            # Check existing columns
            cur = conn.execute("PRAGMA table_info(settings)")
            columns = [col[1] for col in cur.fetchall()]

            if not columns:
                # Table doesn't exist, create it
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS settings (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        key TEXT NOT NULL,
                        value TEXT,
                        type TEXT DEFAULT 'string',
                        description TEXT,
                        gebruiker_id INTEGER,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(key, gebruiker_id)
                    )
                """)
            else:
                # Add gebruiker_id column if missing (backwards compat)
                if "gebruiker_id" not in columns:
                    conn.execute("ALTER TABLE settings ADD COLUMN gebruiker_id INTEGER")
                    conn.execute("""
                        CREATE UNIQUE INDEX IF NOT EXISTS idx_settings_key_gebruiker
                        ON settings(key, gebruiker_id)
                    """)
            conn.commit()

    def get(self, key: str, default: Any = None, gebruiker_id: int = None) -> Any:
        """
        Haal een setting op.

        Args:
            key: De setting key (bijv. 'intern.betaalrekening')
            default: Default waarde als key niet bestaat
            gebruiker_id: Specifieke gebruiker ID (optioneel, gebruikt self._gebruiker_id als None)

        Returns:
            De setting waarde, of default als niet gevonden
        """
        effective_gebruiker_id = (
            gebruiker_id if gebruiker_id is not None else self._gebruiker_id
        )

        with sqlite3.connect(self.db_path) as conn:
            # First try user-specific setting
            if effective_gebruiker_id is not None:
                cursor = conn.execute(
                    "SELECT value, type FROM settings WHERE key = ? AND gebruiker_id = ?",
                    (key, effective_gebruiker_id),
                )
                row = cursor.fetchone()
                if row:
                    value, value_type = row
                    return self._parse_value(value, value_type, default)

            # Fallback to global setting (gebruiker_id = NULL)
            cursor = conn.execute(
                "SELECT value, type FROM settings WHERE key = ? AND gebruiker_id IS NULL",
                (key,),
            )
            row = cursor.fetchone()

            if row is None:
                return default

            value, value_type = row
            return self._parse_value(value, value_type, default)

    def _parse_value(self, value: str, value_type: str, default: Any) -> Any:
        """Parse een waarde naar het juiste type."""
        if value is None:
            return default

        try:
            if value_type == "int":
                return int(value)
            elif value_type == "bool":
                return value.lower() in ("true", "1", "yes")
            elif value_type == "json":
                return json.loads(value)
            else:  # string
                return value
        except (ValueError, json.JSONDecodeError):
            return default

    def set(
        self,
        key: str,
        value: Any,
        value_type: str = None,
        description: str = None,
        gebruiker_id: int = None,
    ) -> None:
        """
        Sla een setting op.

        Args:
            key: De setting key
            value: De waarde
            value_type: Type van de waarde ('string', 'int', 'bool', 'json'). Auto-detected als None.
            description: Optional beschrijving van de setting
            gebruiker_id: Specifieke gebruiker ID (optioneel, gebruikt self._gebruiker_id als None)
        """
        if value_type is None:
            value_type = self._detect_type(value)

        encoded_value = self._encode_value(value, value_type)
        effective_gebruiker_id = (
            gebruiker_id if gebruiker_id is not None else self._gebruiker_id
        )

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO settings (key, value, type, description, gebruiker_id, updated_at)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """,
                (key, encoded_value, value_type, description, effective_gebruiker_id),
            )
            conn.commit()

        logger.debug(
            f"Setting opgeslagen: {key} = {encoded_value} (gebruiker_id={effective_gebruiker_id})"
        )

    def _detect_type(self, value: Any) -> str:
        """Detecteer het type van een waarde."""
        if isinstance(value, bool):
            return "bool"
        elif isinstance(value, int):
            return "int"
        elif isinstance(value, (list, dict)):
            return "json"
        else:
            return "string"

    def _encode_value(self, value: Any, value_type: str) -> str:
        """Encode een waarde voor opslag."""
        if value_type == "json":
            return json.dumps(value)
        else:
            return str(value)

    def delete(self, key: str, gebruiker_id: int = None) -> bool:
        """
        Verwijder een setting.

        Args:
            key: De setting key
            gebruiker_id: Specifieke gebruiker ID (optioneel)

        Returns:
            True als de setting was verwijderd, False als deze niet bestond
        """
        effective_gebruiker_id = (
            gebruiker_id if gebruiker_id is not None else self._gebruiker_id
        )

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "DELETE FROM settings WHERE key = ? AND gebruiker_id IS ?",
                (key, effective_gebruiker_id),
            )
            conn.commit()
            return cursor.rowcount > 0

    def exists(self, key: str) -> bool:
        """Check of een setting bestaat."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT 1 FROM settings WHERE key = ?", (key,))
            return cursor.fetchone() is not None

    def get_all_keys(self, prefix: str = None) -> list:
        """
        Haal alle keys op, optioneel gefilterd op prefix.

        Args:
            prefix: Filter op keys die beginnen met deze prefix (bijv. 'intern.')

        Returns:
            List van keys
        """
        with sqlite3.connect(self.db_path) as conn:
            if prefix:
                cursor = conn.execute(
                    "SELECT key FROM settings WHERE key LIKE ? ORDER BY key",
                    (f"{prefix}%",),
                )
            else:
                cursor = conn.execute("SELECT key FROM settings ORDER BY key")
            return [row[0] for row in cursor.fetchall()]

    # Convenience methods voor interne rekeningen

    def get_intern_ibans(self, gebruiker_id: int = None) -> dict:
        """
        Geef de interne IBANs voor interne overboekingen.

        Args:
            gebruiker_id: Specifieke gebruiker ID (optioneel)

        Returns:
            Dict met 'betaalrekening' en 'spaarrekening' IBANs (of None).
        """
        return {
            "betaalrekening": self.get(
                "intern.betaalrekening", gebruiker_id=gebruiker_id
            ),
            "spaarrekening": self.get(
                "intern.spaarrekening", gebruiker_id=gebruiker_id
            ),
        }

    def get_all_intern_ibans(self, gebruiker_id: int = None) -> list:
        """
        Geef alle interne IBANs als lijst (voor validatie).

        Args:
            gebruiker_id: Specifieke gebruiker ID (optioneel)
        """
        ibans = []
        ibans_dict = self.get_intern_ibans(gebruiker_id=gebruiker_id)
        if ibans_dict.get("betaalrekening"):
            ibans.append(ibans_dict["betaalrekening"])
        if ibans_dict.get("spaarrekening"):
            ibans.append(ibans_dict["spaarrekening"])
        return ibans

    def set_intern_iban(
        self, iban_type: str, iban: str, gebruiker_id: int = None
    ) -> None:
        """
        Stel een interne IBAN in.

        Args:
            iban_type: 'betaalrekening' of 'spaarrekening'
            iban: Het IBAN nummer
            gebruiker_id: Specifieke gebruiker ID (optioneel)
        """
        if iban_type not in ("betaalrekening", "spaarrekening"):
            raise ValueError(f"Ongeldig iban_type: {iban_type}")

        description = {
            "betaalrekening": "IBAN betaalrekening voor interne overboekingen",
            "spaarrekening": "IBAN spaarrekening voor interne overboekingen",
        }.get(iban_type, "")

        self.set(
            f"intern.{iban_type}",
            iban,
            "string",
            description,
            gebruiker_id=gebruiker_id,
        )
        logger.info(
            f"Interne IBAN ingesteld: {iban_type} = {iban} (gebruiker_id={gebruiker_id})"
        )

    def is_internal_transfer(
        self, tegenrekening: str, gebruiker_id: int = None
    ) -> bool:
        """
        Check of een tegenrekening een interne rekening is.

        Args:
            tegenrekening: IBAN van de tegenrekening
            gebruiker_id: Specifieke gebruiker ID (optioneel)

        Returns:
            True als het een interne rekening is.
        """
        if not tegenrekening:
            return False

        for intern_iban in self.get_all_intern_ibans(gebruiker_id=gebruiker_id):
            if intern_iban and intern_iban in tegenrekening:
                return True
        return False

    # Andere veelgebruikte settings

    def get_theme(self, gebruiker_id: int = None) -> str:
        """Geef het huidige thema ('light' of 'dark')."""
        return self.get("ui.theme", "light", gebruiker_id=gebruiker_id)

    def set_theme(self, theme: str, gebruiker_id: int = None) -> None:
        """Stel het thema in."""
        self.set(
            "ui.theme",
            theme,
            "string",
            "UI thema (light/dark)",
            gebruiker_id=gebruiker_id,
        )

    def get_export_format(self, gebruiker_id: int = None) -> str:
        """Geef het export formaat."""
        return self.get("export.format", "xlsx", gebruiker_id=gebruiker_id)

    def set_export_format(self, format: str, gebruiker_id: int = None) -> None:
        """Stel het export formaat in."""
        self.set(
            "export.format",
            format,
            "string",
            "Export formaat (xlsx/csv)",
            gebruiker_id=gebruiker_id,
        )

    def get_backup_enabled(self, gebruiker_id: int = None) -> bool:
        """Check of backup enabled is."""
        return self.get("database.backup_enabled", True, gebruiker_id=gebruiker_id)

    def set_backup_enabled(self, enabled: bool, gebruiker_id: int = None) -> None:
        """Stel backup enabled status in."""
        self.set(
            "database.backup_enabled",
            enabled,
            "bool",
            "Backup enabled",
            gebruiker_id=gebruiker_id,
        )
