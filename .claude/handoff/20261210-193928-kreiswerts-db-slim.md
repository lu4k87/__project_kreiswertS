[Claude] [KreiswertS] Branch feature/db-slim nach main mergen
übernommen von mk-dev-76 am 2026-12-10 19:40
Rückmeldung an: mk-dev-60
Kontext: Branch origin/feature/db-slim (25445cc, 3 Commits vom
  2026-12-02) verkleinert die Datenbank von 40 auf 30 Tabellen
  (src/server/db/schema.ts) und bringt einen Foto-Prototyp fürs
  Angebot. main (6a9f24e) beschreibt in der Doku schon das schlanke
  Modell (e3846b5 „39 → 30 tables“), das Schema in main hat aber noch
  die alten Tabellen → Doku und Code passen nicht zusammen.
  Foto-Hochladen hat main seit 2026-12-06 anders gelöst (bbd5cff).
  User-Entscheidung 2026-12-10: Branch mergen, eigener Chat.
Aufgabe:
  - origin/feature/db-slim per git merge --no-ff nach main holen
  - schlankes Schema übernehmen, Foto-Hochladen aus main behalten
    (Prototyp des Branches verwerfen, wo er doppelt ist)
  - Migration/Seed prüfen, Tests + Build grün, Doku-Zahlen gegen
    echtes Schema prüfen
  - danach Branch feature/db-slim auf origin löschen (vorher fragen)
Dateien:
  - src/server/db/schema.ts
  - src/app/api/my/offers/[id]/photo/route.ts
  - src/app/api/offers/[id]/photo/route.ts
  - src/components/offers/offer-form.tsx
  - docs/architecture.html, docs/architecture.de.html
  - scripts/architecture/build.py, de.json
Beachten:
  - Konflikte in mind. 12 Dateien (git merge-tree)
  - nie --force, Rechner-Zeile im Commit
