"""
Built-in migratie scripts voor SaldoBoek.

Deze migraties worden automatisch uitgevoerd bij app startup
en bijgehouden in de 'migrations' tabel.
"""

import logging
import sqlite3
from pathlib import Path

logger = logging.getLogger(__name__)


def migrate() -> None:
    """
    Voer migratie 001 uit. Wordt aangeroepen door MigrationRunner.
    """
    _run_001_fix_internal_categories()


def _run_001_fix_internal_categories() -> None:
    """
    Migratie 001: Interne overboekingen categorie fix.

    Dit script:
    1. Verplaatst "Sparen/Overboeken" naar "Interne overboeking"
    2. Analyseert "Overboekingen ontvangen" op echte interne vs. externe
    3. Verplaatst echte interne naar "Interne overboeking"
    4. Hercategoriseert externe (geen match) naar "Overig inkomsten"
    """
    from saldoboek.core.database import DB_PATH

    db_path = DB_PATH

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    print("=" * 60)
    print("MIGRATIE 001: Interne Overboekingen Categorie Fix")
    print("=" * 60)

    # Stap 1: Check huidige situatie
    print("\n[1] Huidige situatie analyseren...")

    cur.execute("""
        SELECT categorie,
               SUM(CASE WHEN bedrag > 0 THEN bedrag ELSE 0 END) as inkomsten,
               SUM(CASE WHEN bedrag < 0 THEN ABS(bedrag) ELSE 0 END) as uitgaven,
               COUNT(*) as aantal
        FROM transacties
        WHERE datum >= '2025-01-01' AND datum <= '2025-12-31'
          AND (categorie = 'Sparen/Overboeken' OR categorie = 'Overboekingen ontvangen')
        GROUP BY categorie
    """)
    results = cur.fetchall()

    print("\n  Categorie              | Inkomsten    | Uitgaven     | Aantal")
    print("  " + "-" * 60)
    for cat, inko, uit, aantal in results:
        print(f"  {cat:<22} | €{inko:>10.2f} | €{uit:>10.2f} | {aantal}")

    # Stap 2: Update "Sparen/Overboeken" -> "Interne overboeking"
    print("\n[2] 'Sparen/Overboeken' updaten naar 'Interne overboeking'...")

    cur.execute("""
        UPDATE transacties
        SET categorie = 'Interne overboeking'
        WHERE categorie = 'Sparen/Overboeken'
    """)
    sparent_count = cur.rowcount
    print(f"  {sparent_count} transacties bijgewerkt")

    # Stap 3: Analyseer "Overboekingen ontvangen"
    print("\n[3] 'Overboekingen ontvangen' analyseren...")

    cur.execute("""
        SELECT id, datum, bedrag, rekening, tegenrekening, omschrijving
        FROM transacties
        WHERE categorie = 'Overboekingen ontvangen'
        ORDER BY datum
    """)
    overboekingen = cur.fetchall()

    # Interne rekeningen herkennen
    interne_iban_prefixes = ["NL89SNSB0964011522", "NL93SNSB0918958636"]

    truly_internal = []
    possibly_external = []

    for tx in overboekingen:
        tx_id, datum, bedrag, rekening, tegenrekening, omschrijving = tx
        is_internal = False

        # Check of tegenrekening intern is
        if tegenrekening and any(
            prefix in tegenrekening for prefix in interne_iban_prefixes
        ):
            is_internal = True

        # Check of omschrijving wijst op interne overboeking
        if any(
            keyword in omschrijving.lower()
            for keyword in ["spaar", "overboeking", "intern"]
        ):
            is_internal = True

        if is_internal:
            truly_internal.append(tx)
        else:
            possibly_external.append(tx)

    print(f"\n  Transacties die WAARSCHIJNLIJK intern zijn: {len(truly_internal)}")
    for tx in truly_internal:
        print(f"    ID:{tx[0]} | {tx[1]} | €{tx[2]:+.2f} | {tx[3]}")

    print(f"\n  Transacties die MOGELIJK EXTERN zijn:")
    for tx in possibly_external:
        print(f"    ID:{tx[0]} | {tx[1]} | €{tx[2]:+.2f} | {tx[3]}")

    # Stap 4: Update truly internal ones
    print("\n[4] Interne overboekingen bijwerken...")

    internal_ids = [tx[0] for tx in truly_internal]
    if internal_ids:
        placeholders = ",".join("?" * len(internal_ids))
        cur.execute(
            f"""
            UPDATE transacties
            SET categorie = 'Interne overboeking'
            WHERE id IN ({placeholders})
        """,
            internal_ids,
        )
        print(
            f"  {len(internal_ids)} transacties bijgewerkt naar 'Interne overboeking'"
        )

    # Stap 5: Hercategoriseer mogelijk externe naar "Overig inkomsten"
    print("\n[5] Externe inkomsten hercategoriseren naar 'Overig inkomsten'...")

    external_ids = [tx[0] for tx in possibly_external]
    if external_ids:
        placeholders = ",".join("?" * len(external_ids))
        cur.execute(
            f"""
            UPDATE transacties
            SET categorie = 'Overig inkomsten'
            WHERE id IN ({placeholders})
        """,
            external_ids,
        )
        print(f"  {len(external_ids)} transacties bijgewerkt naar 'Overig inkomsten'")

    # Stap 6: Commit en verify
    print("\n[6] Wijzigingen opslaan...")
    conn.commit()

    # Stap 7: Verificatie
    print("\n[7] VERIFICATIE - Nieuwe totalen:")

    cur.execute("""
        SELECT categorie,
               SUM(CASE WHEN bedrag > 0 THEN bedrag ELSE 0 END) as inkomsten,
               SUM(CASE WHEN bedrag < 0 THEN ABS(bedrag) ELSE 0 END) as uitgaven,
               COUNT(*) as aantal
        FROM transacties
        WHERE datum >= '2025-01-01' AND datum <= '2025-12-31'
        GROUP BY categorie
        ORDER BY categorie
    """)
    results = cur.fetchall()

    print("\n  Categorie              | Inkomsten    | Uitgaven     | Aantal")
    print("  " + "-" * 60)
    for cat, inko, uit, aantal in results:
        if inko > 0 or uit > 0:
            print(f"  {cat:<22} | €{inko:>10.2f} | €{uit:>10.2f} | {aantal}")

    # Bereken totaal intern
    cur.execute("""
        SELECT
            SUM(CASE WHEN bedrag > 0 THEN bedrag ELSE 0 END) as inkomsten,
            SUM(CASE WHEN bedrag < 0 THEN ABS(bedrag) ELSE 0 END) as uitgaven
        FROM transacties
        WHERE datum >= '2025-01-01' AND datum <= '2025-12-31'
          AND categorie = 'Interne overboeking'
    """)
    intern_result = cur.fetchone()
    intern_in = intern_result[0] or 0
    intern_uit = intern_result[1] or 0

    print(f"\n  INTERNE OVERBOEKINGEN:")
    print(f"    Inkomsten: €{intern_in:.2f}")
    print(f"    Uitgaven: €{intern_uit:.2f}")
    print(f"    Verschil: €{intern_in - intern_uit:.2f}")

    if abs(intern_in - intern_uit) < 0.01:
        print(
            "    ✅ VERSCHIL IS 0 - Interne overboekingen zijn nu correct gebalanceerd!"
        )
    else:
        print(
            f"    ⚠️  VERSCHIL: €{intern_in - intern_uit:.2f} - er zijn nog niet-gematchte transacties"
        )

    conn.close()

    print("\n" + "=" * 60)
    print("MIGRATIE 001 VOLTOOID")
    print("=" * 60)


# Backward compatibility alias
run_001_fix_internal_categories = _run_001_fix_internal_categories
