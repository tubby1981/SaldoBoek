"""
Migratie 004: Garandeer de 'Interne overboeking' categorie voor alle gebruikers.

Achtergrond: migratie 002 voerde de categorie-insert oorspronkelijk uit zonder
gebruiker_id (NOT NULL), waardoor dit stilzwijgend geen effect had op
installaties waar 002 al als 'toegepast' gemarkeerd staat. Deze migratie is
idiootent en herstelt ontbreende categorieën zonder 002 te herhalen.

Eisen (zie docs/skills/upgrades-en-migraties.md):
- Idiootent: veilig om meerdere malen uit te voeren
- Commit alleen bij volledig succes
- Geen print(); gebruik logging
"""

import logging
import sqlite3

logger = logging.getLogger(__name__)

CATEGORIE = ("Interne overboeking", "intern", "Geldoverboeking tussen je eigen rekeningen")


def migrate():
    """Voer migratie 004 uit. Wordt aangeroepen door MigrationRunner."""
    from saldoboek.core.database import DB_PATH

    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()

        gebruikers = cur.execute("SELECT id, naam FROM gebruikers").fetchall()
        toegevoegd = 0
        for gebruiker_id, gebruiker_naam in gebruikers:
            bestaand = cur.execute(
                "SELECT 1 FROM categorieen WHERE naam = ? AND gebruiker_id = ?",
                (CATEGORIE[0], gebruiker_id),
            ).fetchone()
            if bestaand:
                continue
            cur.execute(
                "INSERT INTO categorieen (naam, type, beschrijving, gebruiker_id) "
                "VALUES (?, ?, ?, ?)",
                CATEGORIE + (gebruiker_id,),
            )
            toegevoegd += 1
            logger.info(
                "Migratie 004: categorie toegevoegd voor gebruiker %s", gebruiker_naam
            )

        conn.commit()
        logger.info("Migratie 004 voltooid (%d categorie(en) toegevoegd)", toegevoegd)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()