# Skill: Upgrades en database-migraties (SaldoBoek)

> **Hard requirement**: SaldoBoek moet altijd upgradebaar zijn naar een
> nieuwe release, zeker wanneer database-wijzigingen nodig zijn. Een
> gebruiker mag zijn database nooit verliezen of beschadigen bij een update.
> Gebruik deze skill bij ELKE wijziging aan schema, data of migraties.

## Basisprincipe

Bij het opstarten draait `run_migrations_on_startup()` (in
`saldoboek/gui/app.py`) vóór het hoofdvenster. Die runner:

1. Garandeert eerst dat het schema bestaat (via `DatabaseManager`,
   idiootent `CREATE TABLE IF NOT EXISTS`).
2. Voert alle pending migraties uit uit `saldoboek/migrations/*.py`
   (genummerd, alfabetisch), plus `builtin.py`.
3. Markeert elke succesvolle migratie in de tabel `migrations`
   (`script_name` + `applied_at`). Een migratie draait dus **maximaal één
   keer** per database.

## Verplichte eigenschappen van elke migratie

1. **Idiootent** — veilig om meerdere malen te draaien
   (`INSERT ... WHERE NOT EXISTS`, `INSERT OR IGNORE/REPLACE`, checks vóór
   `ALTER TABLE`).
2. **Alle code binnen `migrate()`** — NOOIT module-niveau side effects
   (oorzaak van de migratie-003-crash: `cur`/`conn` op module-niveau).
3. **Commit alleen bij volledig succes** — bij uitzondering:
   `conn.rollback()` + `raise`. Een gefaalde migratie mag de DB niet
   halverwege achterlaten.
4. **Logging, geen `print()`** — `logger = logging.getLogger(__name__)`.
5. **Geen hardcoded gebruikers-, IBAN- of pad-gegevens** — detecteer uit
   bestaande data of lees uit settings. (Uitzondering: bestaande
   builtin-migraties; niet aanpassen tenzij gerepareerd wordt.)
6. **Nooit een toegepaste migratie bewerken** — nieuw gedrag hoort in
   een nieuw, hoger genummerd bestand. Repareer je iets in een migratie
   die al ergens "toegepast" is, voeg dan een repair-migratie toe
   (zie voorbeeld 004).
7. **Schema-wijzigingen alleen via migratie** — nooit `ALTER TABLE` in
   applicatie-code buiten het `_migrate_if_needed`-patroon, en nooit
   bestaande kolommen hernoemen/verwijderen zonder expliciet migratiepad.

## Template voor een nieuwe migratie

Bestand: `saldoboek/migrations/NNN_korte_beschrijving.py` (NNN volgt op
het huidige hoogste nummer, nul-gevuld):

```python
"""
Migratie NNN: <wat en waarom>.

Eisen (zie docs/skills/upgrades-en-migraties.md):
- Idiootent: veilig om meerdere malen uit te voeren
- Commit alleen bij volledig succes
- Geen print(); gebruik logging
"""

import logging
import sqlite3

logger = logging.getLogger(__name__)


def migrate():
    """Voer migratie NNN uit. Wordt aangeroepen door MigrationRunner."""
    from saldoboek.core.database import DB_PATH

    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        # ... wijzigingen ...
        conn.commit()
        logger.info("Migratie NNN voltooid")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
```

- De runner detecteert bestanden via `*.py`-glob (behalve `__init__`
  en `builtin`) en markeert ze op `file.stem` — dus de bestandsnaam zónder
  `.py` is de unieke sleutel.

## Testprotocol vóór elke release (VERPLICHT)

Test ALTIJD op een **kopie**, nooit op de live-DB:

1. **Kopie van echte DB**: `cp saldob oek/data/database.db /tmp/test.db`,
   patch `saldoboek.core.database.DB_PATH`, draai de runner. Verwacht:
   alleen nieuwe migraties draaien; bestaande data intact
   (aantal rijen voor/na vergelijken).
2. **Verse DB**: leeg pad, `run_migrations_on_startup(db_path)` —
   verwacht: schema + alle migraties zonder fouten.
3. **Idempotentie**: runner een tweede keer draaien → `0 executed`.
4. **Rollback-proef** (optioneel maar aanbevolen): forceer een fout in een
   kopie-migratie en verifieer dat de DB ongewijzigd blijft.

Voorbeeld testscript staat in de commit-geschiedenis (test 1 t/m 3,
december 2026).

## Upgrade-pad voor eindgebruikers

1. Gebruiker maakt backup van `saldoboek/data/database.db` (of gebruikt
   de ingebouwde backup-functie in Instellingen).
2. Nieuwe versie installeren bovenop de oude installatie (bestanden
   vervangen, database behouden).
3. Starten: migraties draaien automatisch; de app weigert niet te starten
   als een migratie faalt — ze wordt gelogd en de app gaat wel open, maar
   zie "Bekende problemen"-beleid: een gefaalde migratie is een bug die
   gemeld en gefixt moet worden vóór de volgende release.

## Bekende valkuilen

- `DB_PATH` wordt op twee plekken gelezen: door de runner (`db_path`-param)
  en door de migratie-scripts zelf (`from ... import DB_PATH` binnen
  `migrate()`). Bij tests beide patchen, anders draait een migratie op de
  verkeerde database.
- `builtin.py` gebruikt nog `print()` en hardcoded jaargrenzen/IBANs —
  refactorplan P2; niet aanraken tenzij dat expliciet de opdracht is.
- De `settings`-tabel wordt ook door `SettingsService._ensure_settings_table`
  aangemaakt; dubbel aanmaken is prima (`IF NOT EXISTS`) maar hou de
  kolommen synchroon.