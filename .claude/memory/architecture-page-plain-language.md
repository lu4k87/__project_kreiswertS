---
name: architecture-page-plain-language
description: Texts of the architecture page are written for readers without a software background – plain, factual sentences, terms explained, EN + DE
metadata:
  type: feedback
---

User 2026-12-19: the texts of the architecture page should be “easier to understand and stay factual”, so that someone who is not a full professional can follow them. The set-up steps for macOS, Linux and Windows are three separate cards with a gap.

**Why:** the page is also read by people outside the dev team.

**How to apply:** for every new text in `scripts/architecture/build.py` + `de.json`
- full short sentences instead of keyword chains; say what a thing is for, then name the code (`TERMS` in section 01 explains the terms – add a new one there);
- requirement numbers (L2-001, D16) only in brackets at the end; German without du/Sie;
- check each simplified sentence against the code – simple must not become wrong;
- whitespace around inline tags comes from the English text (`translate.py`), so both languages need the same spacing next to `<code>`.
- text above wider content ends on the same right edge (user 2026-12-19): short `p.intro` runs the full width, one that needs three lines or more gets `class="intro cols"` (two columns) – `layout_audit.py` reports `text-narrow` / `measure`;
- long lists of terms or facts: group them by topic into cards with a heading and a small, calm sketch (`TERMS` + `SKETCHES`), colours only as in the colour key.

See [[dev-team-page-always-current]], [[frontend-english-app-bilingual]].
