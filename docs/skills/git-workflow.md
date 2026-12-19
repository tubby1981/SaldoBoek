# Skill: Git-workflow en releases (SaldoBoek)

> Verplichte afspraken voor commits, release notes en versies in deze repo.
> Gebruik deze skill bij ELKE commit en bij elke release.

## Commit-conventies

Formaat (Conventional Commits, Nederlandse onderwerpen):

```
<type>: <onderwerp in imperatief, max ~72 tekens>

<optioneel body: bullets met wat en waarom>
```

| Type | Gebruik |
|---|---|
| `feat:` | Nieuwe functionaliteit voor de gebruiker |
| `fix:` | Bugfix (ook regressies) |
| `refactor:` | Gedragsneutale herstructurering |
| `docs:` | Alleen documentatie |
| `test:` | Tests toevoegen/wijzigen |
| `chore:` | Bouw, scripts, dependencies, opschoning |

Regels:

1. **Eén logische wijziging per commit.** Geen gemengde feat+fix in één
   commit tenzij ze niet te scheiden zijn — vermeld ze dan beide in de body.
2. **Volgorde tellen mee**: migraties/reparaties vóór features die erop
   leunen; docs altijd als laatste commit van een reeks.
3. **Accenten correct**: Nederlandse tekens (ë, é, ï) behouden. Als een
   tooling de commit-message corrumpeert, schrijf hem dan via een bestand
   (`git commit -F`) in UTF-8.
4. **Commit GEEN data**: geen `*.db`, `*.db.back*`, `back-*.db`, exports,
   CSV's of runtime-config met persoonlijke paden (`config/settings.yaml`).
   Zonder uitzondering — financiële data hoort niet in git, ook niet in
   backups.
5. **Niet pushen** tenzij de gebruiker dat expliciet vraagt.
6. Commit-message verwijst naar issue/CHANGELOG-regel indien relevant.

## CHANGELOG en release notes

- `CHANGELOG.md` volgt [Keep a Changelog](https://keepachangelog.com/nl-NL/1.0.0/)
  met secties: **Toegevoegd**, **Gewijzigd**, **Vastgesteld** (Fixed),
  **Bekende problemen**.
- Werk het `[Unreleased]`-sectie **bij elke merge-waardige wijziging** bij,
  niet pas bij de release.
- Bij een release:
  1. Hernoem `[Unreleased]` naar `[X.Y.Z] - <datum>`.
  2. Verwijder opgeloste items uit "Bekende problemen".
  3. Tag: `git tag -a vX.Y.Z -m "Release X.Y.Z: <samenvatting>"`.
  4. Update eventueel de versie in `pyproject.toml` en
     `saldoboek/__init__.py` (`__version__`).

### Versienummers (semver)

- **MAJOR**: backward-incompatible wijziging (o.a. handmatige databank-relatie,
  importformaten die niet meer werken).
- **MINOR**: nieuwe feature óór nieuw migratiepad (schema-uitbreiding).
- **PATCH**: bugfixes zonder schema-wijziging.
- **Elke schema-wijziging impliceert minimaal een MINOR-release** plus een
  migratiebestand (zie `upgrades-en-migraties.md`).

## Release-werkwijze (checklist)

- [ ] Alle wijzigingen gecommit in logische commits, worktree schoon
- [ ] CHANGELOG `[Unreleased]` bijgewerkt en hernoemd naar versie
- [ ] Migraties getest op kopie van een echte DB + verse DB (zie
      `upgrades-en-migraties.md`)
- [ ] `git tag -a vX.Y.Z` aangemaakt
- [ ] Git-history gecontroleerd op data-bestanden (`git ls-files | grep -i db`)
      vóór de push
- [ ] Pas dan: `git push origin main --tags` (alleen op verzoek)

## Data-security in git (hard)

1. `.gitignore` moet dekken: `saldoboek/data/database.db`, `*.db.back*`,
   `back-*.db`, `saldoboek/core/data/`, `config/settings.yaml`, `export/`.
2. Verdachte bestanden detecteren vóór elke push:
   `git ls-files | grep -iE "\.db|back|backup"`.
3. Als echte data per ongeluk gecommit is: **niet pushen**; eerst
   history-cleanup (`git filter-repo`) en wachtwoorden/IBAN's rotates waar
   nodig. Melde dit aan de gebruiker.