# SaldoBoek — Refactor- en Opruimplan

Onderbouwing en grep-bewijs staan in `ANALYSE.md`. Prioriteiten: P0 = direct,
P1 = deze sprint, P2 = volgende, P3 = wanneer tijd.

---

## Deel A — "Kan weg" (verwijderen is veilig)

### Bestanden (P1)

| Pad | Reden | Bewijs |
|---|---|---|
| `saldoboek/parsers/` (hele map) | `__init__.py` importent niet-bestaande `.sns_parser`/`.rabo_parser` → `ModuleNotFoundError`; echtparsers staan in `core/parsers/` | grep `saldoboek\.parsers` → 0 callers |
| `saldoboek/core/models.py` | Decimal-dataclasses nooit verbonden | grep `models import` → 0 callers (beslissen: alsnog adopteren vs. verwijderen; aanbeveling: **behouden** bij Decimal-migratie P1-3) |
| `saldoboek/config/bank_parsers.py` | Verwijst naar niet-bestaande methoden; enige "gebruik" is dode fallback in `importer.py` L37-40 | zie hieronder |
| `saldoboek/core/data/database.db` | Leeg artefact, git-getrackt | `git ls-files` + 0 rijen |

### Functies/methodes (P1)

| Locatie | Reden |
|---|---|
| `DatabaseManager.reload_config` (L212-236) | 0 callers |
| `DatabaseManager.get_user_id` (L423-429) | 0 callers |
| `DatabaseManager.get_transaction_by_id` (L596-608) | 0 callers |
| `TransactionService.get_categories_for_transaction` (L196-203) | 0 callers + bug (`self._db.gebruiker_id` bestaat niet) |
| ~~`ImportViewModel._bank_type` / `set_bank_type` + dode slots~~ | ✅ Verwijderd (december 2026); ook bank-combobox uit import_view |
| ~~`ReportsViewModel.output_folder_requested` + `open_output_folder` + `cancel_generation`~~ | ✅ Verwijderd (december 2026); view opent map via QDesktopServices |
| ~~`ReportService.open_output_folder`~~ | ✅ Verwijderd (december 2026) — lost ook het os.system-injectie-risico op |
| `SettingsManager.get_intern_ibans` / `get_all_intern_ibans` / `set_intern_iban` / `is_internal_transfer` (L264-316) | GUI gebruikt `SettingsService` |
| `SettingsManager.get_export_format` / `set_export_format` (L247-256) | 0 callers |
| `SettingsManager.reset_to_defaults` (L318-320) | 0 callers |
| `SettingsService.get_theme` / `set_theme` (L332-344) | Thema loopt via `ThemeManager` (QSettings) |
| `SettingsService.get_backup_enabled` / `set_backup_enabled` (L360-373) | Backup via `SettingsManager` (YAML) |
| `SettingsService.exists` / `get_all_keys` (L217-241) | 0 callers |
| `ImportViewModel._bank_type` / `set_bank_type` + dode slots | Combobox in import_view is "display only" |
| `ReportsViewModel.output_folder_requested` + `open_output_folder` | View opent map zelf (nu via QDesktopServices) |
| `StatisticsView._on_monthly_updated` (no-op `pass`) + `monthly_updated`-berekening in viewmodel | Signal wordt weggegooid |
| GUI-widgets `BedragLabel`, `CategoryComboBox`, `LoadingOverlay` | 0 gebruik — **beslissen**: adopteren (voorkomen duplicatie in 5+ views) of verwijderen |

### CLI-gekoppelde core-code (P1, nadat CLI-besluit genomen is)

> **Besluit nodig**: CLI wordt primair via GUI gebruikt. Aanbeveling: CLI
> versimpelen tot een debug-tool of verwijderen; core dan CLI-vrij.

