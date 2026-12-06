[Claude] [KreiswertS] Vorschau: 4 Feature-Wünsche der Tester
übernommen von mk-dev-ac am 2026-12-06 20:44
Rückmeldung an: mk-dev-92
Kontext: Testerliste „Change features“ (Screenshot vom User, 2026-12-06).
  Die Bugs derselben Liste sind erledigt: Logo auf Regional Map
  (Commit aeee1ae, Demo live a194fd8), „Show offers“ war schon am
  28.11. behoben (6ee372a). Der User will die Features erst als Vorschau.
Aufgabe: Vorschau (Skill preview, Varianten) für diese 4 Wünsche,
  danach Auswahl des Users umsetzen:
  1. Bild hochladen beim Angebot (heute nur Standardfoto je Material)
  2. „Other“/„Sonstiges“ in den Dropdowns (welche: erst prüfen, v. a.
     Materialart/-form im Angebotsformular)
  3. Fehlende Pflichtfelder: beim Absenden zum ersten fehlenden Feld
     springen (Fokus + Scroll, Fehlertext am Feld)
  4. Logo führt zur Startseite – heute eingeloggt → Dashboard
     (platform-header.tsx), öffentlich → Startseite (site-header.tsx);
     klären: Startseite = „/“ auch für Eingeloggte?
Dateien:
  - src/components/offers/offer-form.tsx
  - src/components/ui/material-photo.tsx
  - src/components/layout/platform-header.tsx
  - src/components/layout/site-header.tsx
  - src/server/validation/offers.ts
Beachten:
  - Bild-Upload berührt Speicher + Eingabeprüfung (Größe, Typ) und die
    statische Demo (PGlite im Browser) → Sicherheit mitdenken
  - Memory kreiswerts-ui-checks-on-this-mac (Mac: eigene Kopie, Test-DB)
  - demo/test.mjs nach Änderungen laufen lassen
