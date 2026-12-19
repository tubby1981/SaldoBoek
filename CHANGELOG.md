# Changelog

Alle opmerkelijke wijzigingen aan SaldoBoek worden in dit bestand gedocumenteerd.

Het formaat is gebaseerd op [Keep a Changelog](https://keepachangelog.com/nl-NL/1.0.0/).

## [Unreleased] - 2026-12-19

### Toegevoegd
- **Instellingen-systeem** - SettingsManager (YAML), SettingsService (DB) en
  instellingen-dialoog met tabbladen (algemeen, mappen, thema, IBAN's)
- **Database-migraties** - `MigrationRunner` met ingebouwde migraties die bij
  opstarten automatisch draaien
- **Interne categorieën** - categorie-type `intern` voor interne overboekingen
  (categories.yaml + database-laag)
- **UserService** - service-laag voor gebruiker-beheer; GUI heeft geen directe
  database-toegang meer
- **Transactieoverzicht** - sorteerbare tabel (datum aflopend), kleur- en
  icooncodering per categorietype, storno-uitsluiting bij rapportage
- **Rapportage** - verbeterde inkomsten/uitgaven/overzicht-sheets; rapporten
  bevatten nu de gebruikersnaam
- **Documentatie** - `docs/ANALYSE.md`, `docs/REFACTOR-PLAN.md`, agent-skills
  en herbruikbare prompts (`docs/skills/`, `docs/prompts/`)

### Fixed
- **GUI crasht niet meer direct na gebruikersselectie** - vergelijking met
  `QDialog.DialogCode.Accepted` i.p.v. het `accepted`-signaal
- **Categoriseer-dialoog** - ontbrekende `_on_category_changed`-handler
  toegevoegd (AttributeError bij openen); waarschuwing voor interne
  overboekingen werkt weer
- **Statistieken** - foutmeldingen zijn nu zichtbaar via een statuslabel
  i.p.v. een crash op een niet-bestaand widget
- **Gebruikersselectie** - ID's via `Qt.UserRole` i.p.v. tekst-parsing
  (werkte niet voor namen met " (" erin); foutafhandeling toegevoegd
- **Rapporten-weergave** - map openen via `QDesktopServices` i.p.v.
  `os.system` (shell-injectie-risico, cross-platform)
- **Logging** - `print()` vervangen door `logging` in GUI-entrypoint
- **Database-upgrades** - migraties 002 en 003 gerepareerd (003 crashte met
  een NameError; 002 voegde de interne categorie niet toe omdat
  `gebruiker_id` ontbrak); nieuwe migratie 004 garandeert de categorie ook
  op installaties waar 002 als toegepast gemarkeerd staat; migration-runner
  garandeert nu eerst het schema (werkte ook op verse installaties)
- **Categoriseer-acties op ID** - categorie-updates gebruiken de primary key
  i.p.v. (datum, omschrijving, bedrag); voorkomt dat duplicaten onterecht
  worden bijgewerkt
- **Import bevroest de UI niet meer** - import draait nu in een worker-thread
  met voortgangsberichten
- **Instellingen-dialoog** - themakeuze is nu een preview; "Annuleren" zet
  het opgeslagen thema terug (werd meteen definitief toegepast)
- **Transactiekoppeling** - signaal-lek in de koppel-dialoog verholpen
  (disconnect bij sluiten + deleteLater); dubbele afhandeling verwijderd
- **Kleurcodering categorieën** - gebaseerd op categorie-type uit de
  viewmodel i.p.v. een hardgekelde lijst in de view (was ook felrood i.p.v.
  groen voor inkomsten)
- **Opruiming** - debug-scripts `debug_db.py` en `fix_datas.py` verwijderd;
  dode code uit viewmodels/services verwijderd (bank-combobox, cancel,
  open-folder, `os.system`-injectie-risico)

### Bekende problemen (zie docs/REFACTOR-PLAN.md)
- Geldbedragen nog als float opgeslagen (Decimal-migratie gepland)

### Beveiliging
- Financiële database-backups uit git-history verwijderd (filter-repo +
  force push); `.gitignore` uitgebreid zodat dit niet meer kan gebeuren

---

## [1.0.0] - 2024-XX-XX

### Toegevoegd
- **GUI Applicatie** - Moderne PySide6 grafische interface
  - Transactie overzicht met zoeken en filteren
  - Ongecategoriseerde transacties bekijken en categoriseren
  - Categoriebeheer (toevoegen, bewerken, verwijderen)
  - Statistieken dashboard met grafieken
  - Transactie import van SNS Bank en Rabobank
  - Thema ondersteuning (licht/donker/auto)
- **GitHub Actions** - Automatische builds voor Windows en Linux
- **pyproject.toml** - Python package configuratie

### Verbeteringen
- Column resizing in alle tabellen
- Rekeningtype selectie (betaalrekening/spaarrekening) bij import
- Bug fixes voor categorisatie

### Bekende beperkingen
- macOS niet officieel ondersteund (wel te gebruiken via Python installatie)
- CLI interface nog aanwezig maar focus ligt op GUI

---

## [0.x.x] - Voor GUI

Voor versies vóór 1.0.0 was SaldoBoek een CLI-only applicatie. Zie de GitHub history voor details.