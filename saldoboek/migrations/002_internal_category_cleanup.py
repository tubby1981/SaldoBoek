"""
Migratie 002: Voeg 'Interne overboeking' toe per gebruiker en ruim
verouderde categorieën op.

Dit script:
1. Voegt 'Interne overboeking' (type=intern) toe aan categorieen voor
   elke gebruiker die deze nog niet heeft
2. Verwijdert 'Sparen/Overboeken' en 'Overboekingen ontvangen' alleen
   als er geen transacties meer aan gekoppeld zijn

Eisen (zie docs/skills/upgrades-en-migraties.md):
- Idiootent: veilig om meerdere malen uit te voeren
- Commit alleen bij volledig succes
- Geen print(); gebruik logging
"""

import logging
import sqlite3

logger = logging.getLogger(__name__)

NIEUWE_CATEGORIE = ("Interne overboeking", "intern", "Geldoverboeking tussen je eigen rekeningen")
DEPRECATED_CATEGORIEN = ("Sparen/Overboeken", "Overboekingen ontvangen")


def migrate():
    """Voer migratie 002 uit. Wordt aangeroepen door MigrationRunner."""
    from saldoboek.core.database import DB_PATH

    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()

        # Stap 1: Voeg 'Interne overboeking' toe per gebruiker
        logger.info("Migratie 002: interne categorie toevoegen per gebruiker")
        gebruikers = cur.execute("SELECT id FROM gebruikers").fetchall()
        for (gebruiker_id,) in gebruikers:
            bestaand = cur.execute(
                "SELECT 1 FROM categorieen WHERE naam = ? AND gebruiker_id = ?",
                (NIEUWE_CATEGORIE[0], gebruiker_id),
            ).fetchone()
            if bestaand:
                continue
            cur.execute(
                "INSERT INTO categorieen (naam, type, beschrijving, gebruiker_id) "
                "VALUES (?, ?, ?, ?)",
                NIEUWE_CATEGORIE + (gebruiker_id,),
            )
            logger.info("  Categorie toegevoegd voor gebruiker %d", gebruiker_id)

        # Stap 2: Verwijder verouderde categorieën alleen als ze leeg zijn
        for cat_naam in DEPRECATED_CATEGORIEN:
            aantal = cur.execute(
                "SELECT COUNT(*) FROM transacties WHERE categorie = ?",
                (cat_naam,),
            ).fetchone()[0]
            if aantal > 0:
                logger.warning(
                    "  '%s' behouden (%d transacties gekoppeld)", cat_naam, aantal
                )
                continue
            cur.execute(
                "DELETE FROM categorieen WHERE naam = ?", (cat_naam,)
            )
            if cur.rowcount:
                logger.info("  Verwijderd: '%s' (%d rij(en))", cat_naam, cur.rowcount)

        conn.commit()
        logger.info("Migratie 002 voltooid")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()