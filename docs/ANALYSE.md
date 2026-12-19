# SaldoBoek — Projectanalyse (december 2026)

> Volledige heranalyse van de codebase: architectuur, GUI, dode code en
> veiligheidskwesties. Dit document is de onderbouwing voor
> `REFACTOR-PLAN.md`.

---

## 1. Projectoverzicht

| Onderdeel | Omvang | Status |
|---|---|---|
| `core/` (database, categorization, importer, parsers) | ~1.750 regels | Functioneel, maar nog CLI-gekoppeld |
| `services/` (transaction, category, report, settings) | ~1.650 regels | Redelijk schoon, logging + parameterized queries |
| `gui/` (views, viewmodels, widgets, dialogs) | ~6.600 regels | MVVM grotendeels correct toegepast |
| `reports/` (Excel-sheets) | ~550 regels | Werkt, veel duplicatie |
| `migrations/` | ~560 regels | **003 kapot, 002 deels no-op** |
| CLI (`cli.py` + `main.py` default) | ~180rega | Outdated t.o.v. GUI |

De MVVM-scheiding (GUI → ViewModel → Service → Core) is grotendeels netjes:
views communiceren via ViewModels, er is overal `logging` i.p.v. `print()`
in de GUI-laag (enige uitzondering was `gui/app.py`, inmiddels gefixt).

---

## 2. Kritieke bevindingen (P0)

### 2.1 Financiële data in git — ✅ OPGELOST (deze sessie)
- `back-database.db` en `database.db.back20260416` (2.196 echte transacties)
  uit tracking verwijderd (`git rm --cached`, lokale bestanden intact)
- Historie herschreven met `git filter-repo` en geforceerd gepusht
  (main + tags v1.0.0–v1.3.0); `.gitignore` uitgebreid
- Restpunten: GitHub Support voor cache/fork-purge overwegen; oude
  release-assets controleren; backup-bundle `/tmp/saldoboek-pre-cleanup.bundle`
  bevat oude historie — verwijderen na verificatie

### 2.2 Migratie 003 was kapot — ✅ Gerepareerd (deze sessie)
- Vanaf regel 44 stond code op module-niveau maar refereren naar `cur`/`conn`
  (lokaal aan `migrate()`) → `NameError` bij elke poging.
- **Oplevering**: 002 en 003 herschreven (idiootent, logging, rollback bij
  fout); nieuwe migratie 004 garandeert de interne categorie; runner
  garandeert nu eerst het schema. Getest op kopie + verse DB.

### 2.3 Migratie 002 was een deeltje no-op — ✅ Gerepareerd (deze sessie)
- `INSERT OR IGNORE INTO categorieen (...)` zonder `gebruiker_id` terwijl
  de kolom `NOT NULL` is → stilzwijgend geen effect.
- **Oplevering**: 002 voegt de categorie nu per gebruiker toe; 004 herstelt
  installaties waar 002 als toegepast gemarkeerd staat.

### 2.4 GUI-bugs (nu gefixt — zie hoofdstuk 4)
- `main_window.py`: `dialog.exec() != dialog.accepted` vergelijk met signaal
  i.p.v. `DialogCode` → app sloot direct na gebruikersselectie.
- `uncategorized_view.py`: `CategorizeDialog` connectte een niet-bestaande
  `_on_category_changed` → `AttributeError` bij openen van de dialoog.
- `statistics_view.py`: `_on_error` verwees naar niet-bestaand
  `_monthly_label` → crash in de error-handler zelf.

---

## 3. GUI-analyse

### 3.1 Wat goed is
- Views bevatten (na de fixes) geen directe db-toegang meer; data-flow loopt
  via ViewModels en services.
- Signaal/slot-communicatie overal consistent.
- Foutafhandeling via `error_occurred`-signals in de meeste ViewModels.
- `QTimer.singleShot(0, ...)` voor loads na rendering (voorkomt freeze bij opstarten).

### 3.2 Bevonden problemen (prioriteit volgorde)

