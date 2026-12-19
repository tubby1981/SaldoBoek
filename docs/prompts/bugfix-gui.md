# Prompt: Bugfix GUI

> Kopieer onderstaande prompt en vul de `[...]`-velden in.

---

Je werkt aan SaldoBoek (PySide6, MVVM). 

**Lees eerst**: `docs/skills/gui-mvvm.md`.

**Bug**: [beschrijf het probleem, bijv. "De categoriseer-dialoog crasht bij openen"]

**Reproduceerstappen**: [stappen of trace]

**Verplichte aanpak**:
1. Reproduceer of bewijs statisch (regelnummers) VÓÓR je iets wijzigt.
2. Zoek de root cause; geen symptoombestrijding.
3. Minimale fix, in de juiste laag (view-reparatie hoort in de view;
   data-problemen in het viewmodel of de service).
4. Valideer met een runtime-test:
   ```bash
   QT_QPA_PLATFORM=offscreen .venv/bin/python -c "..."
   ```
5. Check op soortgelijke bugs elders (grep op hetzelfde patroon).

**Join**: geen `print()`; `QDialog.DialogCode.Accepted` i.p.v.
`dialog.accepted`; IDs via `Qt.UserRole`; fouten zichtbaar via
`error_occurred`-signaal + statuslabel.