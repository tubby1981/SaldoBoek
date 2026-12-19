# Prompt: Opruur- en refactorronde

> Kopieer onderstaande prompt en vul de `[...]`-velden in.

---

Je werkt aan SaldoBoek. Het actuele plan staat in `docs/REFACTOR-PLAN.md`
en de onderbouwing in `docs/ANALYSE.md`.

**Opdracht**: [P0/P1/P2-item uit het plan, of "voer Deel A uit voor ..."]

**Verplichte aanpak**:
1. Bevestig per verwijderitem met grep dat er 0 callers zijn — INCLUDING
   tests, scripts (`docs/screenshots/generate_demo_data.py`), en
   `pyproject.toml`-entrypoints.
2. Eén logische wijziging per stap; geen gemengde refactors met
   gedragswijzigingen.
3. Na elke stap: `diagnostics` op de geraakte bestanden + importtest.
4. Bij SQL-raakwerk: alleen geparametriseerde queries; `gebruiker_id`-filters
   intact laten.
5. Wijzig GEEN database-schema zonder migratiebestand.
6. Rapporteer aan het eind: wat verwijderd/veranderd, wat geverifieerd,
   wat de gebruiker handmatig moet testen (GUI-gedrag).

**Bijzondere waakzaamheid**:
- `saldoboek/data/` en database-backups NOOIT aanraken/verwijderen zolang
  het git-probleem (P0-1) niet opgelost is.
- Migraties 002/003 zijn kapot — repareren, niet overschrijven; bestaande
  gebruikers-DB's mogen niet beschadigd raken.