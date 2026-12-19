"""
Migratie 002: Voeg 'Interne overboeking' toe en verwijder deprecated categorieën.

Dit script:
1. Voegt 'Interne overboeking' toe aan categorieen tabel (type=intern)
2. Verwijdert 'Sparen/Overboeken' en 'Overboekingen ontvangen' alleen als
   er geen transacties meer aan gekoppeld zijn
"""

import sqlite3


def migrate():
    """Voer migratie 002 uit. Wordt aangeroepen door MigrationRunner."""
    from saldoboek.core.database import DB_PATH

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    print("=" * 60)
    print("MIGRATIE 002: Interne overboeking categorie + cleanup")
    print("=" * 60)

    # Stap 1: Voeg 'Interne overboeking' toe aan categorieen tabel
    print("\n[1] 'Interne overboeking' toevoegen aan categorieen tabel...")

    cur.execute("""
        INSERT OR IGNORE INTO categorieen (naam, type, beschrijving)
        VALUES ('Interne overboeking', 'intern', 'Geldoverboeking tussen je eigen rekeningen')
    """)
    if cur.rowcount > 0:
        print(f"  Toegevoegd: {cur.rowcount} categorie")
    else:
        print("  Reeds aanwezig")

    # Stap 2: Check of deprecated categorieën nog transacties hebben
    print("\n[2] Controleren of deprecated categorieën nog transacties hebben...")

    cur.execute(
        "SELECT COUNT(*) FROM transacties WHERE categorie = 'Sparen/Overboeken'"
    )
    count_sparen = cur.fetchone()[0]
    print(f"  Sparen/Overboeken: {count_sparen} transacties")

    cur.execute(
        "SELECT COUNT(*) FROM transacties WHERE categorie = 'Overboekingen ontvangen'"
    )
    count_overboekingen = cur.fetchone()[0]
    print(f"  Overboekingen ontvangen: {count_overboekingen} transacties")

    # Stap 3: Verwijder alleen als geen transacties
    print("\n[3] Verwijder deprecated categorieën (indien leeg)...")

    deprecated_cats = []
    if count_sparen == 0:
        deprecated_cats.append("Sparen/Overboeken")
    else:
        print(f"  ⚠️  'Sparen/Overboeken' behouden ({count_sparen} transacties)")

    if count_overboekingen == 0:
        deprecated_cats.append("Overboekingen ontvangen")
    else:
        print(
            f"  ⚠️  'Overboekingen ontvangen' behouden ({count_overboekingen} transacties)"
        )

    for cat_naam in deprecated_cats:
        cur.execute("DELETE FROM categorieen WHERE naam = ?", (cat_naam,))
        print(f"  Verwijderd: {cat_naam} ({cur.rowcount} rij(en))")

    conn.commit()

    # Stap 4: Verificatie
    print("\n[4] VERIFICATIE - Huidige interne categorieën:")
    cur.execute("SELECT naam, type FROM categorieen WHERE type = 'intern'")
    for row in cur.fetchall():
        print(f"  {row}")

    conn.close()

    print("\n" + "=" * 60)
    print("MIGRATIE 002 VOLTOOID")
    print("=" * 60)
