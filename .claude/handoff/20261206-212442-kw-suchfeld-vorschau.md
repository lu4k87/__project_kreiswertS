[Claude] [KreiswertS] Vorschau: Freitext-Suchfeld für Angebote
übernommen von mk-dev-55 am 2026-12-06 21:25
Rückmeldung an: mk-dev-c7
Kontext: „Sonstiges“ + Pflichtfeld „… benennen“ ist fertig
  (Commit 8a18c36): offers.type_other, form_other,
  loading_equipment_other, Anzeige „Sonstiges: <Name>“.
  Die Angebotssuche (/offers, /map, search-filters.tsx) hat
  kein Freitext-Feld, nur Auswahllisten. Die Vorschau Sonst:B
  versprach „die Volltextsuche findet den Namen“. User
  2026-12-06: erst eine Vorschau zum Suchfeld, dann bauen.
Aufgabe: Vorschau (Skill preview, 3 echt verschiedene Varianten)
  für ein Feld „Suchbegriff“ in der Filterleiste von /offers und
  /map. Es durchsucht Titel, Beschreibung und die drei
  „Sonstiges“-Namen. Zeigen: Platz in der Leiste (1440/768/360),
  Treffer-Hinweis, Verhalten bei „Suche speichern“. Nach der Wahl
  umsetzen: q-Parameter in offerSearchQuery, ILIKE in
  searchOffers, gespeicherte Suchen (matchesSavedSearch), Tests.
Dateien:
  - src/components/offers/search-filters.tsx
  - src/server/validation/offers.ts (offerSearchQuery)
  - src/server/dal/offers.ts (searchOffers)
  - src/server/validation/saved-searches.ts, dal/alerts.ts
Beachten:
  - Mac: PostgreSQL läuft nicht → eigene Test-DB mit PGlite
    + pglite-socket (maxConnections) wie demo/make-db.mjs
  - Memory kreiswerts-ui-checks-on-this-mac, layout-audit-on-this-mac
  - Chat kw-bild-upload arbeitet parallel in offers.ts,
    validation/offers.ts → ListAgents, eigener Index beim Commit
  - Online-Demo (github.io) nicht veröffentlicht: Push in den
    Pages-Checkout wurde blockiert, User fragen
