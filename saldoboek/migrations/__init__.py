"""Migratie scripts voor SaldoBoek database."""

import logging
import sqlite3
from datetime import datetime
from pathlib import Path

from saldoboek.core.database import DB_PATH
from saldoboek.migrations.builtin import migrate as builtin_migrate

logger = logging.getLogger(__name__)


class MigrationRunner:
    """Beheer database migraties."""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._ensure_migrations_table()

    def _ensure_migrations_table(self) -> None:
        """Zorg dat de migrations tabel bestaat."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS migrations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    script_name TEXT UNIQUE NOT NULL,
                    applied_at TIMESTAMP NOT NULL
                )
            """)
            conn.commit()

    def get_applied_migrations(self) -> set:
        """Geef set van reeds toegepaste migraties."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT script_name FROM migrations")
            return {row[0] for row in cursor.fetchall()}

    def mark_applied(self, script_name: str) -> None:
        """Markeer een migratie als toegepast."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO migrations (script_name, applied_at) VALUES (?, ?)",
                (script_name, datetime.now().isoformat()),
            )
            conn.commit()

    def run_pending_migrations(self) -> int:
        """Voer alle pending migrations uit."""
        applied = self.get_applied_migrations()
        migrations_dir = Path(__file__).parent

        migration_files = sorted(migrations_dir.glob("*.py"))
        migration_files = [
            f for f in migration_files if f.name not in ("__init__.py", "builtin.py")
        ]

        executed = 0
        for migration_file in migration_files:
            if migration_file.stem in applied:
                continue

            logger.info(f"Uitvoeren migratie: {migration_file.name}")
            try:
                import importlib.util

                spec = importlib.util.spec_from_file_location(
                    migration_file.stem, migration_file
                )
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)

                if hasattr(module, "migrate"):
                    module.migrate()

                self.mark_applied(migration_file.stem)
                logger.info(f"Migratie succesvol: {migration_file.name}")
                executed += 1
            except Exception as e:
                logger.error(f"Migratie gefaald {migration_file.name}: {e}")
                raise

        # Run built-in migrations
        if "builtin" not in applied:
            logger.info("Uitvoeren built-in migraties")
            try:
                builtin_migrate()
                self.mark_applied("builtin")
                executed += 1
            except Exception as e:
                logger.error(f"Built-in migratie gefaald: {e}")
                raise

        return executed


def run_migrations_on_startup():
    """Convenience functie om migrations te runnen bij startup."""
    runner = MigrationRunner(DB_PATH)
    count = runner.run_pending_migrations()

    if count > 0:
        logger.info(f"{count} migratie(s) uitgevoerd")
    else:
        logger.debug("Geen pending migrations")

    return count


# Backward compatibility
from saldoboek.migrations.builtin import run_001_fix_internal_categories

__all__ = [
    "run_migrations_on_startup",
    "MigrationRunner",
    "run_001_fix_internal_categories",
]
