"""
Migratie 003: Voeg settings tabel toe en migreer interne IBANs.

Dit script:
1. Maakt de settings tabel aan
2. Detecteert interne IBANs uit bestaande transacties
3. Slaat ze op in de database
"""

import json
import sqlite3


def migrate():
    """Voer migratie 003 uit. Wordt aangeroepen door MigrationRunner."""
    from saldoboek.core.database import DB_PATH

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    print("=" * 60)
    print("MIGRATIE 003: Settings tabel en interne IBANs")
    print("=" * 60)

    # Stap 1: Maak settings tabel (met gebruiker_id voor per-user settings)
    print("\n[1] Settings tabel aanmaken...")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT NOT NULL,
            value TEXT,
            type TEXT DEFAULT 'string',
            description TEXT,
            gebruiker_id INTEGER,  -- NULL voor globale settings
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(key, gebruiker_id)
        )
    """)
    print("  Settings tabel aangemaakt/verified")

    # Stap 2: Check of gebruiker_id kolom al bestaat en voeg toe als dat niet zo is


print("\n[2] Controleren of gebruiker_id kolom bestaat...")
cur.execute("PRAGMA table_info(settings)")
columns = [col[1] for col in cur.fetchall()]
if "gebruiker_id" not in columns:
    print("  gebruiker_id kolom ontbreekt, toevoegen...")
    cur.execute("ALTER TABLE settings ADD COLUMN gebruiker_id INTEGER")
    # Maak de unique constraint
    cur.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_settings_key_gebruiker ON settings(key, gebruiker_id)"
    )
    print("  Kolom toegevoegd")
else:
    print("  Kolom already exists")

# Stap 3: Haal alle gebruikers op
print("\n[3] Gebruikers ophalen...")
cur.execute("SELECT id, naam FROM gebruikers")
gebruikers = cur.fetchall()
print(f"  {len(gebruikers)} gebruiker(s) gevonden")

# Stap 4: Detecteer interne IBANs per gebruiker
print("\n[4] Interne IBANs detecteren per gebruiker...")

for gebruiker_id, gebruiker_naam in gebruikers:
    print(f"\n  Gebruiker: {gebruiker_naam} (ID: {gebruiker_id})")

    # Haal alle unieke tegenrekeningen van Interne overboeking transacties voor deze gebruiker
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
    candidate_ibans = [row[0] for row in cur.fetchall() if row[0]]

    # Filter alleen SNSB IBANs
    internal_ibans = [iban for iban in candidate_ibans if "SNSB" in iban]

    print(f"    Gevonden {len(internal_ibans)} SNSB IBAN(s)")
    for iban in internal_ibans:
        print(f"      - {iban}")

    # Bepaal betaalrekening en spaarrekening
    betaalrekening = None
    spaarrekening = None

    for iban in internal_ibans:
        if "NL93" in iban:
            betaalrekening = iban
        elif "NL89" in iban:
            spaarrekening = iban

    # Stap 5: Sla interne IBANs op per gebruiker
    print(f"\n  Opslaan voor gebruiker {gebruiker_id}...")

    if betaalrekening:
        cur.execute(
            """
            INSERT OR REPLACE INTO settings (key, value, type, description, gebruiker_id, updated_at)
            VALUES ('intern.betaalrekening', ?, 'string', 'IBAN betaalrekening voor interne overboekingen', ?, CURRENT_TIMESTAMP)
        """,
            (betaalrekening, gebruiker_id),
        )
        print(f"    Betaalrekening: {betaalrekening}")

    if spaarrekening:
        cur.execute(
            """
            INSERT OR REPLACE INTO settings (key, value, type, description, gebruiker_id, updated_at)
            VALUES ('intern.spaarrekening', ?, 'string', 'IBAN spaarrekening voor interne overboekingen', ?, CURRENT_TIMESTAMP)
        """,
            (spaarrekening, gebruiker_id),
        )
        print(f"    Spaarrekening: {spaarrekening}")

    if not betaalrekening and not spaarrekening:
        print(f"    Geen interne IBANs gevonden")

# Stap 6: Verificatie
print("\n[6] VERIFICATIE - Huidige settings:")
cur.execute(
    "SELECT key, value, gebruiker_id FROM settings WHERE key LIKE 'intern.%' ORDER BY gebruiker_id"
)
for row in cur.fetchall():
    print(f"  {row[0]}: {row[1]} (gebruiker_id: {row[2]}")

conn.commit()
conn.close()

print("\n" + "=" * 60)
print("MIGRATIE 003 VOLTOOID")
print("=" * 60)