| # | Prioriteit | Locatie | Probleem | Status |
|---|---|---|---|---|
| 1 | 🔴 | `main_window.py` L116 | `exec() != dialog.accepted` (signaal i.p.v. code) | ✅ Gefixt |
| 2 | 🔴 | `uncategorized_view.py` L166 | `_on_category_changed` bestond niet in `CategorizeDialog` | ✅ Gefixt |
| 3 | 🔴 | `user_selection_dialog.py` | Gebruiker-ID uit weergavetekst `"Naam (id)"` geparsed; faalt op namen met `" ("` erin | ✅ Gefixt (`Qt.UserRole`) |
| 4 | 🔴 | `user_selection_dialog.py` | Directe `db_manager`-toegang in GUI (laagenschending) | ✅ Gefixt (nieuwe `UserService`) |
| 5 | 🟠 | `statistics_view.py` L398 | `_monthly_label` bestaat niet | ✅ Gefixt (statuslabel toegevoegd) |
| 6 | 🟠 | `reports_view.py` L164-174 | `os.system(f"open '{folder}'")` — shell-injectie-risico | ✅ Gefixt (`QDesktopServices`) |
| 7 | 🟠 | `import_viewmodel.py` L98-124 | Import blokkeert de main thread (UI bevriest) | ⏳ Open — worker-QThread nodig |
| 7 | 🟠 | `import_viewmodel.py` L98-124 (+ `import_view.py` L191-199) — import blokkeert de main thread (UI bevriest) | ✅ Gefixt (`ImportWorker` QThread) |
| 8 | 🟠 | `transactions_view.py` L529-542 — hardgekelde lijst inkomsten-categorieën in view (business logic + comment zegt "groen" maar kleur is rood) | ✅ Gefixt (type-map uit viewmodel) |
| 9 | 🟠 | `transactions_view.py` L866 — `LinkTransactionsDialog` disconnected nooit van viewmodel-signaal (lek + dubbele afhandeling) | ✅ Gefixt (`done()`-disconnect + deleteLater) |
| 10 | 🟡 | `reports_viewmodel.py` L16/L214 — `finished`-signaal shadowt `QThread.finished`; `cancel_generation()` werkt niet (geen event-loop) | ✅ Gefixt (`completed`-signaal; dode cancel/open-folder verwijderd) |
| 11 | 🟡 | `settings_dialog.py` L269-276 — thema direct toegepast vóór "Opslaan"; Annuleren draait niet terug | ✅ Gefixt (preview + herstel bij annuleren) |
| 12 | 🟡 | `categories_viewmodel.py` elke mutatie — volledige `load_all()` (3 DB-roundtrips) na elke mutatie | ⏳ Open |
| 13 | 🟡 | `uncategorized_view.py` L813 — view greept in `viewmodel._transactions` (private) | ✅ Gefixt (`get_transactions()`-accessor) |
| 14 | 🟢 | `uncategorized_view.py` L26/L392 | `SettingsService.is_internal_transfer()` direct in view (laagenschending, mild) | ⏳ Open |
| 15 | 🟢 | widgets/ | `BedragLabel`, `CategoryComboBox`, `LoadingOverlay` worden nergens gebruikt | ⏳ Adopteren of verwijderen |

---

## 4. Toegepaste GUI-fixes (deze sessie)

1. **`gui/main_window.py`** — vergelijking met `QDialog.DialogCode.Accepted`;
   `UserService` geïnstantieerd en doorgegeven i.p.v. `DatabaseManager`.
2. **`gui/dialogs/user_selection_dialog.py`** — ID's opgeslagen via
   `Qt.UserRole` (geen tekst-parsing meer); foutafhandeling rond laden en
   aanmaken; werkt via `UserService`.
3. **`services/user_service.py`** (nieuw) — `get_all_users()`,
   `create_user()`, `delete_user()`; GUI heeft nu geen directe db-toegang.
4. **`gui/views/uncategorized_view.py`** — `_on_category_changed` toegevoegd
   aan `CategorizeDialog` (toont de interne-overboeking-waarschuwing);
   dode/defecte versie uit `EditCategoryDialog` verwijderd.
