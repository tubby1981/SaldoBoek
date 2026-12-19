# Skill: SaldoBoek-architectuur en ontwikkelperspectieven

> Gebruik deze skill bij ELKE taak in de SaldoBoek-repo. Beschrijft de
> lagenarchitectuur, verboden patronen en hetxafhandelingsbeleid.

## Wanneer gebruiken

- Bij het toevoegen van een feature, bugfix of refactor in SaldoBoek.
- Bij het beoordelen van bestaande code op laagenschendingen.

## Lagenarchitectuur

```
GUI (views/widgets/dialogs)  →  ViewModels  →  Services  →  Core  →  SQLite/YAML
```

| Laag | Mag | Mag NOOIT |
|---|---|---|
| `gui/views`, `gui/dialogs` | UI renderen, input-validatie (formaat), signaal/slot | DB-toegang, `print()`, business logic, `import pandas` |
| `gui/viewmodels` | Data ophalen via services, signalen emitteren, filter-logica | Directe SQL, Qt-widgets aanmaken |
| `services/` | Business-orchestratie, transacties, validatie | Qt-imports, `input()`/`print()` |
| `core/` | SQL (geparametriseerd), parsing, categorisatie | Qt-imports, `input()`/`print()`, pad-hardcoding |

## Verboden patronen

```python
# ❌ In GUI
print("iets")                    # gebruik logging.getLogger(__name__)
DatabaseManager()                # via service/viewmodel
db.execute("...") / cursor       # NOOIT direct
pd.read_sql(...)                 # geen pandas in views

# ❌ In core/services
from PySide6 import ...          # core is framework-agnostic
input("Keuze: ")                 # UI doet IO
DB_PATH = "/home/..."            # pathlib, relatief t.o.v. module

# ❌ Bij geld
round(bedrag)                    # float-afwijkingen; zie Decimal-plan
f"SELECT ... {waarde}"           # SQL-injectie; altijd params
```

## Aanbevolen patronen

```python
# Logging
import logging
logger = logging.getLogger(__name__)
logger.info("Transacties geladen: %d", count)
logger.exception("...")           # in except-blocks

# Item-IDs in Qt-widgets (nooit uit weergavetekst parsen!)
item.setData(Qt.UserRole, user_id)
gebruiker_id = item.data(Qt.UserRole)

# Fouten zichtbaar maken in de view
self._viewmodel.error_occurred.connect(self._on_error)

# Map openen (cross-platform, veilig)
QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

# Dialoog-resultaten
if dialog.exec() != QDialog.DialogCode.Accepted:   # nooit `dialog.accepted`!
    ...
```

## Database-waarheid

- Schema-bewust: `transacties`, `categorieen`, `categorisatie_regels`,
  `gebruikers`, `settings`. Kolommen niet hernoemen zonder migratie.
- Alle queries geparametriseerd (`?`-placeholders).
- Gebruikersdata is geïsoleerd per `gebruiker_id` — elke query filtert daarop.
- Migraties: nieuw bestand in `migrations/` met `migrate(conn)`-functie;
  NOOIT module-niveau code die `cur`/`conn` refereneert (zie migratie 003-bug).
- Transacties worden nooit verwijderd, alleen gereategoriseerd/geactiveerd.

## Huidige bekende valkuilen (december 2026)

0. **Verplichte skills**: lees ook `docs/skills/git-workflow.md` (commits,
   releases, data-security) en `docs/skills/upgrades-en-migraties.md`
   (schema-wijzigingen én migraties) voordat je wijzigingen maakt.
1. `core/` bevat nog CLI-code (`input()`/`print()`) — raak die methodes niet
   aan tenzij het refactor-plan (Deel A) wordt uitgevoerd.
2. Geld is nog `float` overal — bij nieuwe sommaties het Decimal-plan
   (`REFACTOR-PLAN.md` P1-3) in ogenschouw nemen.
3. Drie settings-backends bestaan naast elkaar: lees `ANALYSE.md` §5 voordat
   je een nieuwe setting toevoegt; aanbeveling: `SettingsService` (DB).
4. `categorization_rules.yaml` heeft korte substring-zoektermen die valse
   positieven geven — nieuwe regels liever langer/ specifieker.

## Checklist voor elke wijziging

- [] Welke laag? Mag deze code daar staan?
- [] Geen `print()`; logging toegevoegd waar relevant?
- [] SQL geparametriseerd? `gebruiker_id`-filter toegepast?
- [] Fouten afgehandeld en zichtbaar voor de gebruiker (signaal/label)?
- [] Geld-berekening: afkap-/afrondingsgedrag doorgenomen?
- [] Migratie nodig? Dan nieuw migratiebestand, niet schema inplace wijzigen.