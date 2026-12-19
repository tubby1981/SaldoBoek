# Prompt: Feature toevoegen (end-to-end)

> Kopieer onderstaande prompt en vul de `[...]`-velden in.

---

Je werkt aan SaldoBoek, een Nederlandstalig PySide6-financiën programma.

**Lees eerst**: `docs/skills/saldoboek-architectuur.md` en
`docs/skills/gui-mvvm.md`. Negeer `.cursorrules`/`.CLAUDE.md` niet — ze
bevatten aanvullende projectregels.

**Taak**: [beschrijf de feature, bijv. "Budgetten per categorie instellen"]

**Werkorder (verplicht)**:
1. Core/services-laag: business logic zonder Qt-imports, geparametriseerde
   SQL met `gebruiker_id`-filter. Zo nodig nieuw migratiebestand in
   `saldoboek/migrations/` (met `migrate(conn)`-functie).
2. Service-methode in de passende service (`services/`).
3. ViewModel in `saldoboek/gui/viewmodels/` met `data_geladen`- en
   `error_occurred`-signalen.
4. View in `saldoboek/gui/views/` — uitsluitend UI, signaal/slot.
5. Validatie: `python -c "import ..."`, diagnostics, en een handmatige
   GUI-ontwerp-test (`QT_QPA_PLATFORM=offscreen` importtest).

**Join**:
- Geen `print()`, gebruik `logging`.
- Geld: geen `round()` op bedragen; hanteer het bestaande getalgedrag totdat
  de Decimal-migratie (REFACTOR-PLAN P1-3) uitgevoerd is.
- Geen wijziging aan bestaande database-kolommen zonder migratie.
- Meld aan het eind welke bestanden zijn gewijzigd en wat NIET getest is.