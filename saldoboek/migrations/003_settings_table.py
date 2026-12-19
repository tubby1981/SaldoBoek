"""
Migratie 003: Voeg settings tabel toe en detecteer interne IBANs.

Dit script:
1. Maakt de settings tabel aan (idiootent, met gebruiker_id)
2. Detecteert interne IBANs uit bestaande 'Interne overboeking'-
   transacties en slaat ze per gebruiker op in de settings tabel

Eisen (zie docs/skills/upgrades-en-migraties.md):
- Idiootent: veilig om meerdere malen uit te voeren
- Commit alleen bij volledig succes
- Geen print(); gebruik logging
"""

import logging
import sqlite3

logger = logging.getLogger(__name__)


def _detecteer_interne_iban(cur, gebruiker_id):
    """Detecteer interne (SNSB) IBANs uit interne overboekingen."""
    cur.execute(
        """
        SELECT DISTINCT tegenrekening
        FROM transacties
        WHERE categorie = 'Interne overboeking'
          AND gebruiker_id = ?
          AND tegenrekening IS NOT NULL
          AND tegenrekening != ''
          AND tegenrekening NOT LIKE '%,%'
        """,
        (gebruiker_id,),
    )
    candidates = [row[0] for row in cur.fetchall() if row[0]]
    return [iban for iban in candidates if "SNSB" in iban]


def migrate():
    """Voer migratie 003 uit. Wordt aangeroepen door MigrationRunner."""
    from saldoboek.core.database import DB_PATH

    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()

        # Stap 1: Settings tabel (idiootent)
        cur.execute(
            """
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
            """
        )

        # Stap 2: gebruiker_id kolom toevoegen als die ontbreekt
        # (oude installaties met een eerdere settings-tabel)
        columns = [col[1] for col in cur.execute("PRAGMA table_info(settings)")]
        if "gebruiker_id" not in columns:
            cur.execute("ALTER TABLE settings ADD COLUMN gebruiker_id INTEGER")
            cur.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_settings_key_gebruiker "
                "ON settings(key, gebruiker_id)"
            )
            logger.info("Migratie 003: gebruiker_id kolom toegevoegd aan settings")

        # Stap 3+4: Detecteer en sla interne IBANs per gebruiker op
        gebruikers = cur.execute("SELECT id, naam FROM gebruikers").fetchall()
        logger.info("Migratie 003: %d gebruiker(s) gevonden", len(gebruikers))

        for gebruiker_id, gebruiker_naam in gebruikers:
            interne_ibans = _detecteer_interne_iban(cur, gebruiker_id)
            if not interne_ibans:
                logger.info("  Gebruiker %s: geen interne IBANs gevonden", gebruiker_naam)
                continue

            for iban in interne_ibans:
                # De eerste gevonden betaalrekening-IBAN en de tweede
                # spaarrekening-IBAN; volgorde is niet gegarandeerd, dus
                # onbekende IBANs onder een generieke sleutel opslaan.
                if "NL93" in iban:
                    sleutel = "intern.betaalrekening"
                elif "NL89" in iban:
                    sleutel = "intern.spaarrekening"
                else:
                    sleutel = "intern.overig"

                cur.execute(
                    """
                    INSERT OR REPLACE INTO settings
                        (key, value, type, description, gebruiker_id, updated_at)
                    VALUES (?, ?, 'string', ?, ?, CURRENT_TIMESTAMP)
                    """,
                    (
                        sleutel,
                        iban,
                        "IBAN voor interne overboekingen (gedetecteerd bij migratie)",
                        gebruiker_id,
                    ),
                )
                logger.info("  Gebruiker %s: %s opgeslagen", gebruiker_naam, sleutel)

        conn.commit()
        logger.info("Migratie 003 voltooid")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()