5. **`gui/views/statistics_view.py`** — zichtbaar statuslabel voor fouten
   i.p.v. crash op niet-bestaand `_monthly_label`.
6. **`gui/views/reports_view.py`** — map openen via
   `QDesktopServices.openUrl(QUrl.fromLocalFile(...))`;
   `os.system`/`platform`-imports verwijderd.
7. **`gui/app.py`** — `print()` vervangen door `logging`.

Geverifieerd: alle bestanden parseren, imports slagen, en
`CategorizeDialog._on_category_changed` bestaat / `EditCategoryDialog`-versie
is weg (runtime-assert met `QT_QPA_PLATFORM=offscreen`).

---

## 5. Core/services-analyse (samengevat)

### Dode code (verwijderbaar — zie REFACTOR-PLAN)
- Hele map `saldoboek/parsers/` — `__init__.py` importent niet-bestaande modules; 0 callers.
- `core/models.py` (313 regels, Decimal-dataclasses) — nergens geïmporteerd.
- `config/bank_parsers.py` — verwijst naar niet-bestaande parser-methoden.
- `DatabaseManager.reload_config`, `get_user_id`, `get_transaction_by_id` — 0 callers.
- `TransactionService.get_categories_for_transaction` — 0 callers + bug
  (`self._db.gebruiker_id` bestaat niet).
- `SettingsManager`: interne-IBAN-methods, `get/set_export_format`,
  `reset_to_defaults` — 0 callers (GUI gebruikt `SettingsService`).
- `SettingsService`: `get/set_theme`, `get/set_backup_enabled`, `exists`,
  `get_all_keys` — 0 callers.
- `import_viewmodel`: `_bank_type`/`set_bank_type`, dode slots.
- `reports_viewmodel`: `output_folder_requested` + `open_output_folder` (view deed het zelf).

### Structurele problemen
- **CLI-gekoppeling in core**: `input()`/`print()`-stromen in
  `categorization.py` (6 methodes), `importer.py`
  (`handle_uncategorized_interactive`), parsers (`_ask_account_type`).
  Kapot: `create_new_category()` wordt arg-less aangeroepen op
  categorization.py L139/L330 → `TypeError` in CLI-pad.
- **Drie settings-backends**: YAML (`SettingsManager`), DB (`SettingsService`),
  QSettings (`ThemeManager`).
- **Geld als float**: schema `REAL`, parsers `astype(float)`, rapportages
  floatsommaties; storno-matching heeft `<= 0.01`-tolerantie als workaround.
  `models.py` (Decimal) was de intentie maar is nooit verbonden.
- **Kwetsbare category-update**: `update_transaction_category` op
  `(datum, omschrijving, bedrag)` i.p.v. ID.
- **Latente SQL-injectie**: `transaction_service.py` L183
  `f" LIMIT {filters['limit']}"`.
- **Encapsulatie**: services grijpen in `db._connect()` en
  `settings._settings` (private).
- **Duplicatie**: parser-helpers, recategorise-loops, kolom-autofit in 7
  sheet-bestanden, open-folder-logica op 3 plekken, `ReportGenerator` vs
  `ReportService`.
- **Categorisatie-nauwkeurigheid**: substring-match, eerste match wint;
  korte zoektermen (`ns`, `ret`, `spar`…) geven valse positieven; regels
  155-163 wijzen nog naar afgeschafte categorieën.
- **Geen `tests/`-map** terwijl `.cursorrules` dat voorschrijft.

---

## 6. Security

| Bevinding | Ernst | Actie |
|---|---|---|
| Echte DB-backups in git | 🔴 |zie §2.1| |
| Hardcoded IBANs in `migrations/builtin.py` L86 | 🟠 | Verplaats naar settings |
| `os.system` met pad-interpolatie (3 plekken) | 🟠 | GUI-plek gefixt; `report_service.open_output_folder` nog open |
| `LIMIT {…}` f-string SQL | 🟡 | Parametriseren |

Geen wachtwoorden (bewust ontwerp); alle overige queries geparametriseerd. ✅