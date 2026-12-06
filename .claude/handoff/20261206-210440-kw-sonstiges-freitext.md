[Claude] [KreiswertS] „Sonstiges“ + Pflichtfeld „Bitte benennen“
übernommen von mk-dev-c7 am 2026-12-06 21:05
Rückmeldung an: mk-dev-ac
Kontext: Tester wünschen „Other/Sonstiges“ in den Dropdowns. Vorschau
  entschieden (User 2026-12-06): Variante Sonst:B. Archiv:
  __treasury__allprojects/kreiswertS/vorschauen/2026-12-06-4-feature-
  wünsche-der-tester-foto-sonstiges-pflichtfelder-lo/ (Bild sonst_B).
  Stand: Materialform hat überall „Andere Form“, Verpackung „other“;
  Materialart nur bei Kunststoff („Andere Polymere“), bei Metall, Holz,
  Papier fehlt es; Ladehilfe (LOADING_EQUIPMENT) hat kein „other“.
  Logo + Pflichtfeld-Prüfung sind schon umgesetzt (Commit 2277352).
Aufgabe: „Sonstiges“ in Materialart (Metall, Holz, Papier) und Ladehilfe
  ergänzen; wählt man „Sonstiges/Andere …“ bei Materialart, Materialform
  oder Ladehilfe, erscheint darunter ein Pflichtfeld „… benennen“
  (max. 80 Zeichen). Anzeige im Angebot „Sonstiges: <Text>“, Volltext-
  suche findet den Text. Neue Spalten + Validierung + Anzeige + Tests.
Dateien:
  - scripts/seed/reference.mjs (Katalog)
  - src/server/domain/listing.ts (LOADING_EQUIPMENT)
  - src/server/db/schema.ts, src/server/validation/offers.ts
  - src/components/offers/offer-form.tsx, offer-form-state.ts
  - Detail-/Kartenanzeige der Angebote, i18n/messages.ts
Beachten:
  - Gesuche (requests) nutzen denselben Katalog → mitprüfen
  - Memory kreiswerts-ui-checks-on-this-mac (Mac: eigene Kopie, Test-DB)
  - npm run check, npm run build, Demo bauen + demo/test.mjs
  - Chat kw-bild-upload ändert parallel offer-form.tsx und schema.ts →
    vorher ListAgents + git pull, nur eigene Pfade committen