| Locatie | Reden |
|---|---|
| `Categorizer.manage_categories` + `_show_all_categories` / `_show_categorization_rules` / `_add_new_rule` / `_recategorize_transactions` / `categoriseer_bestaande_ongecategoriseerde_transacties` | Pure `input()`/`print()`-menus; GUI dekt alles af. Bevat ook de kapotte `create_new_category()`-aanroepen (L139, L330) |
| `TransactionImporter.handle_uncategorized_interactive` / `get_uncategorized_prompt` | Alleen CLI-gebruik |
| Parsers `_ask_account_type` | GUI geeft `account_type` door |
| `reports/__init__.py:ReportGenerator` + `reports/summary.py` | Alleen `cli.py`; `ReportService` dekt GUI af |
| `DatabaseManager.show_recent_transactions` / `get_database_stats` | Pure print-weergave; eventueel behouden als debug |
| `DatabaseManager.execute_df` | Wordt dood zodra CLI-categorisatie-methode weg is |

> Let op: `pyproject.toml` claimt `saldoboek = "saldoboek.cli:main"` maar
> `cli.py` heeft geen `main()` → console-script is al kapot. Bij CLI-verwijdering
> entrypoint bijwerken.

---

## Deel B — Refactor-advies (geprioriteerd)

### P0 — direct
1. ~~**Financiële DB's uit git** + `.gitignore` uitbreiden + historie schonen~~
   ✅ **GEDAAN** (december 2026): untracken + filter-repo + force push;
   zie ANALYSE.md §2.1 voor restpunten (GitHub Support, release-assets).
2. ~~**Migratie 003 repareren**; **002** fixen~~ ✅ **GEDAAN** (december 2026):
   002/003 herschreven + reparatie-migratie 004 + runner garandeert schema;
   getest op kopie van live-DB en verse DB's.

### P1 — deze sprint
3. **Geld: float → Decimal** (of integers in cents). Schema, parsers,
   services en rapportages; `models.py` is het startpunt.
4. **CLI uit core** (zie Deel A) — core returned data/exceptions, UI doet IO.
5. **Één settings-backend** kiezen (aanbeveling: DB `SettingsService`);
   `SettingsManager`-duplicaten en QSettings-thema fuseren.
6. ~~**`update_transaction_category` op ID** i.p.v. `(datum, omschrijving, bedrag)`~~
   ✅ **GEDAAN** (december 2026): Categorizer prefereert ID; alle
   category_service-paden geven `id` door; legacy-fallback gelogd.
7. **GUI top-issues** uit `ANALYSE.md` §3.2: #7 t/m #11 en #13 ✅ gefixt
   (december 2026); nog open: #12 (load_all na mutatie), #14 (SettingsService
   in view), #15 (dode widgets adopteren/verwijderen).

### P2 — volgende sprint
8. **SQL/shell-injectie opschonen**: `LIMIT {…}` parametriseren;
   `report_service.open_output_folder` → veilige API.
9. **Deduplicatie**: `base_parser.py` voor parsers; recategorise-loops
   samenvoegen; kolom-autofit-helper voor sheets; `ReportGenerator` vs
   `ReportService` fuseeren.
10. **`print()` → `logging`** in core/database, categorization, importer,
    parsers, migrations, settings_manager; barre `except:` in sheets.

### P3 —when time permits
11. **Categorisatie-nauwkeurigheid**: whole-word/longest-match i.p.v. eerste
    substring; korte zoektermen uit rules; regels 155-163 naar
    "Interne overboeking" wijzen.
12. **Tests**: `tests/`-map met pytest voor parsers, categorisatie, services
    (zoals `.cursorrules` voorschrijft).

---

## Volgorde-advies

```
P0 (data uit git, migraties)  →  P1 GUI-issues  →  P1 Decimal + CLI-weg  →  P2  →  P3
```

Migraties eerst: tot 003 gerepareerd is, is het schema van nieuwe installs
onbetrouwbaar en loopt elke startup een gefapte migratie.