#!/usr/bin/env python3
"""Generate docs/architecture.html (backend architecture explainer). Run via scripts/architecture/make.py."""
import sys
import json
import os
import re
from html import escape as _esc

# Language: KW_LANG=de + KW_DE=<de.json> translates SVG labels here (so tag/mask widths fit);
# HTML text is translated afterwards by translate.py.
LANG = os.environ.get("KW_LANG", "en")
DE = json.load(open(os.environ["KW_DE"], encoding="utf-8")) if LANG == "de" else {}


def tr(s):
    return DE.get(s, s) if LANG == "de" and isinstance(s, str) else s


def L(en, de):
    """Text with numbers: both languages here, so translate.py needs no entry per count."""
    return de if LANG == "de" else en


def e(s):
    return _esc(tr(s))
from pathlib import Path

OUT = Path(sys.argv[1])

# ---------- SVG helpers ----------------------------------------------------

def tag(cx, y, text, inv=False, c=None):
    text = tr(text)
    w = round(len(text) * 6.9 + 16)
    cls = " inv" if inv else (f" cc {c}" if c else "")
    return (f'<rect class="tag{cls}" x="{cx - w / 2:.1f}" y="{y}" width="{w}" height="18" rx="2"/>'
            f'<text class="tg{cls}" x="{cx}" y="{y + 13}" text-anchor="middle">{e(text)}</text>')


def node(x, y, w, h, name, sub=None, tg=None, kind="", q=None, sub2=None, c=None):
    """Centered node box. kind: '' | 'focal' | 'store' | 'bad'."""
    cx = x + w / 2
    inv = kind == "focal"
    ic = " inv" if inv else ""
    out = [f'<rect class="mask" x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/>',
           f'<rect class="node {kind}{(" cc " + c) if c and not inv else ""}" x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/>']
    lines = []
    if tg:
        lines.append(("tag", tg))
    if isinstance(name, (list, tuple)):
        for n in name:
            lines.append(("nm", n))
    else:
        lines.append(("nm", name))
    if sub:
        lines.append(("sub", sub))
    if sub2:
        lines.append(("sub", sub2))
    if q:
        lines.append(("q", q))
    heights = {"tag": 26, "nm": 21, "sub": 19, "q": 24}
    total = sum(heights[k] for k, _ in lines)
    cy = y + (h - total) / 2
    for k, t in lines:
        if k == "tag":
            out.append(tag(cx, cy, t, inv, c))
        elif k == "nm":
            out.append(f'<text class="nm{ic}" x="{cx}" y="{cy + 16}" text-anchor="middle">{e(t)}</text>')
        elif k == "sub":
            out.append(f'<text class="sub{ic}" x="{cx}" y="{cy + 14}" text-anchor="middle">{e(t)}</text>')
        elif k == "q":
            out.append(f'<text class="q{ic}" x="{cx}" y="{cy + 19}" text-anchor="middle">{e(t)}</text>')
        cy += heights[k]
    return "".join(out)


def label(cx, y, text, zone=False):
    """Arrow label: mask rect (y = top, 16 px high) + mono caps text."""
    text = tr(text)
    w = round(len(text) * 6.9 + 12)
    z = " z" if zone else ""
    return (f'<rect class="lm{z}" x="{cx - w / 2:.1f}" y="{y}" width="{w}" height="16" rx="2"/>'
            f'<text class="lbl" x="{cx}" y="{y + 12}" text-anchor="middle">{e(text)}</text>')


def label_left(x, y, text, zone=False):
    text = tr(text)
    w = round(len(text) * 6.9 + 12)
    z = " z" if zone else ""
    return (f'<rect class="lm{z}" x="{x}" y="{y}" width="{w}" height="16" rx="2"/>'
            f'<text class="lbl" x="{x + 6}" y="{y + 12}">{e(text)}</text>')


def path(d, kind="", marker="ah"):
    m = f' marker-end="url(#{marker})"' if marker else ""
    return f'<path class="ar {kind}" d="{d}"{m}/>'


def svg(slug, w, h, title, desc, body):
    return (f'<svg class="dg" viewBox="0 0 {w} {h}" style="min-width:{w}px" role="img" '
            f'aria-labelledby="{slug}-title {slug}-desc">'
            f'<title id="{slug}-title">{e(title)}</title><desc id="{slug}-desc">{e(desc)}</desc>'
            f'<rect class="bg" width="{w}" height="{h}"/>{body}</svg>')


def legend(y, w, items):
    """items: list of (kind, text); kinds: main, muted, dash, focal, store, bad."""
    out = [f'<line class="rule" x1="16" y1="{y}" x2="{w - 16}" y2="{y}"/>',
           f'<text class="lbl" x="16" y="{y + 30}">LEGEND</text>']
    x = 96
    for kind, text in items:
        text = tr(text)
        yy = y + 26
        if kind in ("main", "muted", "dash", "baddash", "authline", "stopline"):
            cls = {"main": "main", "muted": "", "dash": "dash", "baddash": "bad dash", "authline": "auth", "stopline": "bad"}[kind]
            mk = {"main": "ah-main", "muted": "ah", "dash": "ah", "baddash": "ah-bad", "authline": "ah-auth", "stopline": "ah-bad"}[kind]
            out.append(f'<path class="ar {cls}" d="M {x},{yy} H {x + 36}" marker-end="url(#{mk})"/>')
        else:
            cls = kind if not kind.startswith("c-") else f"cc {kind}"
            out.append(f'<rect class="node {cls}" x="{x}" y="{yy - 9}" width="28" height="18" rx="4"/>')
        out.append(f'<text class="lg" x="{x + 46}" y="{yy + 5}">{e(text)}</text>')
        x += 46 + round(len(text) * 7.4) + 36
    return "".join(out)


def zone(x, y, w, h, title=None, sub=None, c=None):
    out = [f'<rect class="zone{(" zc " + c) if c else ""}" x="{x}" y="{y}" width="{w}" height="{h}" rx="10"/>']
    if title:
        if c:
            out.append(f'<rect class="sw {c}" x="{x + 20}" y="{y + 38}" width="14" height="14" rx="3"/>')
        out.append(f'<text class="zt" x="{x + (42 if c else 20)}" y="{y + 50}">{e(title)}</text>')
    if sub:
        for i, s in enumerate(sub):
            out.append(f'<text class="zs" x="{x + (42 if c else 20)}" y="{y + 72 + 18 * i}">{e(s)}</text>')
    return "".join(out)


# ---------- Diagram 1: overview -------------------------------------------

def overview():
    W, H = 1120, 728
    b = []
    # bands
    b.append(zone(16, 16, 1088, 120, "Browser", ["user’s device"], "c-fe"))
    b.append(zone(16, 184, 1088, 120, "Next.js app", ["src/app/", "on the server"], "c-app"))
    b.append(zone(16, 352, 1088, 120, "Server logic", ["src/server/", "on the server"]))
    b.append(zone(16, 520, 1088, 120, "Data", ["src/server/db/", "PostgreSQL"], "c-db"))
    # arrows (behind nodes)
    b.append(path("M 424,112 V 208", "main", "ah-main"))
    b.append(label_left(434, 152, "HTML PAGE"))
    b.append(path("M 880,112 V 208", "main", "ah-main"))
    b.append(label_left(890, 152, "FETCH · JSON"))
    b.append(path("M 280,280 V 376"))
    b.append(path("M 700,280 V 320 Q 700,328 692,328 H 324 Q 316,328 316,336 V 376"))
    b.append(label(508, 334, "EVERY REQUEST"))
    b.append(path("M 388,412 H 444", "main", "ah-main"))
    b.append(path("M 624,412 H 680", "main", "ah-main"))
    b.append(path("M 860,412 H 916", "dash"))
    b.append(path("M 770,448 V 544", "main", "ah-main"))
    b.append(label_left(780, 488, "QUERY"))
    b.append(path("M 860,580 H 916", "main", "ah-main"))
    b.append(label(888, 552, "SQL", True))
    b.append(path("M 298,448 V 572 Q 298,580 306,580 H 680", "auth", "ah-auth"))
    b.append(label(490, 552, "SESSIONS · USERS", True))
    # nodes
    b.append(node(208, 40, 432, 72, "Pages users see", "HTML from the server · React · Tailwind CSS", "UI", c="c-fe"))
    b.append(node(664, 40, 432, 72, "Interactive parts", '"use client" · forms · authClient', "UI", c="c-fe"))
    b.append(node(208, 208, 432, 72, "Pages · Server Components", "src/app/**/page.tsx", "PAGE", c="c-app"))
    b.append(node(664, 208, 432, 72, "API route handlers", "/api/offers · /api/requests · /api/matches · /api/my/* …", "API", c="c-app"))
    b.append(node(208, 376, 180, 72, "Better Auth", "auth.ts · viewer.ts", "2 · WHO?", c="c-auth"))
    b.append(node(444, 376, 180, 72, "Zod", "validation/*.ts", "3 · VALID?", c="c-zod"))
    b.append(node(680, 376, 180, 72, "Data Access Layer", "access.ts · dal/*.ts", "4 · ALLOWED?", "focal"))
    b.append(node(916, 376, 180, 72, "Domain rules", "domain/*.ts", "RULES"))
    b.append(node(680, 544, 180, 72, "Drizzle ORM", "db/schema.ts · pg", "5 · ORM", c="c-db"))
    b.append(node(916, 544, 180, 72, "PostgreSQL 17", f"{sum(len(ts) for _, _, ts in table_groups())} {tr('tables')}", "DB", c="c-db"))
    b.append(legend(664, W, [("main", "request path"), ("muted", "calls"), ("dash", "reads rules"),
                             ("authline", "login data"), ("focal", "decides what a role may do and see")]))
    return svg("overview", W, H, "KreiswertS backend: the big picture",
               "Layered overview: browser pages and interactive parts call Next.js pages and API routes, "
               "which pass every request through Better Auth, Zod and the Data Access Layer to Drizzle ORM and PostgreSQL.",
               "".join(b))


# ---------- Diagram 2: one request, five stations --------------------------

def request():
    W, H = 1120, 280
    b = []
    b.append('<text class="req" x="20" y="44">GET /api/offers?scope=radius&amp;radiusKm=25</text>')
    b.append('<text class="q" x="20" y="68">Example: the wider offer search on /offers</text>')
    # arrows
    for x1, x2 in ((108, 132), (280, 304), (452, 476), (624, 648), (796, 820), (968, 992)):
        b.append(path(f"M {x1},152 H {x2}", "main", "ah-main"))
    b.append(path("M 550,96 V 64", "bad", "ah-bad"))
    b.append(label_left(560, 72, "INVALID"))
    b.append(path("M 722,208 V 248 Q 722,256 714,256 H 72 Q 64,256 64,248 V 208", "main dash", "ah-main"))
    b.append(label(400, 228, "JSON · OFFERS + DISTANCE"))
    # nodes
    b.append(node(476, 12, 148, 52, "400 Bad Request", "which field failed", kind="bad"))
    b.append(node(20, 96, 88, 112, "Browser", "client", c="c-fe"))
    b.append(node(132, 96, 148, 112, "Route handler", "offers/route.ts", "STEP 1", q="Entry point", c="c-app"))
    b.append(node(304, 96, 148, 112, "Better Auth", "viewer.ts", "STEP 2", q="Who is asking?", c="c-auth"))
    b.append(node(476, 96, 148, 112, "Zod", "validation/", "STEP 3", q="Input valid?", c="c-zod"))
    b.append(node(648, 96, 148, 112, "Data Access", "dal/offers.ts", "STEP 4", "focal", q="Verified site?"))
    b.append(node(820, 96, 148, 112, "Drizzle ORM", "db/schema.ts", "STEP 5", q="Query data", c="c-db"))
    b.append(node(992, 96, 112, 112, "PostgreSQL", "17", c="c-db"))
    return svg("request", W, H, "One request through the five stations",
               "GET /api/offers passes route handler, Better Auth, Zod, Data Access Layer and Drizzle ORM to PostgreSQL; "
               "invalid input returns 400, a site that is not verified gets 403, otherwise JSON with the offers and their distance.",
               "".join(b))


# ---------- Diagram 3: database --------------------------------------------

ROW, HEAD = 24, 32


def table(x, y, w, name, rows, auth=False):
    h = HEAD + ROW * len(rows)
    a = " cc c-auth" if auth else " cc c-db"
    # a bare table name is an identifier and stays English; "name · note" carries a translated note
    tn_attr, tn_text = ("", e(name)) if " " in name else (' translate="no"', _esc(name))
    out = [f'<rect class="mask" x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/>',
           f'<rect class="tbl{a}" x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/>',
           f'<path class="th{a}" d="M {x},{y + HEAD} V {y + 6} Q {x},{y} {x + 6},{y} H {x + w - 6} Q {x + w},{y} {x + w},{y + 6} V {y + HEAD} Z"/>',
           f'<text class="tn" x="{x + 12}" y="{y + 21}"{tn_attr}>{tn_text}</text>']
    for i, (field, mark) in enumerate(rows):
        ry = y + HEAD + ROW * i
        out.append(f'<line class="rl" x1="{x}" y1="{ry}" x2="{x + w}" y2="{ry}"/>')
        out.append(f'<text class="tf" x="{x + 12}" y="{ry + 16}">{e(field)}</text>')
        if mark:
            mw = round(len(mark) * 6.9 + 10)
            out.append(f'<rect class="tag" x="{x + w - 10 - mw}" y="{ry + 4}" width="{mw}" height="16" rx="2"/>')
            out.append(f'<text class="tg" x="{x + w - 10 - mw / 2}" y="{ry + 16}" text-anchor="middle">{mark}</text>')
    return "".join(out)


def database():
    W, H = 1120, 1528
    b = []
    b.append('<rect class="zone" x="16" y="16" width="792" height="784" rx="10"/>')
    b.append('<rect class="sw c-db" x="32" y="32" width="14" height="14" rx="3"/><text class="zt" x="54" y="44">Platform data</text><text class="zs" x="182" y="44">schema.ts · Level 1 (2026-11-26)</text>')
    b.append('<rect class="zone" x="824" y="16" width="288" height="784" rx="10"/>')
    b.append('<rect class="sw c-auth" x="840" y="32" width="14" height="14" rx="3"/><text class="zt" x="862" y="44">Login data</text><text class="zs" x="964" y="44">auth-schema.ts</text>')
    # relationships (behind tables; the arrow points to the referenced table)
    b.append(path("M 296,108 H 264", "db", "ah-db"))                                   # sites → companies
    b.append(path("M 528,132 H 560", "db", "ah-db"))                                   # sites → industrial_parks
    b.append(path("M 412,344 V 312", "db", "ah-db"))                                   # offers → sites
    b.append(label_left(422, 320, "OWNER", True))
    b.append(path("M 296,420 H 264", "db", "ah-db"))                                   # offers → material_categories
    b.append(path("M 560,420 H 528", "db", "ah-db"))                                   # enquiries → offers
    b.append(path("M 600,344 V 288 Q 600,280 592,280 H 528", "db", "ah-db"))           # enquiries → sites
    b.append(label_left(610, 316, "FROM · TO", True))
    b.append(path("M 148,624 V 496", "db", "ah-db"))                                   # attribute_definitions → material_categories
    b.append(path("M 560,568 H 528", "db", "ah-db"))                                   # offer_photos → offers
    b.append(path("M 840,252 H 528", "auth", "ah-auth"))                               # auth_users → sites
    b.append(label(684, 240, "1 ACCOUNT : 1 SITE", True))
    b.append(path("M 1072,436 H 1084 Q 1092,436 1092,428 V 116 Q 1092,108 1084,108 H 1072", "auth", "ah-auth"))
    b.append(path("M 1072,620 H 1096 Q 1104,620 1104,612 V 88 Q 1104,80 1096,80 H 1072", "auth", "ah-auth"))
    # tables
    b.append(table(32, 64, 232, "companies", [("id", "PK"), ("name", ""), ("vat_id", "UQ")]))
    b.append(table(296, 64, 232, "sites  · physical site", [("id", "PK"), ("company_id · park_id", "FK"), ("name · industry", ""),
                                                ("street_address · postal_code", ""), ("city · address_key", ""), ("latitude · longitude", ""),
                                                ("contact_name / email / phone", ""), ("verification_status", ""),
                                                ("capabilities · provenance", "")]))
    b.append(table(560, 64, 232, "industrial_parks", [("id", "PK"), ("slug", "UQ"), ("name · city", ""), ("latitude · longitude", ""),
                                                      ("radius_m · source_note", "")]))
    b.append(table(32, 344, 232, "material_categories", [("id", "PK"), ("key", "UQ"), ("name_en · name_de", ""), ("enabled", ""),
                                                         ("unit_keys", "JSON"), ("+ material_types · _forms", "")]))
    b.append(table(296, 344, 232, "offers", [("id", "PK"), ("site_id", "FK"), ("status · revision", ""), ("title · description", ""),
                                            ("category_id · type_id", "FK"), ("form_id · unit_key", "FK"),
                                            ("quantity · min_lot", ""), ("price_mode · price_amount", ""),
                                            ("expires_at · provenance", ""), ("delivery_options", "JSON"), ("attributes", "JSON")]))
    b.append(table(560, 344, 232, "enquiries", [("id", "PK"), ("offer_id", "FK"), ("from_site_id", "FK"), ("to_site_id", "FK"),
                                               ("topic · message", ""), ("response · responded_at", "")]))
    b.append(table(560, 552, 232, "offer_photos", [("offer_id", "PK"), ("data", "WebP"), ("stored_at", "")]))
    b.append(table(32, 624, 232, "attribute_definitions", [("id", "PK"), ("category_id", "FK"), ("key · data_type · unit", ""),
                                                          ("min_value · max_value", ""), ("forms · critical", "")]))
    b.append(table(296, 656, 232, "history  · all records", [("id", "PK"), ("entity · entity_id", ""), ("revision · action · status", ""),
                                                            ("site_id · note · snapshot", "")]))
    b.append(table(840, 64, 232, "auth_users", [("id", "PK"), ("name", ""), ("email", "UQ"), ("username", "UQ"),
                                                ("role", ""), ("site_id", "UQ"), ("company_name", ""), ("vat_id", ""),
                                                ("material_interest", ""), ("created_at · updated_at", "")], True))
    b.append(table(840, 368, 232, "auth_sessions", [("id", "PK"), ("user_id", "FK"), ("token", "UQ"), ("expires_at", ""),
                                                   ("ip_address · user_agent", "")], True))
    b.append(table(840, 552, 232, "auth_accounts", [("id", "PK"), ("user_id", "FK"), ("provider_id", ""), ("account_id", ""),
                                                   ("password (hash)", "")], True))
    b.append('<text class="q" x="840" y="728">+ auth_verifications (tokens)</text>')
    # Level 2 requests (own band; foreign keys into the tables above are named in the rows)
    rt = tr("Material requests")
    b.append('<rect class="zone" x="16" y="816" width="1096" height="376" rx="10"/>')
    b.append(f'<rect class="sw c-db" x="32" y="832" width="14" height="14" rx="3"/><text class="zt" x="54" y="844">{e(rt)}</text>'
             f'<text class="zs" x="{round(54 + len(rt) * 9.5 + 16)}" y="844">schema.ts · Level 2, part 1 (2026-11-27)</text>')
    b.append(path("M 560,904 H 528", "db", "ah-db"))                                   # request_responses → requests
    for i, t in enumerate(["LISTS IN ONE FIELD (JSON)", "type_ids, form_ids: suitable", "types and forms of material", "criteria: technical details,",
                           "required or preferred", "earlier versions: table history"]):
        b.append(f'<text class="{"lbl" if i == 0 else "q"}" x="32" y="{888 + 20 * i}">{e(t)}</text>')
    b.append(table(296, 864, 232, "requests", [("id", "PK"), ("site_id", "FK"), ("status · revision", ""), ("title · description", ""),
                                              ("category_id · unit_key", "FK"), ("origins · quantity · min_lot", ""),
                                              ("needed_from · needed_until", ""), ("frequency · max_price_amount", ""),
                                              ("evidence_status · provenance", ""), ("closure_reason · expires_at", ""),
                                              ("type_ids · form_ids", "JSON"), ("criteria", "JSON")]))
    b.append(table(560, 864, 232, "request_responses", [("id", "PK"), ("request_id", "FK"), ("from_site_id", "FK"), ("to_site_id", "FK"),
                                                       ("offer_id · optional", "FK"), ("request_revision", ""), ("message · reply", "")]))
    for i, t in enumerate(["MATCHES", "Matches are not stored. They are", "calculated anew from the current", "request and offer (matching.ts)"]):
        b.append(f'<text class="{"lbl" if i == 0 else "q"}" x="840" y="{888 + 20 * i}">{e(t)}</text>')
    # Level 2 negotiations and exchanges (own band below the requests)
    nt = tr("Negotiations and exchanges")
    b.append('<rect class="zone" x="16" y="1208" width="1096" height="304" rx="10"/>')
    b.append(f'<rect class="sw c-db" x="32" y="1224" width="14" height="14" rx="3"/><text class="zt" x="54" y="1236">{e(nt)}</text>'
             f'<text class="zs" x="{round(54 + len(nt) * 9.5 + 16)}" y="1236">schema.ts · Level 2, part 2 (2026-11-27)</text>')
    b.append(path("M 264,1296 H 296", "db", "ah-db"))                                   # proposal_revisions → negotiations
    b.append(path("M 560,1296 H 528", "db", "ah-db"))                                   # exchanges → negotiations
    b.append(path("M 676,1456 V 1488 Q 676,1496 668,1496 H 156 Q 148,1496 148,1488 V 1456", "db", "ah-db"))  # exchanges → accepted revision
    b.append(table(32, 1256, 232, "proposal_revisions", [("negotiation_id, revision", "PK"), ("proposed_by_site_id", "FK"),
                                                         ("quantity · unit_key", ""), ("payment_direction", ""),
                                                         ("price_amount · delivery_term", ""), ("named_place · freight_payer", ""),
                                                         ("freight_amount · valid_until", "")]))
    b.append(table(296, 1256, 232, "negotiations", [("id", "PK"), ("offer_id", "FK"), ("request_id · optional", "FK"),
                                                   ("offerer_site_id", "FK"), ("requester_site_id", "FK"), ("status · current_revision", ""),
                                                   ("accepted_revision · simulated", ""), ("decided_by_site_id", "FK")]))
    b.append(table(560, 1256, 232, "exchanges", [("id", "PK"), ("negotiation_id", "UQ"), ("accepted_revision", "FK"),
                                                ("status · revision", ""), ("planned_date · plan_note", ""),
                                                ("received_quantity", ""), ("quality_result · simulated", "")]))
    for i, t in enumerate(["ONE OPEN NEGOTIATION", "per offer and requesting site", "(enforced by the database)", "", "HISTORY",
                           "Earlier versions of an exchange", "are kept in the table history"]):
        if t:
            b.append(f'<text class="{"lbl" if t.isupper() else "q"}" x="840" y="{1280 + 20 * i}">{e(t)}</text>')
    more = [(680, "HISTORY"), (700, "one table for offers, requests,"), (720, "exchanges, contracts, site checks"),
            (748, "FURTHER TABLES"), (768, "units"), (788, "demo_cases (A–E, simulated)")]
    for y, t in more:
        b.append(f'<text class="{"lbl" if t.isupper() else "q"}" x="560" y="{y}">{e(t)}</text>')
    return svg("database", W, H, "KreiswertS database: main relationships",
               "Entity diagram: a company has sites, a site belongs to an industrial park and owns offers; offers reference the "
               "material catalogue and carry delivery options and attribute values as JSON lists on the row, a cover photo in offer_photos; "
               "enquiries link an offer with the sending and the receiving site; each login in auth_users belongs to exactly one site. "
               "A material request of a site keeps accepted types, forms and criteria as JSON lists and receives responses from other "
               "sites. A negotiation links an offer, the two sites and optionally a request; its proposal revisions are only inserted; "
               "an exchange points at the accepted revision. One table history keeps every saved state of offers, requests, exchanges, "
               "contracts and site verifications.",
               "".join(b))


# ---------- Diagram 3b: all tables at a glance --------------------------------
# Read from the schema files, so the counts follow the database. A table missing below stops the build:
# whoever adds a table names its group and kind here. KW_SCHEMA_DIR builds from another copy (e.g. HEAD).

SCHEMA_DIR = Path(os.environ.get("KW_SCHEMA_DIR", Path(__file__).resolve().parents[2] / "src/server/db"))

# group: (title, swatch, [(table, kind, purpose)]); kind: main | detail | link | history | ref | demo | login.
# Order = reading order, three per row; groups of equal size share a row so no zone stays half empty.
TABLE_GROUPS = [
    ("Companies and sites", "c-db", [
        ("companies", "main", "companies with VAT ID"),
        ("sites", "main", "sites of the companies"),
        ("industrial_parks", "ref", "industrial parks with location"),
    ]),
    ("History", "c-db", [
        ("history", "history", "earlier versions of all entries"),
        ("proposal_revisions", "history", "all proposals of a negotiation"),
        ("payment_events", "history", "all changes to a payment"),
    ]),
    ("Assessments", "c-db", [
        ("assessments", "main", "private cost and CO₂e comparisons"),
        ("impact_factors", "ref", "emission factors with version and source"),
        ("chain_consents", "main", "releases for the combined benefit"),
    ]),
    ("Material catalogue", "c-db", [
        ("material_categories", "ref", "e.g. plastics, metals – with units"),
        ("material_types", "ref", "types within a category"),
        ("material_forms", "ref", "e.g. bales, granulate, sheets"),
        ("units", "ref", "units with conversion factor"),
        ("attribute_definitions", "ref", "technical details per category"),
    ]),
    ("Offers", "c-db", [
        ("offers", "main", "material offer of a site"),
        ("offer_photos", "detail", "the photo of an offer"),
        ("enquiries", "main", "private question about one offer"),
        ("saved_searches", "main", "saved filters of a site"),
        ("notifications", "main", "notices about matching offers"),
        ("listing_interests", "main", "interest in an offer or request"),
        ("demo_cases", "demo", "illustrative cases A–E"),
    ]),
    ("Login (Better Auth)", "c-auth", [
        ("auth_users", "login", "user accounts"),
        ("auth_sessions", "login", "current logins"),
        ("auth_accounts", "login", "passwords in unreadable form (hash)"),
        ("auth_verifications", "login", "confirmation links"),
    ]),
    ("Material requests", "c-db", [
        ("requests", "main", "what a site needs, with criteria"),
        ("request_responses", "main", "responses to a request"),
    ]),
    ("Negotiations and exchanges", "c-db", [
        ("negotiations", "main", "two sites negotiate one offer"),
        ("exchanges", "main", "planned, completed or cancelled"),
    ]),
    ("Contracts and payments", "c-db", [
        ("contracts", "main", "unchangeable terms, two signatures"),
        ("payments", "main", "simulated payment of an exchange"),
    ]),
]
KIND_TAG = {"detail": "DETAIL", "link": "LINK", "history": "HISTORY", "ref": "REFERENCE", "demo": "DEMO"}


def schema_tables():
    names = []
    for f in ("schema.ts", "auth-schema.ts"):
        names += re.findall(r'pgTable\(\s*"([a-z_0-9]+)"', (SCHEMA_DIR / f).read_text(encoding="utf-8"))
    known = {t for _, _, ts in TABLE_GROUPS for t, _, _ in ts}
    unknown = sorted(set(names) - known)
    if unknown:
        sys.exit(f"build.py: tables without a group in TABLE_GROUPS: {', '.join(unknown)}")
    return set(names)


def table_groups():
    """TABLE_GROUPS limited to the tables that exist in the schema (a group without tables is left out)."""
    have = schema_tables()
    return [(g, c, [t for t in ts if t[0] in have]) for g, c, ts in TABLE_GROUPS if any(t[0] in have for t in ts)]


def tables_overview():
    groups = table_groups()
    W, COLS, GAP, PAD = 1120, 3, 16, 16
    zw = (W - 2 * PAD - (COLS - 1) * GAP) / COLS
    RH, TOP = 44, 64
    b, y = [], PAD
    for r in range(0, len(groups), COLS):
        row = groups[r:r + COLS]
        zh = TOP + RH * max(len(ts) for _, _, ts in row) + 8
        for i, (title, c, ts) in enumerate(row):
            x = PAD + i * (zw + GAP)
            b.append(f'<rect class="zone" x="{x:.1f}" y="{y}" width="{zw:.1f}" height="{zh}" rx="10"/>')
            b.append(f'<rect class="sw {c}" x="{x + 16:.1f}" y="{y + 18}" width="14" height="14" rx="3"/>'
                     f'<text class="zt" x="{x + 38:.1f}" y="{y + 30}">{e(title)}</text>')
            b.append(f'<text class="zs" x="{x + 38:.1f}" y="{y + 50}">{len(ts)} {e("tables" if len(ts) > 1 else "table")}</text>')
            for j, (name, kind, purpose) in enumerate(ts):
                ry = y + TOP + RH * j
                b.append(f'<line class="rl" x1="{x + 16:.1f}" y1="{ry}" x2="{x + zw - 16:.1f}" y2="{ry}"/>')
                b.append(f'<text class="tn" x="{x + 16:.1f}" y="{ry + 19}" translate="no">{_esc(name)}</text>')
                b.append(f'<text class="q" x="{x + 16:.1f}" y="{ry + 37}">{e(purpose)}</text>')
                if kind in KIND_TAG:
                    t = tr(KIND_TAG[kind])
                    tw = round(len(t) * 6.9 + 12)
                    b.append(f'<rect class="tag" x="{x + zw - 16 - tw:.1f}" y="{ry + 6}" width="{tw}" height="18" rx="2"/>'
                             f'<text class="tg" x="{x + zw - 16 - tw / 2:.1f}" y="{ry + 19}" text-anchor="middle">{e(t)}</text>')
        y += zh + GAP
    total = sum(len(ts) for _, _, ts in groups)
    return svg("tables", W, y - GAP + PAD, f"{total} {tr('tables of the KreiswertS database by area')}",
               tr("Every table of the database, grouped by area, with its purpose; a tag marks history, link, detail, "
                  "reference and demo tables, untagged rows are main records."),
               "".join(b))


def kind_counts():
    n = {}
    for _, _, ts in table_groups():
        for _, kind, _ in ts:
            n[kind] = n.get(kind, 0) + 1
    return n


# ---------- Diagram 4: status flows ------------------------------------------

def status():
    W, H = 1120, 792
    b = []
    # four states of 160 px with 136 px between them: the transition labels fit into the gaps in both languages
    X = [44, 340, 636, 932]
    SW = 160
    mid = [x + SW / 2 for x in X]

    def heading(y, title, sub):
        # the sub-title starts after the title, whose width depends on the language
        t = tr(title)
        return f'<text class="zt" x="44" y="{y}">{e(t)}</text><text class="zs" x="{round(44 + len(t) * 9.5 + 16)}" y="{y}">{e(sub)}</text>'

    def step(i, y, text, kind="main", marker="ah-main"):
        return path(f"M {X[i] + SW},{y} H {X[i + 1]}", kind, marker) + label((X[i] + SW + X[i + 1]) / 2, y - 26, text)

    b.append(heading(36, "Offer", "offers.status: draft, active, expired, closed"))
    b.append(step(0, 104, "PUBLISH"))
    b.append(step(1, 104, "DATE PASSES", "dash", "ah"))
    b.append(step(2, 104, "CLOSE", "bad", "ah-bad"))
    b.append(path(f"M {mid[1]},76 V 60 Q {mid[1]},52 {mid[1] + 8},52 H {mid[3] - 8} Q {mid[3]},52 {mid[3]},60 V 76", "bad", "ah-bad"))
    b.append(label((mid[1] + mid[3]) / 2, 44, "CLOSE"))
    b.append(path(f"M {mid[2]},132 V 148 Q {mid[2]},156 {mid[2] - 8},156 H {mid[1] + 8} Q {mid[1]},156 {mid[1]},148 V 132", "main", "ah-main"))
    b.append(label((mid[1] + mid[2]) / 2, 164, "RENEW · VALIDATED AGAIN"))
    b.append(state(X[0], 76, SW, "Draft", "May be incomplete", "cc c-open"))
    b.append(state(X[1], 76, SW, "Active", "In search and map", "cc c-run"))
    b.append(state(X[2], 76, SW, "Expired", "Can be renewed", "cc c-open"))
    b.append(state(X[3], 76, SW, "Closed", "Remains stored", "stop", end=True))
    b.append(heading(236, "Site", "sites.verification_status: pending, verified, declined"))
    b.append(step(0, 304, "VERIFY"))
    b.append(step(1, 304, "DECLINE", "bad", "ah-bad"))
    b.append(path(f"M {mid[0]},332 V 348 Q {mid[0]},356 {mid[0] + 8},356 H {mid[2] - 8} Q {mid[2]},356 {mid[2]},348 V 332", "bad", "ah-bad"))
    b.append(label((mid[0] + mid[2]) / 2, 364, "DECLINE · WITH A NOTE"))
    b.append(state(X[0], 276, SW, "Pending", "Profile + drafts only", "cc c-open"))
    b.append(state(X[1], 276, SW, "Verified", "Full access", "done"))
    b.append(state(X[2], 276, SW, "Declined", "Read only", "stop"))
    b.append('<text class="q" x="868" y="296">Only the administrator decides.</text><text class="q" x="868" y="316">Decisions can be changed later.</text><text class="q" x="868" y="336">Every change is recorded.</text>')
    b.append(heading(436, "Negotiation", "negotiations.status: open, agreed, declined, withdrawn"))
    b.append(step(0, 504, "ACCEPT"))
    b.append(path(f"M {mid[0]},476 V 460 Q {mid[0]},452 {mid[0] + 8},452 H {mid[2] - 8} Q {mid[2]},452 {mid[2]},460 V 476", "bad", "ah-bad"))
    b.append(label((mid[0] + mid[2]) / 2, 444, "DECLINE"))
    b.append(path(f"M {mid[0]},532 V 548 Q {mid[0]},556 {mid[0] + 8},556 H {mid[3] - 8} Q {mid[3]},556 {mid[3]},548 V 532", "bad", "ah-bad"))
    b.append(label((mid[0] + mid[3]) / 2, 564, "WITHDRAW"))
    b.append(state(X[0], 476, SW, "Open", "Under negotiation", "cc c-run"))
    b.append(state(X[1], 476, SW, "Agreed", "Terms are final", "done", end=True))
    b.append(state(X[2], 476, SW, "Declined", "Proposals are kept", "stop", end=True))
    b.append(state(X[3], 476, SW, "Withdrawn", "Proposals are kept", "stop", end=True))
    b.append(heading(636, "Exchange", "exchanges.status: planned, completed, cancelled"))
    b.append(step(0, 704, "RECORD RECEIPT"))
    b.append(path(f"M {mid[0]},732 V 748 Q {mid[0]},756 {mid[0] + 8},756 H {mid[2] - 8} Q {mid[2]},756 {mid[2]},748 V 732", "bad", "ah-bad"))
    b.append(label((mid[0] + mid[2]) / 2, 764, "CANCEL · WITH A REASON"))
    b.append(state(X[0], 676, SW, "Planned", "Both sites can move it", "cc c-run"))
    b.append(state(X[1], 676, SW, "Completed", "Quantity + quality", "done", end=True))
    b.append(state(X[2], 676, SW, "Cancelled", "No delivery recorded", "stop", end=True))
    b.append('<text class="q" x="868" y="696">Possible after an agreement.</text><text class="q" x="868" y="716">Simulated exchanges do not</text><text class="q" x="868" y="736">count as real results.</text>')
    return svg("status", W, H, "Offer lifecycle, site verification, negotiation and exchange",
               "An offer moves from draft to active and is closed by its owner; an active offer past its expiry date counts as "
               "expired and can be renewed or closed. A site is pending until the administrator verifies or declines it. "
               "A negotiation stays open while counterproposals add revisions and ends agreed, declined or withdrawn; an exchange "
               "of an agreed negotiation ends completed or cancelled.",
               "".join(b))


def state(x, y, w, name, sub, kind="", end=False):
    cx = x + w / 2
    inv = " inv" if kind in ("focal", "done") else ""
    out = [f'<rect class="mask" x="{x}" y="{y}" width="{w}" height="56" rx="6"/>',
           f'<rect class="node {kind}" x="{x}" y="{y}" width="{w}" height="56" rx="6"/>']
    if end:
        out.append(f'<rect class="endring{inv}" x="{x + 4}" y="{y + 4}" width="{w - 8}" height="48" rx="4"/>')
    out.append(f'<text class="sn{inv}" x="{cx}" y="{y + 25}" text-anchor="middle">{e(name)}</text>')
    out.append(f'<text class="q{inv}" x="{cx}" y="{y + 45}" text-anchor="middle">{e(sub)}</text>')
    return "".join(out)


# ---------- icons ------------------------------------------------------------

ICONS = {
    "layers": '<path d="M12 3 3 8l9 5 9-5-9-5Z"/><path d="m3 13 9 5 9-5"/><path d="m3 18 9 5 9-5" opacity=".0"/>',
    "route": '<circle cx="5" cy="6" r="2"/><circle cx="19" cy="18" r="2"/><path d="M7 6h7a3 3 0 0 1 0 6H10a3 3 0 0 0 0 6h7"/>',
    "plug": '<path d="M9 3v5M15 3v5M6 8h12v3a6 6 0 0 1-12 0V8ZM12 17v4"/>',
    "list": '<path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.5" cy="6" r="1"/><circle cx="4.5" cy="12" r="1"/><circle cx="4.5" cy="18" r="1"/>',
    "db": '<ellipse cx="12" cy="5.5" rx="7.5" ry="2.5"/><path d="M4.5 5.5v13c0 1.4 3.4 2.5 7.5 2.5s7.5-1.1 7.5-2.5v-13M4.5 12c0 1.4 3.4 2.5 7.5 2.5s7.5-1.1 7.5-2.5"/>',
    "flow": '<rect x="3" y="4" width="6" height="6" rx="1"/><rect x="15" y="14" width="6" height="6" rx="1"/><path d="M9 7h4a2 2 0 0 1 2 2v5"/>',
    "tool": '<path d="M14.5 5.5a4 4 0 0 0 5 5L12 18a2.1 2.1 0 0 1-3-3l7.5-7.5Z"/><path d="m9 15-5 5"/>',
    "plus": '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M12 8v8M8 12h8"/>',
    "grid": '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="m15 17.5 2 2 4-4"/>',
    "box": '<path d="M21 8 12 3 3 8v8l9 5 9-5V8Z"/><path d="m3 8 9 5 9-5M12 13v8"/>',
    "api": '<path d="M8 4H6a2 2 0 0 0-2 2v4l-2 2 2 2v4a2 2 0 0 0 2 2h2M16 4h2a2 2 0 0 1 2 2v4l2 2-2 2v4a2 2 0 0 1-2 2h-2"/>',
    "match": '<circle cx="9" cy="12" r="6"/><circle cx="15" cy="12" r="6"/>',
    "fn": '<path d="M10 20c2 0 2.5-2 3-5l1.5-8c.5-2.5 1.5-4 3.5-4M8 10h8"/>',
}


def icon(name):
    return (f'<svg class="ic" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" '
            f'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


def h2(num, ic, text, ident):
    return f'<h2 id="{ident}">{icon(ic)}<span><span class="num">{num}</span>{e(text)}</span></h2>'


def code(src):
    return f'<pre><code>{e(src)}</code></pre>'


# ---------- page -------------------------------------------------------------

CSS = r"""
:root{--node:#3f5a1f;--node-t:#edf3e4;--fe:#0369a1;--fe-t:#e0f2fe;--app:#7e3fbf;--app-t:#f3eafc;--auth:#8a4f00;--auth-t:#fcefdc;--zod:#0f766e;--zod-t:#dcf3ef;--dal:#4338ca;--dal-t:#e9e8fc;--db:#a03d6e;--db-t:#f9e7f0;--open:#755f00;--open-t:#fbf4d2;--run:#15803d;--run-t:#dcfce7;--ok:#15803d;--ok-t:#dcfce7;--ok-solid:#15803d;--dal-solid:#4338ca;--canvas:#f6f6f3;--surface:#fff;--ink:#1c2030;--muted:#555c6c;--line:#e2e3e8;--line-strong:#c4c7d0;--brand:#1c2030;--on-brand:#fff;--on-brand-muted:#d9dcf7;--mint:#eceafd;--zone:#f8f8f6;--danger:#b42318;--danger-soft:#fdecea;--code:#f0f0ec;--accent-line:#4338ca;--wait:#755f00;color-scheme:light}
:root[data-theme=dark],:root.dark{--node:#b5d98a;--node-t:#1f2a14;--fe:#7dd3fc;--fe-t:#0c2a3a;--app:#c9a7f7;--app-t:#2a1f40;--auth:#f2bd6b;--auth-t:#352712;--zod:#5eead4;--zod-t:#0b2f2b;--dal:#a5b4fc;--dal-t:#232650;--db:#f5a3c8;--db-t:#38192a;--open:#ecd36a;--open-t:#332c0e;--run:#86efac;--run-t:#12301d;--ok:#86efac;--ok-t:#12301d;--ok-solid:#166534;--dal-solid:#4f46e5;--canvas:#0f1115;--surface:#171a21;--ink:#e8eaf0;--muted:#a3a9b7;--line:#2a2e38;--line-strong:#434957;--brand:#e8eaf0;--on-brand:#fff;--on-brand-muted:#dfe1ff;--mint:#232650;--zone:#1c1f27;--danger:#f5a3a3;--danger-soft:#3a1f22;--code:#21252e;--accent-line:#a5b4fc;--wait:#ecd36a;color-scheme:dark}
*{box-sizing:border-box}
html{scroll-padding-top:72px}
.topbar{position:sticky;top:0;z-index:10;background:var(--canvas);border-bottom:1px solid var(--line)}
.topbar .in{max-inline-size:1200px;margin-inline:auto;padding:10px 32px;display:flex;align-items:center;gap:16px;flex-wrap:wrap}
.topbar .brand{font-weight:700;font-size:16px;margin-right:auto}
.seg{display:inline-flex;border:1px solid var(--line-strong);border-radius:8px;overflow:hidden;background:var(--surface)}
.seg a,.seg button{font:600 14px/1 Inter,ui-sans-serif,system-ui,sans-serif;color:var(--ink);background:transparent;border:0;padding:9px 14px;text-decoration:none;cursor:pointer;display:inline-flex;align-items:center;gap:6px;min-block-size:36px}
.seg>*+*{border-left:1px solid var(--line-strong)}
.seg a[aria-current=page],.seg button[aria-pressed=true]{background:var(--dal-solid);color:var(--on-brand)}
.seg a:hover:not([aria-current=page]),.seg button:hover:not([aria-pressed=true]){background:var(--zone)}
.seg a:focus-visible,.seg button:focus-visible{outline:2px solid var(--dal);outline-offset:-2px}
@media (max-width:560px){.topbar .in{padding:8px 16px;gap:8px}.topbar .brand{flex-basis:100%}}

html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--canvas);color:var(--ink);font:16px/1.6 Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-inline-size:1200px;margin-inline:auto;padding:48px 32px 64px}
header.hero{display:grid;gap:16px;margin-bottom:48px}
.eyebrow{font:600 13px/1.4 ui-monospace,"SF Mono",Menlo,Consolas,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);margin:0}
h1{font-size:44px;line-height:1.1;margin:0;font-weight:700;letter-spacing:-.01em;text-wrap:balance}
.lead{font-size:19px;line-height:1.55;margin:0;text-wrap:pretty}
h2{display:flex;align-items:center;gap:12px;font-size:28px;line-height:1.2;margin:0 0 8px;font-weight:700;text-wrap:balance}
h2 .num{font:600 15px/1 ui-monospace,"SF Mono",Menlo,monospace;color:var(--muted);margin-right:12px}
h3{font-size:20px;line-height:1.25;margin:0;font-weight:650;text-wrap:balance}
.ic{inline-size:28px;block-size:28px;flex:none;padding:6px;box-sizing:content-box;border-radius:8px;background:var(--mint);color:var(--ink)}
section{margin-top:64px}
section>p.intro{margin:0 0 24px;text-wrap:pretty}
/* running text ends on the same right edge as the content below: short = full width, long (.cols) = two columns (text-format §3) */
.cols{columns:2 28em;column-gap:32px;orphans:2;widows:2}
.leads{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px 32px}.leads .all{grid-column:1/-1}
/* justified prose: long paragraphs in wide columns only; text with code stays ragged (code does not break and tears gaps), narrow screens too (text-format §4) */
@media (min-width:60em){:is(.lead,section>p.intro,figure>figcaption,.tfewer p,.comp>p):not(:has(code)){text-align:justify;hyphens:auto}}
.stack{display:grid;grid-template-columns:1.15fr 1fr 1.25fr .95fr;gap:16px;margin-top:8px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:20px;min-width:0}
.card .k{font:600 13px/1.4 ui-monospace,"SF Mono",Menlo,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin:0 0 8px}
.card .v{font-size:17px;font-weight:600;margin:0;line-height:1.4}
.card .v span{display:block;font-weight:400;font-size:15px;color:var(--muted)}
figure{margin:0;background:var(--surface);border:1px solid var(--line);border-radius:8px;overflow:hidden}
.scroll{overflow-x:auto;scrollbar-width:thin;scrollbar-color:var(--line-strong) transparent;padding:16px}
.scroll::-webkit-scrollbar{height:6px;width:6px}.scroll::-webkit-scrollbar-track{background:transparent}
.scroll::-webkit-scrollbar-thumb{background:var(--line-strong);border-radius:3px}
.dg{display:block;width:100%;height:auto}
figcaption{border-top:1px solid var(--line);padding:14px 20px;font-size:15px;line-height:1.5}
.rules{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin-top:16px}
.rules .card{display:flex;gap:12px;align-items:flex-start}
.rules.four{grid-template-columns:repeat(4,minmax(0,1fr))}.rules .card p{margin:0}.rules .card p b{display:block;margin-bottom:4px}
.badge{flex:none;inline-size:28px;block-size:28px;border-radius:6px;display:grid;place-items:center;font:700 14px/1 ui-monospace,monospace;background:var(--mint);color:var(--ink)}
.badge.no{background:var(--danger-soft);color:var(--danger)}
.roles{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1.1fr);gap:16px;margin-top:16px;align-items:start}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px;padding:0;list-style:none}
.chips li{font:13px/1.4 ui-monospace,"SF Mono",Menlo,monospace;padding:4px 10px;border-radius:4px;background:var(--mint);border:1px solid var(--line)}
.chips li.plus{background:var(--dal-solid);color:var(--on-brand);border-color:var(--dal-solid)}
.roles p{margin:8px 0 0}
.ways{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1.1fr) minmax(0,.85fr);gap:16px;align-items:start}
.ways .card{display:grid;gap:12px}
.ways .card p{margin:0}
.ways .card.no{border-color:var(--danger);background:var(--danger-soft)}
.mini{display:flex;flex-wrap:wrap;align-items:center;gap:6px;font:13px/1.4 ui-monospace,"SF Mono",Menlo,monospace}
.mini b{font-weight:400;white-space:nowrap;display:inline-flex;align-items:center;gap:6px}.mini span{padding:3px 8px;border:1px solid var(--line-strong);border-radius:4px;background:var(--surface)}
.mini i{font-style:normal;color:var(--muted)}
pre{margin:0;background:var(--code);border-radius:6px;padding:12px 14px;overflow-x:auto;font:13.5px/1.55 ui-monospace,"SF Mono",Menlo,Consolas,monospace;
scrollbar-width:thin;scrollbar-color:var(--line-strong) transparent}
pre::-webkit-scrollbar{height:6px}pre::-webkit-scrollbar-thumb{background:var(--line-strong);border-radius:3px}
code{font-family:ui-monospace,"SF Mono",Menlo,Consolas,monospace;font-size:.92em}
p code,td code,li code,figcaption code{display:inline-block;max-inline-size:100%;background:var(--code);padding:0 5px;border-radius:4px;overflow-wrap:anywhere;line-height:1.45;vertical-align:baseline}
.tw{background:var(--surface);border:1px solid var(--line);border-radius:8px;overflow-x:auto;scrollbar-width:thin;scrollbar-color:var(--line-strong) transparent}
.tw::-webkit-scrollbar{height:6px}.tw::-webkit-scrollbar-thumb{background:var(--line-strong);border-radius:3px}
table{border-collapse:collapse;width:100%;min-width:760px;font-size:15px;line-height:1.45}
th,td{text-align:left;padding:10px 16px;border-bottom:1px solid var(--line);vertical-align:top}
/* long paths and names may break anywhere, so the table fits its frame instead of scrolling */
.tw td{overflow-wrap:anywhere}
th{font:600 13px/1.4 ui-monospace,"SF Mono",Menlo,monospace;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);background:var(--zone)}
tr:last-child td{border-bottom:0}
td.m{font-family:ui-monospace,"SF Mono",Menlo,monospace;font-size:14px;white-space:nowrap}
.verb{display:inline-block;min-width:44px;font:700 12px/1.6 ui-monospace,monospace;padding:0 6px;border-radius:3px;background:var(--mint);text-align:center}
.st{white-space:nowrap;font-weight:600}
.st.ok{color:var(--ok)}.st.wait{color:var(--wait)}
.two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:24px;align-items:start}
.two h3{margin-bottom:12px}
.steps{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;counter-reset:s}
.steps li{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:20px;counter-increment:s;display:grid;gap:8px;align-content:start}
.steps li::before{content:counter(s);font:700 15px/1 ui-monospace,monospace;inline-size:30px;block-size:30px;border-radius:6px;display:grid;place-items:center;background:var(--ink);color:var(--canvas)}
.steps b{font-size:17px}
.steps p{margin:0;font-size:15px}
.cmds{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;align-items:start}
.setup{margin-top:48px;display:grid;gap:12px}.setup>p{margin:0}
/* one card per system; subgrid keeps step n on the same line in all three */
.osgrid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px;margin-block:8px}.osb{display:grid;grid-row:span 6;grid-template-rows:subgrid;row-gap:20px}
.osh{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin:0}.osh b{font-size:17px}.osh span{font-size:14px;color:var(--muted)}.ossteps{list-style:none;margin:0;padding:0;display:grid;grid-row:span 5;grid-template-rows:subgrid}.ossteps li{display:grid;align-content:start;grid-template-columns:24px minmax(0,1fr);column-gap:10px;row-gap:4px;align-items:start}.ossteps li>*:not(.n){grid-column:2}.ossteps .n{grid-row:1;inline-size:24px;block-size:24px;border-radius:5px;background:var(--ink);color:var(--canvas);display:grid;place-items:center;font:700 13px/1 ui-monospace,monospace}.ossteps b{font-size:15px;line-height:24px}.ossteps .note{margin:0;font-size:14px}.ossteps .box{background:var(--code);border-radius:6px;padding:8px 10px;display:grid;gap:6px}.ossteps .box code{display:block;background:none;padding:0 0 0 16px;text-indent:-16px;border-radius:0;font:13px/1.5 ui-monospace,"SF Mono",Menlo,Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere;max-inline-size:none}
.cmds .card{display:grid;gap:10px;align-content:start}
footer{margin-top:64px;padding-top:24px;border-top:1px solid var(--line);font-size:15px}
footer p{margin:0}
a{color:inherit;text-underline-offset:3px}
.c-fe{--c:var(--fe);--t:var(--fe-t)}.c-app{--c:var(--app);--t:var(--app-t)}.c-auth{--c:var(--auth);--t:var(--auth-t)}.c-zod{--c:var(--zod);--t:var(--zod-t)}.c-dal{--c:var(--dal);--t:var(--dal-t)}.c-db{--c:var(--db);--t:var(--db-t)}.c-open{--c:var(--open);--t:var(--open-t)}.c-run{--c:var(--run);--t:var(--run-t)}
.node.cc{fill:var(--t);stroke:var(--c);stroke-width:1.4}
.tag.cc{stroke:var(--c)}.tg.cc{fill:var(--c)}
.tbl.cc{stroke:var(--c);stroke-width:1.3}.th.cc{fill:var(--t)}
.sw{fill:var(--c)}
.node.stop{fill:var(--danger-soft);stroke:var(--danger);stroke-width:1.4}
.ar.auth{stroke:var(--auth)}.ar.db{stroke:var(--db)}
.mk.auth{fill:var(--auth)}.mk.db{fill:var(--db)}
.key{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0 0;padding:0;list-style:none}
.key li{display:flex;align-items:center;gap:8px;padding:6px 12px 6px 8px;border-radius:6px;background:var(--t);border:1px solid var(--c);font-size:15px;line-height:1.3}
.key li i{flex:none;inline-size:14px;block-size:14px;border-radius:3px;background:var(--c)}
.key li b{font-weight:650}
.key li span{font:13px/1.3 ui-monospace,"SF Mono",Menlo,monospace}
.key li.err{--c:var(--danger);--t:var(--danger-soft)}
.keyhead{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}
.chip{display:inline-block;padding:1px 8px;border-radius:4px;background:var(--t);border:1px solid var(--c);font:13.5px/1.5 ui-monospace,"SF Mono",Menlo,monospace;white-space:nowrap}
.dot{display:inline-block;inline-size:12px;block-size:12px;border-radius:3px;background:var(--c);margin-right:8px;vertical-align:-1px}
.mini span[class*="c-"]{background:var(--t);border-color:var(--c)}
.badge.ok{background:var(--ok-t);color:var(--ok)}.badge.zd{background:var(--zod-t);color:var(--zod)}
.st.ready{color:var(--dal)}.st.later{color:var(--muted)}

.c-rule{--c:var(--ink);--t:var(--zone)}.c-node{--c:var(--node);--t:var(--node-t)}
.toc{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0 0;padding:0;list-style:none}
.toc a{display:inline-block;padding:4px 12px;border:1px solid var(--line-strong);border-radius:6px;background:var(--surface);text-decoration:none;font-size:15px}
.toc a:hover{background:var(--zone)}
.toc a:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.kpis{display:grid;grid-template-columns:repeat(3,minmax(0,.8fr)) minmax(0,1.6fr);gap:16px;margin-bottom:16px}
.kpi{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:16px 20px;display:grid;gap:4px;align-content:start}
.kpi b{font-size:32px;line-height:1.1;font-variant-numeric:tabular-nums}
.kpi.ok b{color:var(--ok)}.kpi.c-open b{color:var(--open)}
.kpi span{font-size:15px}
.tkinds{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin-bottom:24px}
@media (max-width:900px){.tkinds{grid-template-columns:repeat(2,minmax(0,1fr))}}@media (max-width:560px){.tkinds{grid-template-columns:minmax(0,1fr)}}
.tkinds .kpi p{margin:4px 0 0;font-size:15px;line-height:1.5;text-wrap:pretty}
.tfewer{margin-top:24px;display:grid;gap:8px}.tfewer p{margin:0;text-wrap:pretty}
.tsub{margin:48px 0 8px}
.terms{margin:16px 0 0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px}
.term{display:grid;grid-row:span 5;grid-template-rows:subgrid;row-gap:0}.term h4{font-size:18px;line-height:1.3;margin:0 0 12px;font-weight:650;text-wrap:balance}
.term dl{margin:0;display:grid;grid-row:span 3;grid-template-rows:subgrid}.term dl>div{border-top:1px solid var(--line);padding-block:12px}.term dl>div:last-child{padding-bottom:0}
.term dt{font-weight:600}.term dd{margin:2px 0 0;font-size:15px;line-height:1.5;text-wrap:pretty}
.sk{display:block;inline-size:100%;max-inline-size:340px;block-size:auto;margin:0 auto 16px;fill:none;stroke:var(--line-strong);stroke-width:1.25;stroke-linecap:round;stroke-linejoin:round}
.sk rect{fill:var(--zone)}.sk .on rect,.sk path.on{fill:var(--t);stroke:color-mix(in srgb,var(--c) 45%,var(--line))}.sk path:not(.on):not(.ln){stroke:var(--muted)}
.sk text{fill:var(--ink);stroke:none;font-size:13px;text-anchor:middle}.sk .cap{font-size:12px}.sk .l text{text-anchor:start}.sk .b{font-weight:600}
.errs{list-style:none;margin:0 0 20px;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px 16px;font-size:15px;line-height:1.4}.errs li{display:flex;gap:10px;align-items:baseline}.errs b{font:700 14px/1.4 ui-monospace,"SF Mono",Menlo,monospace}
@media (max-width:1000px){.terms,.errs{grid-template-columns:repeat(2,minmax(0,1fr))}}@media (max-width:660px){.terms,.errs{grid-template-columns:minmax(0,1fr)}.term,.term dl{grid-row:auto;grid-template-rows:none}}
.bar{block-size:8px;border-radius:4px;background:var(--line);overflow:hidden;inline-size:100%}
.bar i{display:block;block-size:100%;background:var(--ok)}
.bar.big{block-size:12px;margin-top:6px}
.stlegend{list-style:none;display:flex;flex-wrap:wrap;gap:8px 18px;padding:0;margin:0 0 12px;font-size:15px;align-items:center}
.stlegend li{display:flex;align-items:center;gap:8px}
.stlegend li i{font-style:normal;inline-size:28px;block-size:22px;display:grid;place-items:center;border-radius:4px;border:1px solid var(--line)}
.stlegend li.note{flex-basis:100%}
.s-done i,td.s-done{background:var(--ok-t)}
.s-part i,td.s-part{background:var(--open-t)}
.stlegend .s-later i{border-style:dashed}
td.s-na{color:var(--muted)}
table.fns{table-layout:fixed;min-width:880px}table.fns th:nth-child(1){width:27%}table.fns th:nth-child(2){width:25%}table.fns th:nth-child(3){width:30%}table.fns th:nth-child(4){width:18%}table.fns td.m{white-space:normal}.fnl{display:grid;gap:2px}.fnl span{overflow-wrap:anywhere}table.fns .chip{white-space:normal}table.fns .chip .nw{white-space:nowrap}
table.fm{min-width:880px;table-layout:fixed}table.fm th:nth-child(1){width:28%}table.fm th:nth-child(2),table.fm th:nth-child(3),table.fm th:nth-child(4){width:15%}table.fm th:nth-child(6){width:128px}table.fm .pcell{min-width:0}
table.fm td{font-size:14px}
table.fm td i{font-style:normal;margin-right:2px}
table.fm td:first-child{min-width:0}
.fd{display:block;font-size:14px;color:var(--muted);margin-top:2px}
tr.grp td{background:var(--zone);font-weight:700;font-size:15px}
.gnum{display:inline-grid;place-items:center;inline-size:24px;block-size:24px;border-radius:5px;background:var(--ink);color:var(--canvas);font:700 13px/1 ui-monospace,monospace;margin-right:10px}
.due{margin-left:12px;font:600 12px/1 ui-monospace,"SF Mono",Menlo,monospace;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
.pcell{display:flex;align-items:center;gap:8px;min-width:130px}
.pcell .bar{flex:1}
.pcell span{font-variant-numeric:tabular-nums;font-size:14px;min-width:44px;text-align:right}
.comps{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;align-items:start}
.comp{background:var(--surface);border:1px solid var(--c);border-radius:8px;padding-bottom:20px;overflow:hidden;min-width:0}
.comp.wide{grid-column:1/-1}.comp.wide .fns{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:32px}.comp.wide .fns>div{min-width:0}
.comp header{display:flex;align-items:center;gap:10px;padding:14px 20px;background:var(--t);border-bottom:1px solid var(--c);flex-wrap:wrap}
.comp header h3{margin:0}
.comp .sw{inline-size:14px;block-size:14px;border-radius:3px;background:var(--c);flex:none}
.comp .stn{margin-left:auto;font:600 12px/1.3 ui-monospace,"SF Mono",Menlo,monospace;letter-spacing:.06em;text-transform:uppercase;color:var(--c)}
.comp>p,.comp>ul,.comp>dl{margin-inline:20px}
.comp>p{margin-top:14px;margin-bottom:0}
.comp>p.lbl2{font:600 12px/1.3 ui-monospace,"SF Mono",Menlo,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin:18px 20px 8px}
.files{list-style:none;padding:0;display:flex;flex-wrap:wrap;gap:6px;margin-block:0}
.files li{font:13px/1.5 ui-monospace,"SF Mono",Menlo,monospace;padding:1px 8px;border-radius:4px;background:var(--t);border:1px solid var(--c);overflow-wrap:anywhere}
.fns{margin-block:0}
.fns dt{font:600 13.5px/1.4 ui-monospace,"SF Mono",Menlo,monospace;overflow-wrap:anywhere}
.fns dt+dd{margin:2px 0 10px;font-size:15px}
.det{margin-block:0;padding-left:20px;font-size:15px}
.det li+li{margin-top:4px}
.conv{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;margin-bottom:16px;align-items:start}
.conv .card p{margin:0}.conv .card p+p{font-size:15px}
table.api{min-width:760px;table-layout:fixed}table.api th:nth-child(1){width:29%}table.api th:nth-child(2){width:13%}table.api th:nth-child(3){width:18%}table.api th:nth-child(5){width:96px}
table.api td{font-size:14px}
table.api td.m{white-space:normal}table.api .chip{white-space:normal}table.api td:nth-child(2){min-width:130px}
table.api td{vertical-align:middle}table.api td:nth-child(4){min-width:280px}
td.in{font-family:ui-monospace,"SF Mono",Menlo,monospace;font-size:13px}
.ast{display:inline-flex;gap:6px;align-items:center;white-space:nowrap;padding:1px 8px;border-radius:4px;font-size:13.5px;font-weight:600;border:1px solid transparent}
.ast i,.stlegend li i{font-style:normal}
.a-live i,.ast.a-live{background:var(--ok-t);color:var(--ok)}
.a-planned i,.ast.a-planned{background:var(--open-t);color:var(--open)}
.a-proposed i,.ast.a-proposed{border:1px dashed var(--line-strong)}
@media (max-width:900px){.comps,.conv,.comp.wide .fns{grid-template-columns:minmax(0,1fr)}.kpis{grid-template-columns:repeat(3,minmax(0,1fr))}.kpi.wide{grid-column:1/-1}}
@media (max-width:480px){.kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}
/* SVG roles */
.bg{fill:var(--surface)}
.zone{fill:var(--zone);stroke:var(--line);stroke-width:1}
.mask{fill:var(--surface)}
.node{fill:var(--surface);stroke:var(--ink);stroke-width:1.1}
.node.focal{fill:var(--dal-solid);stroke:var(--dal-solid)}.node.done{fill:var(--ok-solid);stroke:var(--ok-solid)}
.node.store{fill:var(--mint);stroke:var(--ink)}
.node.bad{fill:var(--danger-soft);stroke:var(--danger);stroke-dasharray:5 4}
.endring{fill:none;stroke:var(--line-strong);stroke-width:1}.endring.inv{stroke:var(--on-brand-muted);opacity:.6}
.tag{fill:none;stroke:var(--line-strong);stroke-width:1}.tag.inv{stroke:var(--on-brand-muted)}
text{font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif}
.tg{font:600 11px ui-monospace,"SF Mono",Menlo,monospace;letter-spacing:.06em;fill:var(--muted)}
.tg.inv{fill:var(--on-brand-muted)}
.nm{font-size:15px;font-weight:650;fill:var(--ink)}
.sub{font:12px ui-monospace,"SF Mono",Menlo,monospace;fill:var(--muted)}
.q{font-size:13px;fill:var(--ink)}
.nm.inv,.q.inv{fill:var(--on-brand)}.sub.inv{fill:var(--on-brand-muted)}
.sn{font:650 14px ui-monospace,"SF Mono",Menlo,monospace;fill:var(--ink)}.sn.inv{fill:var(--on-brand)}
.req{font:650 15px ui-monospace,"SF Mono",Menlo,monospace;fill:var(--ink)}
.zt{font-size:16px;font-weight:700;fill:var(--ink)}
.zs{font:12px ui-monospace,"SF Mono",Menlo,monospace;fill:var(--muted)}
.lbl{font:600 11px ui-monospace,"SF Mono",Menlo,monospace;letter-spacing:.06em;fill:var(--muted)}
.lbl.bad{fill:var(--danger)}
.lm{fill:var(--surface)}.lm.z{fill:var(--zone)}
.lg{font-size:13px;fill:var(--ink)}
.rule{stroke:var(--line);stroke-width:1}
.ar{fill:none;stroke:var(--muted);stroke-width:1.4}
.ar.main{stroke:var(--accent-line);stroke-width:1.8}
.ar.dash{stroke-dasharray:5 4}
.ar.bad{stroke:var(--danger)}
.mk{fill:var(--muted)}.mk.main{fill:var(--accent-line)}.mk.bad{fill:var(--danger)}
.tbl{fill:var(--surface);stroke:var(--ink);stroke-width:1.1}
.th{fill:var(--mint)}.th.auth{fill:var(--zone)}
.tn{font:650 14px ui-monospace,"SF Mono",Menlo,monospace;fill:var(--ink)}
.tf{font:12.5px ui-monospace,"SF Mono",Menlo,monospace;fill:var(--ink)}
.rl{stroke:var(--line);stroke-width:1}
@media (max-width:900px){.leads,.stack,.rules,.ways,.two,.cmds,.roles,.osgrid{grid-template-columns:minmax(0,1fr)}.osb{grid-row:auto;grid-template-rows:auto}.ossteps{grid-row:auto;grid-template-rows:none;gap:16px}.steps{grid-template-columns:repeat(2,minmax(0,1fr))}h1{font-size:36px}}
@media (max-width:1100px){.rules.four{grid-template-columns:repeat(2,minmax(0,1fr))}}@media (max-width:560px){.rules.four{grid-template-columns:minmax(0,1fr)}.wrap{padding:32px 16px 48px}.steps{grid-template-columns:minmax(0,1fr)}h1{font-size:30px}h2{font-size:24px}.lead{font-size:17px}th,td{padding:8px 12px}}
@media print{.scroll{overflow:visible}}
"""

MARKERS = ('<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false"><defs>'
           '<marker id="ah" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon class="mk" points="0 0, 8 3, 0 6"/></marker>'
           '<marker id="ah-main" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon class="mk main" points="0 0, 8 3, 0 6"/></marker>'
           '<marker id="ah-auth" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon class="mk auth" points="0 0, 8 3, 0 6"/></marker>'
           '<marker id="ah-db" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon class="mk db" points="0 0, 8 3, 0 6"/></marker>'
           '<marker id="ah-bad" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon class="mk bad" points="0 0, 8 3, 0 6"/></marker>'
           '</defs></svg>')


def fn_list(names):
    """Section 07: one function per line instead of one long unbreakable line."""
    return '<span class="fnl">' + "".join(
        f'<span translate="no">{n.replace("(", "<wbr>(", 1)}</span>' for n in names.split(" · ")) + "</span>"


def wrap_path(chip):
    """Section 07: file chips may break only after a slash or between two files, never inside a name."""
    def segs(text):
        parts = re.split(r"(?<=/)|(?= · )", text)
        return "<wbr>".join(f'<span class="nw">{t}</span>' for t in parts if t)
    return re.sub(r">([^<]+)<", lambda m: ">" + segs(m.group(1)) + "<", chip)


def rows(data, mono_first=True):
    return "".join("<tr>" + "".join(
        f'<td class="m">{c}</td>' if (i == 0 and mono_first) else f"<td>{c}</td>" for i, c in enumerate(r)) + "</tr>" for r in data)


# ---------- terms explained (section 01, for readers without a software background) ----------

# One card per topic: heading, small sketch, three terms.
TERMS = [
    ("The two sides of the app", "sides", [
        ("Server",
         "The computer on which the platform runs. It answers the requests of the browsers."),
        ("Frontend",
         "Everything users see and operate: pages, buttons, forms."),
        ("Backend",
         "The part on the server that users do not see: checks, rules, data."),
    ]),
    ("How both sides exchange data", "talk", [
        ("Request",
         "A message from the browser to the server, for example “show the offers”. A material request is something else: an entry in which a site looks for material."),
        ("API",
         "Fixed addresses through which the page fetches data from the server or sends data to it. They all start with /api."),
        ("Endpoint",
         "A single address of the API with a defined task."),
    ]),
    ("The form of the data", "table", [
        ("JSON",
         "A simple text format in which browser and server exchange data."),
        ("Database table",
         "Data is stored in tables. One row is one entry, for example an offer. One column is one detail, for example its quantity."),
        ("Schema",
         "A description of data: which fields exist and which values are allowed."),
    ]),
    ("Who may do what", "access", [
        ("Session cookie",
         "A small entry in the browser by which the server recognises a logged-in user."),
        ("Role",
         "Guest, site or administrator. The role determines what someone may see and do."),
        ("Data Access Layer (DAL)",
         "The only part of the server that reads and changes data. It checks the access rights first."),
    ]),
    ("From code to app", "build", [
        ("Function (in the code)",
         "A named piece of program code with one task, for example searchOffers()."),
        ("Component",
         "A reusable building block of a page, for example the card that shows an offer."),
        ("Build",
         "The step that turns the source code into the finished app."),
    ]),
    ("Terms of the platform", "sites", [
        ("Site",
         "A physical location of a company. Each account belongs to one site."),
        ("Revision",
         "The version number of an entry. It shows whether the entry has been changed in the meantime."),
        ("CO₂e",
         "The climate effect of all greenhouse gases, converted into an amount of CO₂."),
    ]),
]


def sk_box(x, y, w, label, cls="", h=30):
    return (f'<g class="{cls}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5"/>'
            f'<text x="{x + w / 2:g}" y="{y + h / 2 + 4.5:g}">{e(label)}</text></g>')


def sk_arrow(x1, y1, x2, y2):
    """Straight arrow with an open head; horizontal unless y differs."""
    d = 5 if x2 > x1 else -5
    return f'<path d="M{x1} {y1}L{x2} {y2}M{x2 - d} {y2 - 4}L{x2} {y2}l{-d} 4"/>'


# Sketches only repeat what the terms below say, so they are hidden from screen readers.
SKETCHES = {
    "sides": sk_box(0, 21, 112, "Frontend", "on c-fe") + sk_arrow(118, 36, 182, 36) + sk_box(188, 21, 112, "Backend", "on c-app")
    + '<text class="cap" x="56" y="13">Browser</text><text class="cap" x="244" y="13">Server</text>',
    "talk": sk_box(0, 14, 84, "Browser", "", 44) + sk_arrow(90, 26, 188, 26) + sk_arrow(188, 48, 90, 48)
    + sk_box(194, 14, 106, "/api/offers", "on c-app", 44)
    + '<text class="cap" x="139" y="18">Request</text><text class="cap" x="139" y="64">Answer</text>',
    "table": '<rect x="0" y="4" width="300" height="60" rx="5"/><path class="on c-db" d="M5 4H295a5 5 0 0 1 5 5V24H0V9a5 5 0 0 1 5-5Z"/>'
    '<path class="ln" d="M0 24H300M0 44H300M170 4V64"/>'
    '<g class="l"><text class="b" x="12" y="18.5">Offer</text><text class="b" x="182" y="18.5">Quantity</text>'
    '<text x="12" y="38.5">Steel</text><text x="182" y="38.5">2 t</text><text x="12" y="58.5">Wood</text><text x="182" y="58.5">500 kg</text></g>',
    "access": sk_box(0, 21, 64, "Cookie", "on c-auth") + sk_arrow(67, 36, 79, 36) + sk_box(82, 21, 58, "Role", "on c-auth")
    + sk_arrow(143, 36, 155, 36) + sk_box(158, 21, 58, "DAL", "on c-dal") + sk_arrow(219, 36, 231, 36) + sk_box(234, 21, 66, "Data", "on c-db"),
    "build": sk_box(0, 21, 80, "Code") + sk_arrow(86, 36, 104, 36) + sk_box(110, 21, 80, "Build") + sk_arrow(196, 36, 214, 36)
    + sk_box(220, 21, 80, "App", "on c-app"),
    "sites": sk_box(0, 21, 124, "Company") + '<path d="M124 36H162M190 17H176a14 14 0 0 0-14 14V41a14 14 0 0 0 14 14H190"/>'
    + sk_box(190, 3, 110, "Site 1", "", 28) + sk_box(190, 41, 110, "Site 2", "", 28),
}


def terms_section():
    return ('<h3 class="tsub" id="terms">Terms explained</h3><div class="terms">'
            + "".join(f'<div class="card term"><h4>{e(t)}</h4>'
                      f'<svg class="sk" viewBox="-1 -1 302 74" aria-hidden="true">{SKETCHES[k]}</svg><dl>'
                      + "".join(f'<div><dt>{e(n)}</dt><dd>{e(d)}</dd></div>' for n, d in ts) + '</dl></div>'
                      for t, k, ts in TERMS) + '</div>')


# Sections: feature progress, components in detail, API by feature.

# ---------- feature progress ---------------------------------------------------

ST = {
    "done": ("✅", "done"), "part": ("◐", "partly"), "plan": ("⏳", "planned"),
    "later": ("○", "later"), "na": ("–", "not needed"),
}

FEATURE_GROUPS = [
    ("0", "Accounts and sites", "Level 1 · live", [
        ("Registration", "In two steps: first the account with the company, then the site. Each account belongs to exactly one site.",
         [("done", "companies · sites · auth_users"), ("done", "registerSite()"), ("done", "POST /api/registration/site"), ("done", "/register · /register/site")]),
        ("Login, logout, forgotten password", "Login with user name or email address. The link for a new password is valid for 30\u00a0minutes and works once.",
         [("done", "auth_* tables"), ("done", "Better Auth + hooks"), ("done", "/api/auth/*"), ("done", "/login · /forgot-password")]),
        ("Site verification", "A new site has to wait until the administrator has approved or declined it.",
         [("done", "sites · history"), ("done", "decideVerification()"), ("done", "/api/admin/sites"), ("done", "/admin/verification")]),
        ("Account settings", "Change the profile, contact details, visibility and password.",
         [("done", "sites"), ("done", "getMySite() · updateMySite()"), ("done", "GET · PUT /api/my/site"), ("done", "/account")]),
        ("Confirm the email address", "Only active if a mail server is set up. Login is then possible only after the address has been confirmed through a link.",
         [("done", "auth_verifications"), ("done", "sendLink()"), ("done", "GET /api/auth/verify-email"), ("done", "/verify-email")]),
        ("Own data", "Download all own data as one file or close the account. Closing is not possible while a contract, exchange or payment is still open.",
         [("done", "all tables of the site"), ("done", "exportMyData() · closeMyAccount()"), ("done", "/api/my/account/export · /close"), ("done", "/account")]),
        ("German / English", "All texts are available in both languages. A switch in the header changes the language.",
         [("na", ""), ("done", "getLocale()"), ("na", ""), ("done", "switch in the header")]),
    ]),
    ("1", "Offers", "Level 1 · live", [
        ("Create, edit, preview, publish", "Every offer starts as a draft. Required details come first, optional ones are folded away below. A preview shows the result before publishing.",
         [("done", "offers.delivery_options"), ("done", "offerProblems() · publishOffer()"), ("done", "/api/my/offers"), ("done", "/my-offers/new · …/preview")]),
        ("Technical details to suit the material", "The form only asks for details that fit the chosen category, type and form. What is not known is shown as unknown.",
         [("done", "attribute_definitions · _values"), ("done", "applicableAttributes()"), ("done", "GET /api/catalogue"), ("done", "offer form")]),
        ("Status and history", "An offer goes from draft to active to closed and expires after 30\u00a0days. A change based on an outdated version is rejected.",
         [("done", "offers.revision · history"), ("done", "effectiveOfferStatus()"), ("done", "…/publish · /renew · /close"), ("done", "/my-offers")]),
        ("Dashboard", "Own offers, drafts and enquiries at a glance.",
         [("done", "offers · enquiries"), ("done", "listMyOffers()"), ("done", "GET /api/my/offers"), ("done", "/dashboard")]),
    ]),
    ("2", "Discovery and contact", "Level 1 · live", [
        ("Search nearby", "Finds offers within 50\u00a0km of the own site or in the own industrial park. Distances are measured as a straight line. Offers without a known location stay in the list.",
         [("done", "sites · industrial_parks"), ("done", "searchOffers() · distanceKm()"), ("done", "GET /api/offers"), ("done", "/offers")]),
        ("Offer details", "Shows technical details, evidence and the supplier, and who bears risk, transport, insurance and customs.",
         [("done", "offers + parts"), ("done", "getOffer() · offerDetail()"), ("done", "GET /api/offers/[id]"), ("done", "/offers/[id]")]),
        ("Contact supplier", "A site asks a question about an offer, the supplier answers once. The offered quantity stays the same.",
         [("done", "enquiries"), ("done", "createEnquiry()"), ("done", "POST …/enquiries"), ("done", "enquiry form")]),
        ("Company directory + site profile", "Lists verified sites, what they can process and their active offers.",
         [("done", "companies · sites"), ("done", "listSites() · getSiteProfile()"), ("done", "GET /api/sites"), ("done", "/companies · /sites/[id]")]),
        ("Industrial map", "Shows industrial parks, sites and the offers found by the search.",
         [("done", "coordinates"), ("done", "memberMap()"), ("done", "GET /api/map"), ("done", "/map")]),
        ("Collection deadline", "An offer can state a date by which the material must be collected. From 7\u00a0days before, it is marked as urgent. The list can be sorted by deadline. (Function 41)",
         [("done", "offers.collection_until"), ("done", "isUrgent() · offerCard()"), ("done", "GET /api/offers?sort=deadline"), ("done", "/offers · /map · offer form")]),
        ("Saved search with notification", "A site saves its search filters. When a matching offer is published, a notice appears under the bell in the header. (Function 19)",
         [("done", "saved_searches · notifications"), ("done", "matchesSavedSearch() · notifySavedSearches()"), ("done", "/api/my/saved-searches · /api/my/notifications"), ("done", "/notifications · bell")]),
    ]),
    ("3", "Public pages and administration", "Level 1 · live", [
        ("Public regional map", "Visible without login. Shows only released details: areas, publicly named sites and simulated material routes.",
         [("done", "demo_cases"), ("done", "publicMap()"), ("done", "GET /api/public/map"), ("done", "/regional-map")]),
        ("About, help", "Explains what the prototype is and what it is not.",
         [("na", ""), ("na", ""), ("na", ""), ("done", "/about · /help")]),
        ("Legal pages", "Legal notice, privacy policy and terms of use. These are drafts with gaps until a lawyer has written them.",
         [("na", ""), ("na", ""), ("na", ""), ("part", "/imprint · /privacy · /terms")]),
        ("Guide", "Explains the duties of both sides, when material is a by-product or waste, and how a cooperation proceeds. With sources, but no legal advice. (Function 46)",
         [("na", ""), ("na", ""), ("na", ""), ("done", "/guide · footer link")]),
        ("Reference data", "Material catalogue, units and industrial parks. The administrator can switch material categories on and off.",
         [("done", "material_* · units"), ("done", "getCatalogue()"), ("done", "/api/admin/categories/[id]"), ("done", "/admin/reference-data")]),
        ("Demo data A–E", "Eleven fictional companies with twelve sites and their entries for five example cases (A–E). They are marked as demo data everywhere.",
         [("done", "provenance columns"), ("done", "scripts/seed.mjs"), ("na", ""), ("done", "labels on every view")]),
        ("Import and export of region data", "Industrial parks, catalogue, companies and sites as CSV files for spreadsheet programs. Every row is checked. If one is wrong, nothing is saved. (Function 34)",
         [("done", "industrial_parks · material_* · sites"), ("done", "scripts/data-csv.mjs"), ("na", ""), ("na", "script, guide docs/REPLICATION.md")]),
    ]),
    ("4", "Material requests and matching", "Level 2 · part 1 · live", [
        ("Publish a material request", "A site describes the material it needs: type, form, origin, quantity, period, criteria and highest price. No matching offer has to exist yet. (L2-001)",
         [("done", "requests.type_ids · form_ids · criteria"), ("done", "requestProblems() · publishRequest()"), ("done", "/api/my/requests"), ("done", "/my-requests/new · /requests/[id]")]),
        ("Browse open requests", "Within 50\u00a0km of the own site or in the own industrial park, with the same filters as for offers. (L2-002)",
         [("done", "requests · sites"), ("done", "searchRequests() · getRequest()"), ("done", "GET /api/requests"), ("done", "/requests · /requests/[id]")]),
        ("Respond to a request", "Each site can respond once and attach one of its own active offers. The requesting site replies once. (L2-003)",
         [("done", "request_responses"), ("done", "createResponse() · replyToResponse()"), ("done", "…/responses · …/reply"), ("done", "/requests/[id] · /my-requests")]),
        ("Manage own requests", "Edit, renew or close a request as fulfilled or withdrawn. Earlier versions are kept. (L2-004)",
         [("done", "history (request)"), ("done", "updateRequest() · closeRequest()"), ("done", "…/publish · /renew · /close"), ("done", "/my-requests")]),
        ("Matching with reasons", "Compares a request with an offer, one criterion at a time. There are four possible results with reasons instead of a score. (L2-005)",
         [("na", "computed, not stored"), ("done", "evaluateMatch() · getMatch()"), ("done", "GET /api/matches"), ("done", "/matches · comparison page")]),
        ("Interest in an offer or request", "A site states a quantity for an offer or request of another site, and the owner accepts, declines or proposes another quantity. The dashboard shows what has been accepted and what is left. This is non-binding.",
         [("done", "listing_interests"), ("done", "createInterest() · decideInterest() · counterInterest() · listAllocations()"), ("done", "/api/my/interests · …/decision · …/counter · …/hold · …/manage · …/remove · …/read"), ("done", "listing cards · /notifications · /dashboard")]),
        ("Requests on the industrial map", "Open requests appear as square markers. The same area and material filters apply. (L2-002)",
         [("done", "requests · sites"), ("done", "memberMap() · searchRequests()"), ("done", "GET /api/map"), ("done", "/map")]),
        ("Combining quantities", "Adds up batches that go together and shows them as a possible joint collection. Nothing is reserved. (L2-010)",
         [("na", "computed, not stored"), ("done", "aggregateOffers()"), ("done", "GET /api/map"), ("done", "/map · collection groups")]),
    ]),
    ("5", "Negotiations and exchanges", "Level 2 · part 2 · live", [
        ("Proposal and counterproposal", "Two sites negotiate quantity, price, delivery, freight and validity. Every proposal is kept as a version of its own. (L2-006)",
         [("done", "negotiations · proposal_revisions"), ("done", "startNegotiation() · counterPropose()"), ("done", "/api/my/negotiations"), ("done", "/negotiations · /negotiations/new")]),
        ("Accept, decline, withdraw", "Only the other side can accept the latest proposal. After that, the agreed terms can no longer be changed. (D16)",
         [("done", "negotiations.status"), ("done", "acceptProposal() · endNegotiation()"), ("done", "…/accept · /decline · /withdraw"), ("done", "/negotiations/[id]")]),
        ("Exchanges", "The actual handover of the material: first planned, then completed or cancelled. The receiving site records quantity and quality. (L2-011)",
         [("done", "exchanges · history"), ("done", "planExchange() · completeExchange()"), ("done", "/api/my/exchanges"), ("done", "/exchanges · /exchanges/[id]")]),
    ]),
    ("6", "Feasibility and impact", "Level 2 · part 3 · live", [
        ("Economic feasibility", "Calculates what the material costs on delivery and what the supplier has left, including freight and own costs. Also compares with today’s solution and shows from which quantity the exchange pays off. (L2-007)",
         [("done", "assessments (private per site)"), ("done", "calculateFeasibility() · saveAssessment()"), ("done", "PUT /api/my/assessments"), ("done", "/matches/… · /negotiations/[id]")]),
        ("Environmental assessment", "Compares today’s route of the material with the new one. Transport alone is shown separately. Without comparison data or an emission factor, no CO₂e figure is given. (L2-008)",
         [("done", "assessments · impact_factors"), ("done", "calculateEnvironment() · approveAssessment()"), ("done", "…/assessments/[id]/approve · /api/impact-factors"), ("done", "/matches/…")]),
        ("Circularity overview", "Shows exchanges that really took place separately from simulated ones. Released comparisons count as estimates. (PG-27)",
         [("na", "computed, not stored"), ("done", "getImpactOverview() · countsAsVerifiedOutcome()"), ("done", "GET /api/my/impact"), ("done", "/impact")]),
    ]),
    ("7", "Contract, payment, combined benefit", "Level 2 · part 4 · live", [
        ("Contract", "Records the agreed terms unchangeably. A digital fingerprint (SHA-256) reveals any later change. Both sites sign. Whether the contract is fulfilled follows from delivery and payment. (L2-012)",
         [("done", "contracts · history"), ("done", "createContract() · signContract() · contractExecution()"), ("done", "…/contract · /api/my/contracts/[id]/sign · /void"), ("done", "/contracts/[id]")]),
        ("Simulated payment", "No real money is moved. The amount comes from the signed contract. A payment is first pending, then authorised, then collected or refunded. (L2-013)",
         [("done", "payments · payment_events"), ("done", "createPayment() · handleProviderEvent() · SimulatedProvider"), ("done", "…/payments · /api/my/payments/[id]/… · /api/payments/webhook"), ("done", "/exchanges/[id]")]),
        ("Emission factors with sources", "Values from the German Environment Agency (UBA), the IPCC and Plastics Europe with a link to the document. All others are example values. (D18)",
         [("done", "impact_factors.source_url"), ("done", "listFactors() · calculateEnvironment()"), ("done", "GET /api/impact-factors"), ("done", "/matches/…")]),
        ("Combined benefit of both sites", "Adds up the financial benefit of both sites in euros. Only comparisons released by both sites are used. (L2-014)",
         [("done", "chain_consents"), ("done", "getChainView() · setChainConsent() · combinedChainBenefit()"), ("done", "…/chain-consent · GET /api/my/impact"), ("done", "/negotiations/[id] · /impact")]),
    ]),
]


def progress(cells):
    vals = [1 if s == "done" else 0.5 if s == "part" else 0 for s, _ in cells if s != "na"]
    return round(100 * sum(vals) / len(vals)) if vals else 100


def feature_section():
    rows_all = [f for _, _, _, fs in FEATURE_GROUPS for f in fs]
    pr = [progress(c) for _, _, c in rows_all]
    live = sum(p == 100 for p in pr)
    wip = sum(0 < p < 100 for p in pr)
    todo = sum(p == 0 for p in pr)
    overall = round(sum(pr) / len(pr))
    out = ['<div class="kpis">',
           f'<div class="kpi ok"><b>{live}</b><span>features live</span></div>',
           f'<div class="kpi c-open"><b>{wip}</b><span>in progress</span></div>',
           f'<div class="kpi"><b>{todo}</b><span>not started</span></div>',
           f'<div class="kpi wide"><b>{overall}&nbsp;%</b><span>overall progress</span>'
           f'<div class="bar big" role="img" aria-label="{overall} percent"><i style="width:{overall}%"></i></div></div>',
           '</div>']
    out.append('<ul class="stlegend">' + "".join(
        f'<li class="s-{k}"><i>{ic}</i>{t}</li>' for k, (ic, t) in ST.items()) +
        '<li class="note">Progress: share of the needed parts that are finished. A partly finished part counts as half.</li></ul>')
    out.append('<div class="tw"><table class="fm"><thead><tr><th>Feature</th><th><i class="dot c-db"></i>Data</th>'
               '<th><i class="dot c-dal"></i>Server logic</th><th><i class="dot c-app"></i>API</th>'
               '<th><i class="dot c-fe"></i>Page</th><th>Progress</th></tr></thead><tbody>')
    for num, name, due, feats in FEATURE_GROUPS:
        out.append(f'<tr class="grp"><td colspan="6"><span class="gnum">{num}</span>{e(name)}<span class="due">{e(due)}</span></td></tr>')
        for fname, fdesc, cells in feats:
            p = progress(cells)
            tds = "".join(
                f'<td class="s-{s}"><i aria-label="{ST[s][1]}">{ST[s][0]}</i>{(" " + e(t)) if t else ""}</td>'
                for s, t in cells)
            out.append(f'<tr><td><b>{e(fname)}</b><span class="fd">{e(fdesc)}</span></td>{tds}'
                       f'<td><div class="pcell"><div class="bar" role="img" aria-label="{p} percent"><i style="width:{p}%"></i></div>'
                       f'<span>{p}&nbsp;%</span></div></td></tr>')
    out.append('</tbody></table></div>')
    return "".join(out)


# ---------- components in detail --------------------------------------------------

COMPONENTS = [
    ("c-fe", "Frontend", "pages · components · texts",
     "Everything users see. The server prepares the pages and sends them finished. Only parts that react to input, such as forms and the map, run in the browser (marked with <code>\"use client\"</code>).",
     ["src/app/(platform)/", "src/app/about/ · regional-map/ · help/", "src/app/login/ · register/", "src/components/", "src/i18n/"],
     [("(platform)/layout.tsx · gate.tsx", "The frame around all platform pages. Decides for each page whether the user sees it, gets a notice or is sent to another page"),
      ("OfferForm · OfferLivePreview", "The form for creating and editing an offer, with a preview that updates while typing"),
      ("PhotoViewer", "Shows a picture enlarged when it is clicked"),
      ("OfferCard · OfferDetailView", "The short and the full view of an offer. Both look the same in search, map, profile and preview"),
      ("LiveMap · geo.ts · region.ts", "The interactive map with zoom, full screen and details on click. Shows industrial parks, the search radius, material routes and the boundary of the district. Built with MapLibre and OpenFreeMap, boundary data from BKG (VG250)"),
      ("SearchFilters", "The search filters. They are part of the page address, so a search can be bookmarked, and all filters are kept when the area is extended"),
      ("messages.ts · platform.ts", "All texts in German and English. The cookie <code>locale</code> stores the chosen language; the default is German")],
     ["Guests are sent to the login page (/login), accounts without a site to the second step of the registration (/register/site).",
      "Never accesses the database (<code>@/server/db</code>) itself. Data always comes from the Data Access Layer or through <code>/api</code>."]),
    ("c-node", "Node.js", "runs the server",
     "The program that runs all JavaScript code on the server. Pages, API, login, checks and database access run together in one process. This code never reaches the browser.",
     ["package.json", ".nvmrc", ".env", "scripts/seed.mjs", "scripts/data-csv.mjs", "scripts/e2e.mjs"],
     [("npm run dev", "Starts the app for development on <code>http://localhost:3000</code>. Code changes appear immediately"),
      ("npm run build · npm start", "Creates the finished version of the app and starts it"),
      ("npm run check", "Checks the code for errors and runs the automatic tests. Must succeed before every commit"),
      ("npm run db:migrate · db:seed", "Updates the structure of the database with the files in <code>drizzle/</code> · fills in the reference data and, with <code>--demo</code> also the fictional demo data"),
      ("npm run data:export · data:import", "Saves or loads region data as CSV files for spreadsheet programs. How another region sets up the platform: <code>docs/REPLICATION.md</code>"),
      ("npm run e2e", "Tests the whole app from the user’s point of view in seven test series, each with an empty database and a server of its own"),
      ("docker compose up -d --build", "Starts the whole platform on a server. Instructions: <code>docs/OPERATIONS.md</code>")],
     ["Version: Node.js 24 (set in <code>.nvmrc</code>), at least 20.9.",
      "The database driver <code>pg</code> is not packed into the app but loaded at start (<code>serverExternalPackages</code>).",
      "Files marked <code>server-only</code> run only on the server, never in the browser.",
      "The test tool Vitest stays on version 4: version 5 makes <code>npm install</code> fail with npm 10."]),
    ("c-app", "Next.js app", "station 1 · entry point",
     "The framework that holds everything together. It receives every request and delivers pages and data. Each address of the website is a folder in <code>src/app/</code>.",
     ["src/app/api/**/route.ts", "src/server/http.ts", "next.config.ts"],
     [("api(request, name, run)", "Surrounds every API address: checks where a change comes from, recognises the user and reports errors in a uniform format with a request number"),
      ("readQuery · readJson · readId", "Read and check what was sent: search details, data up to a maximum size and entry numbers"),
      ("GET /api/offers", "Example of a search: check the filters (<code>readQuery</code>), search (<code>searchOffers</code>), send the result back as JSON"),
      ("/api/auth/[...all]", "Passes everything under <code>/api/auth/*</code> on to the login library Better Auth (<code>toNextJsHandler</code>)")],
     ["The files for API addresses (route handlers) are short. Database queries and the choice of visible fields belong in the Data Access Layer.",
      "Changes are only accepted if they come from the app itself (<code>Origin</code>) and contain JSON. This way, other websites cannot change anything in a user’s name.",
      "Errors are reported with numbers. Their meaning is explained in section 06."]),
    ("c-auth", "Better Auth", "station 2 · who is asking?",
     "The ready-made library for login. It creates accounts, checks passwords and recognises logged-in users by the session cookie. Its data is stored in separate tables (<code>auth_*</code>).",
     ["src/server/auth.ts", "src/server/viewer.ts", "src/lib/auth-client.ts", "src/lib/auth-errors.ts"],
     [("auth", "The settings: login with email address or user name, new password by link, connection to the database"),
      ("getViewer(headers)", "Finds out who is asking: guest, site (with its current status) or administrator"),
      ("authClient.*", "The matching functions in the browser: register, log in, log out, request or change a password"),
      ("authErrorText(error, locale)", "Turns an error code into an understandable sentence in German or English")],
     ["Only the server sets the role (<code>role</code>) and the site (<code>siteId</code>). An administrator account is only created by the script that fills the database.",
      "Role and site status are read again on every request. When a site is approved, this takes effect immediately.",
      "The link for a new password works once and for 30\u00a0minutes. The answer is the same for every address, so it does not reveal who has an account. A new password ends all other logins.",
      "Login attempts are limited: 3 within 10&nbsp;seconds, counted for all users together."]),
    ("c-zod", "Zod validation", "station 3 · is the input valid?",
     "Checks every input before it reaches the database: is everything there, is the format right, are the values allowed? The rules are written down in schemas, which the program code uses as well.",
     ["src/server/validation/common.ts", "src/server/validation/offers.ts", "src/server/validation/sites.ts", "src/server/validation/registration.ts", "src/server/validation/requests.ts"],
     [("offerInput · offerUpdate", "Rules for the details of an offer. A draft only needs a title. Values that only the server may set are ignored"),
      ("offerSearchQuery", "Permitted filters of list and map, e.g. area, radius, search term, type, form, origin and minimum quantity"),
      ("siteRegistration · siteProfile", "Details of a site during registration · details a site may change itself later"),
      ("requestInput · requestSearchQuery · responseInput", "Rules for a material request, for searching requests and for a response to one"),
      ("line() · paragraph()", "Reject texts with invisible characters, so that two names cannot look the same and still be different")],
     ["The offer form in the browser uses the same rules and reports errors early. What counts is the check on the server.",
      "Details that are not intended are discarded. Nobody can assign themselves an offer, a role or an approval this way."]),
    ("c-dal", "Data Access Layer", "station 4 · is it allowed?",
     "The only way to the data. Every function first checks whether the user is allowed to do this, and then returns only what this user may see.",
     ["src/server/access.ts", "src/server/dal/offers.ts", "src/server/dal/offer-view.ts", "src/server/dal/sites.ts", "src/server/dal/enquiries.ts", "src/server/dal/map.ts", "src/server/dal/admin.ts", "src/server/dal/alerts.ts", "src/server/dal/assessments.ts", "src/server/dal/contracts.ts · payments.ts · chain.ts · journey.ts", "src/server/dal/requests.ts · request-view.ts", "src/server/dal/matches.ts", "src/server/dal/interests.ts"],
     [("requireSite · requireVerifiedSite · requireBrowse · requireAdmin", "The access rules: own site, approved site, permission to read, administrator. If a rule is not met, the request is rejected"),
      ("searchOffers(viewer, query)", "Finds active offers of verified sites in the own industrial park or within a radius. Every word of the search term must appear in the title, the description or a name entered under “other”"),
      ("createOffer · updateOffer · publishOffer · closeOffer", "Create, change, publish and close offers. Only the owner can do this, and only based on the latest version"),
      ("offerCard() · offerDetail() · publicMap()", "Determine which details of an offer or the map are visible to members and to the public"),
      ("createEnquiry · respondToEnquiry", "Questions about an offer and the answer to them, visible only to the two sites. The number of questions is limited"),
      ("createRequest · publishRequest · closeRequest", "Create, publish and close material requests. On closing, the reason is recorded: fulfilled or withdrawn"),
      ("createResponse · replyToResponse", "Responses to a request. One per site, with one reply. Only the two sites can read them"),
      ("listMatches · getMatch", "Find matching partners for the own active offers and requests. The result is calculated anew each time"),
      ("createInterest · decideInterest · counterInterest", "Express interest in an offer or request, propose another quantity and decide on it. No more can be accepted than is available"),
      ("saveAssessment · getImpactOverview", "Save a site’s own cost and environmental comparisons, visible only to that site · overview of what has been achieved")],
     ["Protected by <code>import \"server-only\"</code>: if this code were used in the browser, the build would stop with an error.",
      "If someone requests an entry they may not see, the answer is “not found” (404). This way, nobody learns that it exists.",
      "Only the site itself and the administrator see its street address."]),
    ("c-rule", "Domain rules", "rules of the marketplace",
     "The rules of the marketplace: permitted values, status changes and calculations. They work without a database and are used by server and browser alike.",
     ["src/server/domain/listing.ts", "src/server/domain/status.ts", "src/server/domain/publish.ts", "src/server/domain/attributes.ts", "src/server/domain/price.ts · delivery.ts · units.ts · geo.ts", "src/server/domain/request-rules.ts", "src/server/domain/matching.ts", "src/server/domain/negotiation.ts · journey.ts", "src/server/domain/feasibility.ts · environment.ts"],
     [("offerProblems(offer, catalogue, mode)", "Checks what is missing or wrong in an offer, as a draft or before publishing. Upper limits: 500\u00a0t per offer, 100\u00a0000\u00a0€ per unit, dates at most two years ahead"),
      ("applicableAttributes · attributeProblems", "Determine which technical details fit a material form and whether the values are valid"),
      ("effectiveOfferStatus · offerFlow", "The status of an offer: draft, active, expired or closed. “Expired” follows automatically from the date"),
      ("RESPONSIBILITIES · payerOf · convertPrice", "Who loads, transports and unloads · who pays · conversion of prices, e.g. from €/t to €/kg"),
      ("distanceKm(a, b)", "Distance between two places as a straight line. If a location is missing, the result is “unknown”, not 0"),
      ("requestProblems(request, catalogue, mode)", "Checks what is missing or wrong in a material request, as a draft or before publishing"),
      ("evaluateMatch(request, offer, catalogue)", "Compares a request with an offer and gives one of four results, see section 10"),
      ("changedTerms · negotiationActions · countsAsVerifiedOutcome", "What a counterproposal has changed · what each side may do now · which exchange counts as really carried out"),
      ("calculateFeasibility · calculateEnvironment", "Calculate costs, proceeds and the quantity from which an exchange pays off · compare the environmental effect of two routes")],
     ["Database, API, tests and pages all use the same values.",
      "Every rule is tested automatically. The tests carry the numbers of the test list (AT-L1-…, AT-L2-…, NT-…)."]),
    ("c-db", "Drizzle ORM + PostgreSQL", "station 5 · store and read",
     "PostgreSQL 17 is the database that stores all data. Drizzle translates the program code into database queries (SQL). Input is passed separately, so it cannot smuggle in commands of its own (SQL injection).",
     ["src/server/db/client.ts", "src/server/db/schema.ts", "src/server/db/auth-schema.ts", "drizzle.config.ts"],
     [("db", "The connection to the database through the driver <code>pg</code>, with at most 10 connections at the same time"),
      ("schema.ts", "The 27 tables of the platform, from companies, sites and offers to contracts and simulated payments. Section 08 lists them all"),
      ("auth-schema.ts", "The 4 tables for the login: users, logins, passwords and confirmation links"),
      ("db:push · db:seed · db:studio", "Transfer the table structure to the database · fill in reference and demo data · view the data")],
     ["The database also checks for itself: only permitted values, only positive quantities, and a published offer must be complete.",
      "New material categories can be added without changing the structure of the database."]),
]


def components_section():
    out = ['<div class="comps">']
    for c, name, station, what, files, funcs, details in COMPONENTS:
        wide = " wide" if c == "c-fe" else ""
        out.append(f'<article class="comp {c}{wide}"><header><i class="sw"></i><h3>{e(name)}</h3><span class="stn">{e(station)}</span></header>'
                   f'<p>{what}</p>'
                   '<p class="lbl2">Files</p><ul class="files">' + "".join(f'<li>{e(f)}</li>' for f in files) + '</ul>'
                   '<p class="lbl2">Functions</p><dl class="fns">' + "".join(f'<div><dt>{e(sig)}</dt><dd>{d}</dd></div>' for sig, d in funcs) + '</dl>'
                   '<p class="lbl2">Good to know</p><ul class="det">' + "".join(f'<li>{d}</li>' for d in details) + '</ul></article>')
    out.append('</div>')
    return "".join(out)


# ---------- API by feature ------------------------------------------------------------

API_ERRORS = [
    ("400", "Input invalid"),
    ("401", "Not logged in"),
    ("403", "Not allowed"),
    ("404", "Not found"),
    ("409", "Conflict, e.g. changed in the meantime"),
    ("422", "A rule is not met"),
    ("429", "Too many requests"),
    ("503", "Database not available"),
]
API_STATE = {"live": ("✅", "live"), "planned": ("⏳", "planned"), "proposed": ("◇", "proposal")}

API_GROUPS = [
    ("0", "Accounts and sites", [
        ("POST", "/api/auth/sign-up/email", "c-auth", "everyone",
         "email, password, name, username, companyName, vatId, materialInterest",
         "new account, logged in at once · 400 with the reason (e.g. <code>INVALID_VAT_ID</code>) · a role or site sent along (<code>role</code>, <code>siteId</code>) is refused", "live"),
        ("POST", "/api/auth/sign-in/email · /username", "c-auth", "everyone", "email or username, password, rememberMe",
         "login successful, session cookie set · short lock after too many attempts", "live"),
        ("POST", "/api/auth/request-password-reset", "c-auth", "everyone", "email, redirectTo",
         "sends a link for a new password · works once, for 30\u00a0minutes · always the same answer, whether or not the account exists", "live"),
        ("POST", "/api/auth/reset-password · /change-password", "c-auth", "everyone · account", "token + newPassword · currentPassword + newPassword",
         "password changed, all other logins ended", "live"),
        ("GET", "/api/auth/verify-email", "c-auth", "everyone", "token from the mail, callbackURL",
         "email address confirmed, login still necessary · only with a mail server", "live"),
        ("POST", "/api/auth/sign-out", "c-auth", "account", "–", "logged out", "live"),
        ("POST", "/api/dev/demo-login", "c-auth", "only on the developer’s own computer", "login (one of the demo logins)",
         "logged in as a demo user; the passwords from <code>.env.demo</code> stay on the server · 404 in the finished app and whenever the server can be reached from the network", "live"),
        ("POST", "/api/registration/site", "c-dal", "account without a site", "industry, siteName, address, parkId?, contact, capabilities",
         "<code>{ siteId }</code> – site created, waiting for approval · 409 if the account already has one", "live"),
        ("GET · PUT", "/api/my/site", "c-dal", "own site", "profile: description, contact, capabilities, visibility",
         "own site with address and status · status, address and company cannot be changed here", "live"),
        ("GET", "/api/my/account/export", "c-dal", "own account", "–",
         "all stored data as one JSON file · at most 5 times per hour", "live"),
        ("POST", "/api/my/account/close", "c-dal", "own account", "password, confirm",
         "account deleted, documents on completed deals are kept · 403 <code>WRONG_PASSWORD</code> · 409 <code>OPEN_BUSINESS</code>, as long as something is still open", "live"),
        ("GET", "/api/health", "c-db", "everyone", "–", "shows whether app and database are running: <code>{ ok: true, db: \"up\" }</code> · otherwise 503", "live"),
    ]),
    ("1", "Offers of the own site", [
        ("GET · POST", "/api/my/offers", "c-dal", "own site (not declined)", "offer fields; only title is required",
         "all own offers · when creating: number and version of the new draft <code>{ id, revision }</code>", "live"),
        ("GET · PUT · DELETE", "/api/my/offers/[id]", "c-dal", "owner", "offer fields + expectedRevision",
         "edit form data · 409 <code>STALE</code> with <code>currentRevision</code> · 422 with fields · delete only drafts", "live"),
        ("PUT · DELETE", "/api/my/offers/[id]/photo", "c-dal", "owner", "data (base64 of a JPG, PNG or WebP ≤ 5\u00a0MB)",
         "<code>{ photo }</code> – the server saves a newly created copy without hidden details such as the place of the photo · 422 <code>PHOTO_TYPE</code> · <code>PHOTO_UNREADABLE</code>", "live"),
        ("POST", "/api/my/offers/[id]/publish · /renew", "c-dal", "owner, verified site", "expectedRevision?",
         "<code>{ id, revision, expiresAt }</code> · 422 lists what is missing · 403 <code>NOT_VERIFIED</code>", "live"),
        ("POST", "/api/my/offers/[id]/close", "c-dal", "owner", "–", "<code>{ status: \"closed\" }</code> – calling it twice does no harm", "live"),
        ("GET", "/api/my/enquiries", "c-dal", "own site", "–", "received and sent enquiries with the offer they belong to", "live"),
        ("POST", "/api/my/enquiries/[id]/response", "c-dal", "receiving site, verified", "response", "answer saved · 409 if the enquiry has already been answered", "live"),
    ]),
    ("2", "Discovery and contact", [
        ("GET", "/api/offers", "c-dal", "verified site · administrator",
         "scope (park | radius), radiusKm, parkId?, q?, typeId?, formId?, origin?, frequency?, delivery?, minQuantityKg?, sort?, limit?",
         "<code>{ scope, park, offers[], total, withoutLocation, needsArea }</code> – each offer with <code>distanceKm</code> (null = unknown) and <code>urgent</code>", "live"),
        ("GET", "/api/offers/[id]", "c-dal", "verified site · owner", "id",
         "full detail · <code>{ unavailable: true }</code> once closed or expired · 404 for another site’s draft", "live"),
        ("POST", "/api/offers/[id]/enquiries", "c-dal", "verified site", "topic, message",
         "<code>{ id, ref }</code> · 409 own or unavailable offer · 429 above 5 per offer or 30 per day", "live"),
        ("GET", "/api/offers/[id]/photo", "c-dal", "whoever may see the offer · owner always", "id",
         "the photo of the offer (WebP) · 404 if there is none or the user may not see it", "live"),
        ("GET", "/api/sites · /api/sites/[id]", "c-dal", "verified site · administrator", "q?, industry?, capability?, parkId?",
         "directory and profile – park and city, never the street; contact only if the site shows it", "live"),
        ("GET", "/api/map", "c-dal", "verified site · administrator", "same query as /api/offers",
         "parks, sites (position rounded to ~100\u00a0m) and the offers of that search", "live"),
        ("GET · POST", "/api/my/saved-searches", "c-dal", "own site · saving: verified site", "name, query (query string of /offers)",
         "the site’s saved searches · <code>{ id }</code> · 422 <code>TOO_MANY</code> above 20 per site", "live"),
        ("DELETE", "/api/my/saved-searches/[id]", "c-dal", "own site", "–", "<code>{ id }</code> – its notices go with it · 404 for another site’s search", "live"),
        ("GET", "/api/my/notifications", "c-dal", "own site", "–", "<code>{ unread, items[] }</code> – newest 50 with offer and matching search", "live"),
        ("POST", "/api/my/notifications/read", "c-dal", "own site", "ids? (none = all)", "<code>{ updated }</code> – number of notices marked as read; notices of other sites stay unchanged", "live"),
        ("GET", "/api/catalogue", "c-dal", "everyone", "–", "categories, types, forms, units, technical details and industrial parks", "live"),
    ]),
    ("3", "Public and administration", [
        ("GET", "/api/public/map", "c-dal", "everyone", "none – parameters are ignored",
         "park areas, publicly named sites, categories of the region (from 3 listed sites on), simulated pathways", "live"),
        ("GET", "/api/admin/sites", "c-dal", "administrator", "status? (default pending), before?",
         "<code>{ sites[], counts, nextBefore }</code> with address, duplicate hint and history", "live"),
        ("POST", "/api/admin/sites/[id]/verification", "c-dal", "administrator", "status, note, latitude?, longitude?",
         "decision saved with name, time and history · a reason is required when declining", "live"),
        ("POST", "/api/admin/categories/[id]", "c-dal", "administrator", "enabled", "category switched on or off", "live"),
    ]),
    ("4", "Material requests and matching (Level 2)", [
        ("GET · POST", "/api/my/requests", "c-dal", "own site (not declined)", "request fields; only title is required",
         "own requests in every status · <code>{ id, revision }</code> of the new draft · 429 above 50 drafts", "live"),
        ("GET · PUT · DELETE", "/api/my/requests/[id]", "c-dal", "owner", "request fields + expectedRevision",
         "edit form data · 409 <code>STALE</code> with <code>currentRevision</code> · 422 with fields · delete only drafts", "live"),
        ("POST", "/api/my/requests/[id]/publish · /renew", "c-dal", "owner, verified site", "expectedRevision?",
         "<code>{ id, revision, expiresAt }</code> · 422 lists what is missing · 403 <code>NOT_VERIFIED</code>", "live"),
        ("POST", "/api/my/requests/[id]/close", "c-dal", "owner", "reason (fulfilled | withdrawn)",
         "<code>{ status: \"closed\" }</code> – closing records no exchange", "live"),
        ("GET", "/api/requests", "c-dal", "verified site · administrator", "scope (park | radius), radiusKm, typeId?, formId?, frequency?, sort?",
         "<code>{ scope, park, requests[], total, withoutLocation, needsArea }</code> – own requests left out", "live"),
        ("GET", "/api/requests/[id]", "c-dal", "verified site · administrator · owner", "id",
         "full request · only “no longer open” once closed or expired · 404 for another site’s draft", "live"),
        ("GET · POST", "/api/requests/[id]/responses", "c-dal", "verified site", "message, offerId?",
         "responses the viewer may read · once per site (409) · 422 <code>NOT_OWN_OFFER</code> · 429 above 30 per day", "live"),
        ("GET · POST", "/api/my/responses · /[id]/reply", "c-dal", "own site · requester", "reply",
         "received and sent responses, older request versions marked · one reply (409 if answered)", "live"),
        ("GET", "/api/matches", "c-dal", "verified site", "–",
         "up to 20 matches for each own active offer or request, best first · plus similar entries as recommendations, nearest first", "live"),
        ("GET", "/api/matches/[requestId]/[offerId]", "c-dal", "verified site, owner of one side", "requestId, offerId",
         "the result with every single criterion, necessary processing steps and companies that could do them", "live"),
        ("GET · POST", "/api/my/interests", "c-dal", "own site · sending: verified site", "targetKind (offer | request), offerId?, requestId?, quantity, unitKey, priceAmount?",
         "sent and received interests, newest 100 · <code>{ id }</code> · 422 when the unit is not the one of the listing · 409 while an own interest in the listing is pending · 429 above 30 per day", "live"),
        ("POST", "/api/my/interests/[id]/decision", "c-dal", "receiving site, verified · after a proposed quantity the other site", "decision (accepted | declined), quantity (when accepting)",
         "<code>{ id }</code> · 409 once decided or when the listing is no longer open · 409 <code>EXCEEDS_REMAINING</code> when the accepted quantities would exceed the listing · 409 <code>QUANTITY_CHANGED</code> when the quantity was changed in the meantime · 404 for another site’s interest", "live"),
        ("POST", "/api/my/interests/[id]/counter", "c-dal", "both sites, verified", "quantity",
         "<code>{ id, quantity }</code> · the other site decides on the proposed quantity · 409 when the listing is no longer open or has less in total", "live"),
        ("POST", "/api/my/interests/[id]/hold", "c-dal", "both sites, verified", "held (true | false)",
         "<code>{ id, held }</code> · marks an open interest as on hold, it can still be decided", "live"),
        ("POST", "/api/my/interests/[id]/manage", "c-dal", "both sites, verified", "–",
         "<code>{ id, moved }</code> · reopens an accepted interest, on hold · 409 once the listing has ended", "live"),
        ("POST", "/api/my/interests/[id]/remove", "c-dal", "both sites, verified", "–",
         "<code>{ id, removed }</code> · ends an accepted interest and frees its quantity, also after the listing has ended", "live"),
        ("POST", "/api/my/interests/read", "c-dal", "own site", "–", "<code>{ ok }</code> – all interests and changes count as read", "live"),
    ]),
    ("5", "Negotiations and exchanges (Level 2)", [
        ("GET · POST", "/api/my/negotiations", "c-dal", "own site · verified site", "offerId, requestId?, terms, note?, validityDays",
         "incoming and outgoing negotiations · <code>{ id, ref }</code> · 409 <code>ALREADY_NEGOTIATING</code> · 429 above 20 per day", "live"),
        ("GET", "/api/my/negotiations/[id]", "c-dal", "the two sites", "id",
         "all proposals with their changes and the steps that are possible now · 404 for everyone else", "live"),
        ("POST", "/api/my/negotiations/[id]/revisions", "c-dal", "the other side (both sites after expiry)", "expectedRevision, terms, note?, validityDays",
         "<code>{ id, revision }</code> · 409 <code>STALE</code> · <code>NOT_YOUR_TURN</code> · <code>NEGOTIATION_CLOSED</code>", "live"),
        ("POST", "/api/my/negotiations/[id]/accept · /decline · /withdraw", "c-dal", "counterpart · author", "expectedRevision",
         "agreed (terms locked), declined or withdrawn · 409 <code>PROPOSAL_EXPIRED</code> for an expired proposal", "live"),
        ("POST", "/api/my/negotiations/[id]/exchange", "c-dal", "the two sites, verified", "plannedDate, planNote?",
         "<code>{ id, ref }</code> · 409 <code>NOT_AGREED</code> · <code>EXCHANGE_EXISTS</code>", "live"),
        ("GET · PUT", "/api/my/exchanges · /[id]", "c-dal", "the two sites", "expectedRevision, plannedDate, planNote?",
         "exchanges with counts – simulated completions apart from verified ones · move the date", "live"),
        ("POST", "/api/my/exchanges/[id]/complete · /cancel", "c-dal", "receiving site · either site", "receivedQuantity, receivedUnitKey, receivedOn, qualityResult · reason",
         "completed or cancelled (final) · 403 <code>NOT_RECEIVER</code> · cancelling records no delivery", "live"),
    ]),
    ("6", "Level 2 – feasibility and impact", [
        ("PUT", "/api/my/assessments", "c-dal", "verified site involved", "type, subject, expectedRevision, inputs",
         "<code>{ id, revision, status, result }</code> · private to the own site · 409 <code>STALE</code> · 422 <code>FREIGHT_ALREADY_INCLUDED</code> · <code>FACTOR_MISMATCH</code> · <code>UNIT_NOT_MASS</code>", "live"),
        ("POST", "/api/my/assessments/[id]/approve", "c-dal", "owning site", "expectedRevision",
         "comparison released for the own overview · 422 <code>INCOMPLETE</code>, if it has no result yet", "live"),
        ("GET", "/api/my/impact", "c-dal", "own site", "–", "completed exchanges, real and simulated ones separately (<code>countsAsVerifiedOutcome()</code>), and released comparisons · demo data is added up separately", "live"),
        ("GET", "/api/impact-factors", "c-dal", "everyone", "–", "emission factors with unit, version, region, scope and source (<code>sourceUrl</code>) – four with a source, the rest are example values", "live"),
    ]),
    ("7", "Level 2 – contract, simulated payment, combined benefit", [
        ("POST", "/api/my/negotiations/[id]/contract", "c-dal", "the two sites, verified", "–",
         "<code>{ id, ref }</code> – contract created from the accepted proposal · 409 <code>NOT_AGREED</code> · <code>CONTRACT_EXISTS</code>", "live"),
        ("GET", "/api/my/contracts/[id]", "c-dal", "the two sites", "id",
         "recorded terms, fingerprint, check for changes (<code>intact</code>), signatures, state of fulfilment and history · 404 for everyone else", "live"),
        ("POST", "/api/my/contracts/[id]/sign · /void", "c-dal", "the two sites, verified", "expectedRevision, snapshotHash, confirm · reason",
         "signed once per site · 409 <code>SNAPSHOT_CHANGED</code> · <code>SNAPSHOT_DAMAGED</code> · <code>ALREADY_SIGNED</code> · <code>CONTRACT_CLOSED</code>", "live"),
        ("GET · POST", "/api/my/exchanges/[id]/payments", "c-dal", "the two sites · payer", "idempotencyKey",
         "amount due under the contract, and the payment · a double click does not create a second payment · 409 <code>CONTRACT_NOT_SIGNED</code> · <code>PAYMENT_EXISTS</code> · 403 <code>NOT_PAYER</code>", "live"),
        ("POST", "/api/my/payments/[id]/checkout · /capture · /cancel · /refund", "c-dal", "payer · either site · payer · payee", "outcome · idempotencyKey · reason",
         "pay (simulated) · collect the amount after delivery (otherwise 409 <code>NOT_DELIVERED</code>) · cancel · refund", "live"),
        ("POST", "/api/payments/webhook", "c-dal", "payment service (with digital signature)", "KW-Signature header, event JSON",
         "payment authorised or failed; each message counts only once · 401 <code>INVALID_SIGNATURE</code> · 409 <code>AMOUNT_MISMATCH</code>", "live"),
        ("GET · POST", "/api/my/negotiations/[id]/chain-consent", "c-dal", "the two sites (changes: verified only)", "consent, assessmentRevision, termsRevision",
         "releases of both sites and their combined benefit · 409 <code>NO_ASSESSMENT</code> · <code>STALE</code> · <code>STALE_TERMS</code>", "live"),
    ]),
]


def api_section():
    n_live = sum(r[6] == "live" for _, _, rs in API_GROUPS for r in rs)
    n_plan = sum(r[6] == "planned" for _, _, rs in API_GROUPS for r in rs)
    n_prop = sum(r[6] == "proposed" for _, _, rs in API_GROUPS for r in rs)
    out = ['<div class="conv">'
           '<div class="card"><p class="k">Address</p><p>The API is part of the app and starts with <code>/api/</code>. Data is sent and returned as'
             ' JSON.</p></div>'
           '<div class="card"><p class="k">Login</p><p>The browser sends the session cookie with every request. Nothing else is needed to be recognised.</p></div>'
           '<div class="card"><p class="k">Errors</p><p>Every error has a number (table below), an error code and a request number for finding it in the log: <code>{ '
             'error, requestId, fields? }</code></p></div>'
           '<div class="card"><p class="k">Roles</p><p>The server knows the role from the login. If a detail is missing in an answer, this user may not see it.</p></div>'
           '</div>']
    out.append('<ul class="errs">' + "".join(f'<li><b>{n}</b>{e(t)}</li>' for n, t in API_ERRORS) + '</ul>')
    out.append('<ul class="stlegend">' + "".join(
        f'<li class="a-{k}"><i>{ic}</i>{t}</li>' for k, (ic, t) in API_STATE.items()) +
        '<li class="note">' + L(f"{n_live} addresses are in use, {n_plan} planned, {n_prop} proposed.",
                                f"{n_live} Adressen sind in Betrieb, {n_plan} geplant, {n_prop} vorgeschlagen.") + '</li></ul>')
    out.append('<div class="tw"><table class="api"><thead><tr><th>Endpoint</th><th>Who</th><th>Input</th><th>Returns</th><th>State</th></tr></thead><tbody>')
    for num, name, rows_ in API_GROUPS:
        out.append(f'<tr class="grp"><td colspan="5"><span class="gnum">{num}</span>{e(name)}</td></tr>')
        for meth, path_, c, who, inp, ret, st in rows_:
            ic, lab = API_STATE[st]
            out.append(f'<tr><td class="m"><span class="verb">{e(meth)}</span> <span class="chip {c}">{e(path_)}</span></td>'
                       f'<td>{e(who)}</td><td class="in">{e(inp)}</td><td>{ret}</td>'
                       f'<td><span class="ast a-{st}"><i>{ic}</i>{lab}</span></td></tr>')
    out.append('</tbody></table></div>')
    return "".join(out)



# ---------- set-up per operating system ----------------------------------------------

_DB = "Database"
_PKG = ("Additional packages", "", ["npm install"])
_ENV_NOTE = "The first command creates the settings file <code>.env</code> and the second prints a secret key. Enter the key there at <code>BETTER_AUTH_SECRET</code>."
_TABLES = ("Create tables", "", ["npm run db:migrate"])
SETUP_OS = [
    ("macOS", "Terminal · Homebrew", [
        ("Tools", "Requires the package manager Homebrew (brew.sh).", ["brew install node git"]),
        (_DB, "", ["scripts/setup-postgres.sh"]),
        _PKG,
        ("Settings", _ENV_NOTE, ["cp .env.example .env", "openssl rand -base64 32"]),
        _TABLES]),
    ("Ubuntu / Linux", "Terminal · apt + sudo", [
        ("Tools", "The tool nvm installs the right Node.js version (from <code>.nvmrc</code>). Open a new terminal after the second command.",
         ["sudo apt install -y git curl",
          "curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash",
          "nvm install"]),
        (_DB, "Asks for the administrator password (sudo).", ["scripts/setup-postgres.sh"]),
        _PKG,
        ("Settings", _ENV_NOTE, ["cp .env.example .env", "openssl rand -base64 32"]),
        _TABLES]),
    ("Windows", "PowerShell · winget", [
        ("Tools", "Afterwards, open a new PowerShell window.", ["winget install OpenJS.NodeJS.LTS", "winget install Git.Git"]),
        (_DB, "Start PowerShell as administrator for this.",
         ["powershell -ExecutionPolicy Bypass -File scripts\\setup-postgres.ps1"]),
        _PKG,
        ("Settings", _ENV_NOTE,
         ["copy .env.example .env",
          "$b = New-Object byte[] 32; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b); [Convert]::ToBase64String($b)"]),
        _TABLES]),
]


def os_block(name, sub, steps):
    items = []
    for n, (title, note, cmds) in enumerate(steps, 1):
        items.append(f'<li><span class="n">{n}</span><b>{e(title)}</b>'
                     + (f'<p class="note">{note}</p>' if note else "")
                     + '<div class="box">' + "".join(f'<code>{_esc(c)}</code>' for c in cmds) + '</div></li>')
    return (f'<div class="card osb"><p class="osh"><b>{e(name)}</b><span>{e(sub)}</span></p>'
            f'<ol class="ossteps">{"".join(items)}</ol></div>')


def page():
    fns = [
        ("getViewer(headers)", '<span class="chip c-auth">server/viewer.ts</span>', "Finds out who is asking: guest, site or administrator", "pages, API routes"),
        ("platformPage(need, path)", '<span class="chip c-app">app/(platform)/gate.tsx</span>', "Decides whether a user may open a page. Otherwise shows a notice or leads to login or registration", "every platform page"),
        ("api(request, name, run)", '<span class="chip c-app">server/http.ts</span>', "Surrounds every API address: checks the origin, recognises the user, reports errors uniformly", "every /api route"),
        ("requireVerifiedSite(viewer)", '<span class="chip c-dal">server/access.ts</span>', "Allows only approved sites. Similar rules: <code>requireSite</code>, <code>requireBrowse</code>, <code>requireAdmin</code>", "every DAL function"),
        ("searchOffers(viewer, query)", '<span class="chip c-dal">server/dal/offers.ts</span>', "Finds offers in the own industrial park or within a radius, with distance and sorting", "/offers, /map, GET /api/offers"),
        ("getOffer · listMyOffers · createOffer · updateOffer · publishOffer · closeOffer", '<span class="chip c-dal">server/dal/offers.ts</span>', "Show one offer or all own offers; create, change, publish and close own offers", "offer pages, /api/my/offers"),
        ("listSavedSearches · createSavedSearch · deleteSavedSearch · listNotifications · markNotificationsRead · notifySavedSearches", '<span class="chip c-dal">server/dal/alerts.ts</span>', "Manage saved searches and notices. When an offer is published, check which searches it matches", "/offers, /notifications, header bell"),
        ("createEnquiry · listEnquiries · respondToEnquiry", '<span class="chip c-dal">server/dal/enquiries.ts</span>', "Questions and answers about an offer, visible only to the two sites", "offer detail, dashboard"),
        ("registerSite · getMySite · listSites · getSiteProfile", '<span class="chip c-dal">server/dal/sites.ts</span>', "Register a site, show the own profile, list all sites and their profiles", "/register/site, /account, /companies"),
        ("exportMyData · closeMyAccount", '<span class="chip c-dal">server/dal/account.ts</span>', "Download the own data as a file · close the account; documents on deals are kept for the other site", "/account"),
        ("memberMap · publicMap", '<span class="chip c-dal">server/dal/map.ts</span>', "Data for the map: full view for members · only released details for the public", "/map, /regional-map"),
        ("searchRequests · getRequest · listMyRequests", '<span class="chip c-dal">server/dal/requests.ts</span>', "Find open requests nearby, show one request, list the own requests", "/requests, /my-requests"),
        ("createRequest · updateRequest · publishRequest · renewRequest · closeRequest · deleteRequestDraft", '<span class="chip c-dal">server/dal/requests.ts</span>', "Create, change, publish, renew, close or delete own requests, always based on the latest version", "request form, /my-requests"),
        ("createResponse · listResponses · replyToResponse", '<span class="chip c-dal">server/dal/requests.ts</span>', "Respond to a request and reply to the response, once each. Visible only to the two sites", "/requests/[id], /my-requests"),
        ("listMatches · getMatch · ownOffersForRequest · ownRequestsForOffer", '<span class="chip c-dal">server/dal/matches.ts</span>', "List matches for the own offers and requests · compare one pair in detail, with necessary processing steps", "/matches, compatibility on /requests/[id] and /offers/[id]"),
        ("createInterest · decideInterest · counterInterest · holdInterest · moveInterestToManagement · removeInterest · listInterests · listAllocations · markInterestsRead", '<span class="chip c-dal">server/dal/interests.ts</span>', "Express interest with a quantity, propose another one and decide on it · put on hold, reopen, remove · show accepted and remaining quantities", "listing cards, /notifications, /dashboard, header bell"),
        ("getNegotiationStart · startNegotiation · listNegotiations · getNegotiation", '<span class="chip c-dal">server/dal/negotiations.ts</span>', "Determine who negotiates with whom, make the first proposal, show own negotiations with all proposals", "/negotiations, match and response pages"),
        ("counterPropose · acceptProposal · endNegotiation", '<span class="chip c-dal">server/dal/negotiations.ts</span>', "Make a counterproposal, accept, decline or withdraw. Simultaneous changes cannot overwrite each other", "/negotiations/[id]"),
        ("planExchange · listExchanges · getExchange · updateExchange · completeExchange · cancelExchange", '<span class="chip c-dal">server/dal/exchanges.ts</span>', "Plan the handover, change the date, record quantity and quality (receiving site only) or cancel", "/exchanges, /negotiations/[id], dashboard"),
        ("getMatchAssessments · getNegotiationFeasibility · saveAssessment · approveAssessment · getImpactOverview", '<span class="chip c-dal">server/dal/assessments.ts</span>', "Save and release cost and environmental comparisons, private for each site · overview of what has been achieved", "/matches/[requestId]/[offerId], /negotiations/[id], /impact"),
        ("createContract · getContract · signContract · voidContract", '<span class="chip c-dal">server/dal/contracts.ts</span>', "Create, show, sign or void a contract. Its terms are recorded unchangeably with a digital fingerprint", "/contracts/[id], /negotiations/[id]"),
        ("getExchangePayment · createPayment · handleProviderEvent · capturePayment · cancelPayment · refundPayment", '<span class="chip c-dal">server/dal/payments.ts</span>', "Simulated payment for a signed contract: create, authorise, collect, cancel, refund. Repeating a step has no second effect", "/exchanges/[id], /api/payments/webhook"),
        ("getTradeJourney", '<span class="chip c-dal">server/dal/journey.ts</span>', "Shows which of the seven steps from agreement to payment comes next, and who has to act", "/negotiations/[id], /contracts/[id], /exchanges/[id]"),
        ("getChainView · setChainConsent · listChainBenefits", '<span class="chip c-dal">server/dal/chain.ts</span>', "Release the own comparison · show the combined benefit once both sites have released theirs", "/negotiations/[id], /impact"),
        ("getCatalogue · listParks", '<span class="chip c-dal">server/dal/catalogue.ts</span>', "Material catalogue with categories, types, forms and units · industrial parks", "forms, filters, reference data"),
        ("offerProblems(offer, catalogue, mode, today)", '<span class="chip c-rule">server/domain/publish.ts</span>', "Checks an offer and names what is missing or wrong in each field", "server + offer form"),
        ("requestProblems(request, catalogue, mode, today)", '<span class="chip c-rule">server/domain/request-rules.ts</span>', "Checks a material request and names what is missing or wrong in each field", "server + request form"),
        ("evaluateMatch(request, offer, catalogue)", '<span class="chip c-rule">server/domain/matching.ts</span>', "Compares a request with an offer and gives one of four results (section 10)", "dal/matches.ts"),
        ("recommendations(candidates, matchedIds, limit)", '<span class="chip c-rule">server/domain/recommendations.ts</span>', "Suggests similar offers and requests that are not matches, nearest first", "dal/matches.ts"),
        ("termProblems · changedTerms · negotiationActions · exchangeActions", '<span class="chip c-rule">server/domain/negotiation.ts</span>', "Check a proposal, show what has changed and which steps each side may take now", "dal/negotiations.ts, dal/exchanges.ts, pages"),
        ("calculateFeasibility · calculateEnvironment", '<span class="chip c-rule">server/domain/feasibility.ts · environment.ts</span>', "Calculate costs, proceeds and the quantity from which an exchange pays off · compare the environmental effect of two routes", "dal/assessments.ts"),
        ("offerInput · offerSearchQuery", '<span class="chip c-zod">server/validation/offers.ts</span>', "Input rules for offers and for the offer search", "API routes, offer form"),
        ("requestInput · requestSearchQuery · responseInput", '<span class="chip c-zod">server/validation/requests.ts</span>', "Input rules for requests, for the request search and for responses", "API routes, request form"),
        ("negotiationStart · counterProposal · exchangeCompletion", '<span class="chip c-zod">server/validation/negotiations.ts</span>', "Input rules for proposals, decisions and the steps of an exchange", "API routes, proposal and exchange forms"),
        ("assessmentSave · assessmentApproval", '<span class="chip c-zod">server/validation/assessments.ts</span>', "Input rules for cost and environmental comparisons and their release", "API routes, assessment forms"),
        ("makeFormatters(locale, t, units)", '<span class="chip c-fe">components/offers/format.ts</span>', "Writes quantities, prices, dates and distances the same way everywhere", "cards, detail, preview"),
        ("apiRequest · apiErrorText", '<span class="chip c-fe">lib/api-client.ts</span>', "Send a request from the browser to <code>/api/*</code> and turn errors into understandable sentences", "all forms"),
        ("authClient · authErrorText", '<span class="chip c-fe">lib/auth-client.ts · auth-errors.ts</span>', "Registration, login, logout and new password in the browser", "auth forms"),
    ]
    tools = [
        ('<span class="c-node"><i class="dot"></i></span>Node.js ≥ 20.9 + npm', "Runs the program code on the server; npm installs additional packages and starts scripts", "package.json, .nvmrc"),
        ('<span class="c-app"><i class="dot"></i></span>Next.js 16 (App Router)', "Framework for pages and API in one project", "src/app/"),
        ('<span class="c-fe"><i class="dot"></i></span>React 19 · Tailwind CSS v4', "Structure and design of the pages; colours and spacing come from the Figma design", "src/components/, globals.css"),
        ('<span class="c-auth"><i class="dot"></i></span>Better Auth 1.7', "Registration and login, recognises logged-in users, limits login attempts", "server/auth.ts"),
        ('<span class="c-zod"><i class="dot"></i></span>Zod 4', "Checks every input against fixed rules", "server/validation/"),
        ('<span class="c-db"><i class="dot"></i></span>Drizzle ORM + drizzle-kit', "Connects program code and database, and transfers changes to the table structure", "server/db/, drizzle.config.ts"),
        ('<span class="c-db"><i class="dot"></i></span>PostgreSQL 17 + pg', "The database that stores all data, with the matching driver", "scripts/setup-postgres.*"),
        ('<span style="--c:var(--line-strong)"><i class="dot"></i></span>Vitest 4 · TypeScript 5.9', "Automatic tests · finds errors in the code before it runs", "*.test.ts"),
    ]
    H = []
    H.append('<!doctype html><html lang="en"><head><meta charset="utf-8">'
             '<meta name="viewport" content="width=device-width,initial-scale=1">'
             '<title>KreiswertS · How the backend works</title>'
             '<script>try{if(localStorage.getItem("kw-theme")==="dark")document.documentElement.dataset.theme="dark"}catch(e){}</script>'
             f'<style>{CSS}</style></head><body>{MARKERS}'
             '<div class="topbar"><div class="in"><span class="brand">KreiswertS · Architecture</span>'
             '<nav class="seg" aria-label="Language"><a href="architecture.html" hreflang="en" lang="en" aria-current="page">EN</a>'
             '<a href="architecture.de.html" hreflang="de" lang="de">DE</a></nav>'
             '<div class="seg" role="group" aria-label="Colour theme">'
             '<button type="button" data-theme-set="light" aria-pressed="true"><span aria-hidden="true">☀</span>Light</button>'
             '<button type="button" data-theme-set="dark" aria-pressed="false"><span aria-hidden="true">☾</span>Dark</button>'
             '</div></div></div><main class="wrap">')
    H.append('<header class="hero"><p class="eyebrow">KreiswertS · architecture · Level 1 + Level 2 complete · as of 2026-12-18</p>'
             '<h1>How the platform works – and how to extend it</h1>'
             '<div class="leads"><p class="lead">KreiswertS is a marketplace for leftover materials: companies offer what they no longer need, others look for what '
             'they can use. This page explains how the software behind it is built. Each section starts with a plain explanation, '
             'followed by the details for developers.</p><p class="lead">The platform was built in two steps. <b>Level 1</b> covers '
             'company accounts, offers, search and map. <b>Level 2</b> adds material requests, matching, negotiations, exchanges, '
             'assessments, contracts and simulated payments. Both are finished, except for the legal pages, which are still '
             'drafts.</p>'
             '<p class="lead all">Try it: <a href="https://lu4k87.github.io/web_kreiswerts/app/">live demo</a> (technical background: <code>demo/README.md</code>). The unchanged app runs there entirely in the '
             'browser, with fictional companies and ready-made logins.</p></div>'
             '<div class="stack">'
             '<div class="card c-app"><p class="k"><i class="dot"></i>Language · framework</p><p class="v">TypeScript · Next.js 16<span>The basis of pages and server</span></p></div>'
             '<div class="card c-fe"><p class="k"><i class="dot"></i>Interface</p><p class="v">React 19 · Tailwind v4<span>What users see, in German and English</span></p></div>'
             '<div class="card c-dal"><p class="k"><i class="dot"></i>Backend · security</p><p class="v">Better Auth · Zod · DAL<span>Login, checks of all input, access rights</span></p></div>'
             '<div class="card c-db"><p class="k"><i class="dot"></i>Data</p><p class="v">PostgreSQL 17 · Drizzle<span>Stores and reads all data</span></p></div>'
             '</div>'
             '<div><p class="k eyebrow" style="margin-top:8px">Colour key – the same colour means the same part everywhere on this page</p>'
             '<ul class="key">'
             '<li class="c-fe"><i></i><b>Frontend</b><span>what users see</span></li>'
             '<li class="c-app"><i></i><b>1 Next.js app</b><span>receives every request</span></li>'
             '<li class="c-auth"><i></i><b>2 Login</b><span>who is asking?</span></li>'
             '<li class="c-zod"><i></i><b>3 Validation</b><span>is the input valid?</span></li>'
             '<li class="c-dal"><i></i><b>4 Access rules</b><span>what is allowed?</span></li>'
             '<li class="c-db"><i></i><b>5 Data</b><span>database</span></li>'
             '<li class="err"><i></i><b>Error · not allowed</b><span>rejected or forbidden</span></li>'
             '</ul></div>'
             '<nav aria-label="Contents"><p class="k eyebrow" style="margin-top:8px">On this page</p><ul class="toc">'
             '<li><a href="#s1">Overview</a></li><li><a href="#terms">Terms explained</a></li><li><a href="#s2">Features + progress</a></li>'
             '<li><a href="#s3">Software parts</a></li><li><a href="#s4">Request path</a></li><li><a href="#s5">Data in pages</a></li>'
             '<li><a href="#s6">API</a></li><li><a href="#s7">Server functions</a></li><li><a href="#s8">Database</a></li>'
             '<li><a href="#s9">Status flows</a></li><li><a href="#s10">Matching</a></li><li><a href="#s11">Tools</a></li><li><a href="#s12">New feature</a></li>'
             '</ul></nav></header>')

    # 1 overview
    H.append('<section aria-labelledby="s1">' + h2("01", "layers", "Overview", "s1"))
    H.append('<p class="intro">The platform has four layers, shown from top to bottom. The browser only talks to the Next.js app. The app reaches the'
             ' data only through the server logic, which checks every access. Its code is in <code>src/server/</code>.</p>')
    H.append(f'<figure><div class="scroll">{overview()}</div>'
             '<figcaption>Steps 2 to 5 are the same whether a whole page is opened or only data is fetched. The filled blue box decides what '
             'guests, sites and the administrator may see and do.</figcaption></figure>')
    H.append('<div class="rules">'
             '<div class="card"><span class="badge no">✕</span><p><b>The browser never accesses the database directly.</b> It asks the server, and the server checks every request '
             'first.</p></div>'
             '<div class="card"><span class="badge ok">✓</span><p><b>The server decides what is visible.</b> Information a user may not see is not sent at all. Just hiding it on the '
             'page would be no protection.</p></div>'
             '<div class="card"><span class="badge zd">✓</span><p><b>One schema, two jobs.</b> The same description (Zod schema) checks the input and tells the program code which '
             'fields exist.</p></div></div>' + terms_section() + '</section>')

    # 2 features
    H.append('<section aria-labelledby="s2">' + h2("02", "grid", "Features and progress", "s2"))
    H.append('<p class="intro cols">The table lists all features. The columns show whether the parts a feature needs are finished: data storage, server '
             'logic, API and page. Below the symbols are the names used in the code; numbers such as L2\u2011001 refer to the '
             'requirements list. Sources: <code>docs/FEATURES.md</code>, <code>docs/FRONTEND.md</code> and the code as of '
             '2026-12-18.</p>')
    H.append(feature_section() + '</section>')

    # 3 components
    H.append('<section aria-labelledby="s3">' + h2("03", "box", "The software parts in detail", "s3"))
    H.append('<p class="intro">The software consists of eight parts. For each one, this section shows what it does, where its files are, its most '
             'important functions and the rules it follows. The colours match the colour key at the top.</p>')
    H.append(components_section() + '</section>')

    # 4 request
    H.append('<section aria-labelledby="s4">' + h2("04", "route", "One request, five stations", "s4"))
    H.append('<p class="intro">What happens when someone extends the offer search to 25&nbsp;km? The request passes five stations, one after the '
             'other. If a check fails, it ends there with an error message. All addresses of the API follow this order. In the code,'
             ' <code>src/app/api/offers/route.ts</code> is a good example.</p>')
    H.append(f'<figure><div class="scroll">{request()}</div></figure>')
    H.append('<div class="roles">'
             '<div class="card"><h3>Guest · not logged in</h3><p>Sees only the public pages and the public map.</p>'
             '<ul class="chips"><li>industrial parks</li><li>named sites</li><li>categories</li><li>simulated routes</li></ul></div>'
             '<div class="card"><h3>Site, pending or declined</h3><p>Sees only its own entries. It can publish, search and contact others once the administrator has approved it.</p>'
             '<ul class="chips"><li>own profile</li><li>own drafts</li><li>own offers</li></ul></div>'
             '<div class="card"><h3>Site, verified</h3><p>Publishes offers and requests, searches, contacts and responds to other sites.</p>'
             '<ul class="chips"><li>offers</li><li>requests</li><li>matches</li><li>distance</li><li>map</li><li>directory</li>'
             '<li class="plus">enquiries</li><li class="plus">responses</li><li class="plus">supplier contact, if shown</li></ul></div>'
             '<div class="card"><h3>Administrator</h3><p>Checks sites and maintains the reference data. Can read offers and requests but cannot trade.</p>'
             '<ul class="chips"><li>verification</li><li>reference data</li><li class="plus">addresses of sites</li></ul></div>'
             '</div></section>')

    # 3 ways
    H.append('<section aria-labelledby="s5">' + h2("05", "plug", "Getting data into a page", "s5"))
    H.append('<p class="intro">There are two ways to bring data into a page. Pages that only show something, such as lists and details, fetch it '
             'directly on the server (A). Parts that react to input, such as forms and the map, run in the browser and use the API '
             '(B).</p>')
    H.append('<div class="ways">'
             '<div class="card"><p class="k">A · On the server (default)</p>'
             '<div class="mini"><span class="c-app">page.tsx</span><b><i>→</i><span class="c-auth">getViewer()</span></b><b><i>→</i><span class="c-dal">DAL function</span></b><b><i>→</i><span class="c-db">DB</span></b></div>'
             '<p>The server fills the page with data before it sends it (server component). There is no waiting for data afterwards,'
             ' and the login is recognised automatically. Filters are taken from the page address.</p>'
             + code('// src/app/(platform)/offers/page.tsx\nconst page = await platformPage("browse", "/offers");\nif (page.blocked) return page.blocked;\nconst result = await searchOffers(page.viewer, query);') +
             '</div>'
             '<div class="card"><p class="k">B · In the browser</p>'
             '<div class="mini"><span class="c-fe">"use client"</span><b><i>→</i><span class="c-app">fetch /api/…</span></b><b><i>→</i><span class="c-app">route</span></b><b><i>→</i><span class="c-dal">DAL</span></b></div>'
             '<p>For forms and buttons (client component). They send data through the API and show the answer without reloading the '
             'page. Login and registration use <code>authClient</code>, the interface to <code>/api/auth/*</code>.</p>'
             + code('"use client";\nconst result = await apiRequest(\n  "POST", "/api/my/offers", body);\nif (!result.ok) showProblems(\n  result.error.fields);') +
             '</div>'
             '<div class="card no"><p class="k">✕ Never</p>'
             '<p><b>Access the database directly from a page or component (<code>@/server/db/*</code>).</b> This would bypass login,'
             ' input checks and access rules.</p>'
             '<p>Files marked <code>"use client"</code> run in the browser. If they use server code, the build stops with an error. '
             'Instead, they fetch data with <code>fetch</code>.</p>'
             '</div></div></section>')

    # 6 API
    H.append('<section aria-labelledby="s6">' + h2("06", "api", "The API, sorted by feature", "s6"))
    H.append('<p class="intro cols">This section is a reference for developers. Each row is one address with a defined task: who may use it, what is sent '
             'and what comes back. <b>GET</b> reads data, <b>POST</b> creates something or triggers a step, <b>PUT</b> saves changes'
             ' and <b>DELETE</b> deletes. The code is in <code>src/app/api/</code>; the login addresses come from the library Better'
             ' Auth.</p>')
    H.append(api_section() + '</section>')

    H.append('<section aria-labelledby="s7">' + h2("07", "fn", "Ready-made server functions", "s7"))
    H.append('<p class="intro">These functions already exist and can be used in new pages and features. Developers import them with '
             '<code>@/server/…</code> or <code>@/lib/…</code>. Data is read and changed only through the functions in '
             '<code>dal/</code>.</p>')
    H.append('<div class="tw"><table class="fns"><thead><tr><th>Function</th><th>File</th><th>What it does</th><th>Used by</th></tr></thead><tbody>'
             + "".join(f'<tr><td class="m">{fn_list(a)}</td><td>{wrap_path(b)}</td><td>{c}</td><td>{d}</td></tr>' for a, b, c, d in fns)
             + '</tbody></table></div></section>')

    # 6 database
    H.append('<section aria-labelledby="s8">' + h2("08", "db", "The database", "s8"))
    k = kind_counts()
    total, auth = sum(k.values()), k.get("login", 0)
    H.append('<p class="intro cols">' + L(
        f"The database has {total} tables: {total - auth} for the platform and {auth} for the login. Most data belongs to a site "
        "(<code>sites</code>), for example its offers and requests. Short lists such as delivery options are stored directly with "
        "the entry. Earlier versions of offers, requests, exchanges, contracts and site checks are kept in the table "
        "<code>history</code>.",
        f"Die Datenbank hat {total} Tabellen: {total - auth} für die Plattform und {auth} für den Login. Die meisten Daten gehören zu "
        "einem Standort (<code>sites</code>), zum Beispiel seine Angebote und Gesuche. Kurze Listen wie die Lieferoptionen stehen "
        "direkt beim Eintrag. Frühere Fassungen von Angeboten, Gesuchen, Austauschen, Verträgen und Standortprüfungen bleiben in "
        "der Tabelle <code>history</code> erhalten.") + '</p>')
    cards = [("main", "main tables", "The actual content of the platform, e.g. sites, offers, requests, contracts and payments. Each has its own table."),
             ("history", "history tables", "Record every change. Entries are only added, never overwritten, so contracts and payments can be traced later. (X-04)"),
             ("ref", "reference tables", "Fixed lists to choose from: material catalogue, units, industrial parks and emission factors. New materials are simply added as entries."),
             ("detail+link", "detail tables", "The photo of an offer. It is stored separately so that it is only loaded when it is shown."),
             ("login", "login tables", "User accounts, passwords and logins. The login library Better Auth specifies their structure."),
             ("demo", "demo table", "The five example cases A–E. They are always simulated.")]
    H.append('<div class="tkinds">' + "".join(
        f'<div class="kpi"><b>{sum(k.get(x, 0) for x in key.split("+"))}</b><span>{label}</span><p>{text}</p></div>'
        for key, label, text in cards if sum(k.get(x, 0) for x in key.split("+"))) + '</div>')
    H.append(f'<figure><div class="scroll">{tables_overview()}</div>'
             '<figcaption>The label on the right shows the kind of table. <b>HISTORY</b>: records changes · <b>DETAIL</b>: additional data of an'
             ' entry · <b>REFERENCE</b>: fixed lists to choose from, filled with <code>npm run db:seed</code> · <b>DEMO</b>: '
             'simulated examples · no label: main content. The overview is created automatically from the files '
             '<code>schema.ts</code> and <code>auth-schema.ts</code>.</figcaption></figure>')
    H.append('<div class="card tfewer"><h3>Could it be fewer tables?</h3>'
             '<p class="cols">Hardly. The history tables for proposals and payments could be merged into the general one. But then the database '
             'could check fewer details, and contracts and payments could no longer be traced detail by detail. Only one table could'
             ' really be dropped, <code>demo_cases</code>: it holds five fixed texts that could also be in the program code.</p></div>')
    H.append('<h3 class="tsub">How the tables are connected</h3>')
    H.append('<p class="intro">Tables refer to each other: an offer, for example, stores the number of the site it belongs to. The arrows show these '
             'references. Only the most important tables and columns are shown.</p>')
    H.append(f'<figure><div class="scroll">{database()}</div>'
             '<figcaption><b>PK</b> (primary key): the unique number of an entry · <b>FK</b> (foreign key): a reference to an entry in another '
             'table, shown by the arrow · <b>UQ</b> (unique): each value may occur only once. The structure of the tables is defined'
             ' in <code>src/server/db/schema.ts</code>; <code>npm run db:migrate</code> transfers it to the database, <code>npm run '
             'db:seed</code> fills in the reference data.</figcaption></figure></section>')

    # 7 status
    H.append('<section aria-labelledby="s9">' + h2("09", "flow", "Status flows", "s9"))
    H.append('<p class="intro">Offers, sites, negotiations and exchanges always have a status. The diagram shows which status can follow which. Other'
             ' changes are not possible: the function <code>canTransition()</code> checks each one. All rules are in one file, '
             '<code>src/server/domain/status.ts</code>.</p>')
    H.append(f'<figure><div class="scroll">{status()}</div>'
             '<figcaption>A double frame marks a final status. Material requests follow the same steps as offers; on closing, “fulfilled” or '
             '“withdrawn” is recorded. A closed offer does not mean that material was handed over. A negotiation stays open while '
             'counterproposals are made. An expired proposal can no longer be accepted.</figcaption></figure></section>')

    # matching
    H.append('<section aria-labelledby="s10">' + h2("10", "match", "Matching: does an offer fit a request?", "s10"))
    H.append('<p class="intro cols">The platform compares a material request with an offer, one criterion at a time: material, quantity, period and so on.'
             ' The result is not a score but one of four statements, checked in the order shown. The first one that applies counts. '
             'Results are not stored, so a change to the offer or request takes effect immediately. The code is in '
             '<code>src/server/domain/matching.ts</code>, function <code>evaluateMatch()</code>.</p>')
    H.append('<div class="rules four">'
             '<div class="card"><span class="badge no">✕</span><p><b>Incompatible</b>At least one requirement is not met. Lists only show how many such pairs there are.</p></div>'
             '<div class="card"><span class="badge">2</span><p><b>Processing required</b>The material fits once it has been processed, e.g. sorted, ground or regranulated. The '
             'necessary steps are named.</p></div>'
             '<div class="card"><span class="badge">3</span><p><b>Conditional</b>Nothing speaks against it, but at least one detail is unclear, e.g. because evidence is missing.</p></div>'
             '<div class="card"><span class="badge ok">✓</span><p><b>Compatible on declared data</b>All requirements are met according to the details given by both sites.</p></div>'
             '</div>')
    H.append('<div class="rules">'
             '<div class="card"><span class="badge zd">H</span><p><b>Requirements must be met</b>Category, material type, form, origin, quantity, period, evidence and sample, and '
             'technical details marked as required.</p></div>'
             '<div class="card"><span class="badge zd">P</span><p><b>Preferences do not change the result</b>Regular supply, highest price and delivery are only shown alongside.</p></div>'
             '<div class="card"><span class="badge zd">?</span><p><b>Unknown does not mean unsuitable</b>If details are missing, the platform does not rule out a match. People have to '
             'check it.</p></div>'
             '</div></section>')

    # tools
    H.append('<section aria-labelledby="s11">' + h2("11", "tool", "Tools and commands", "s11"))
    H.append('<div class="tw"><table><thead><tr><th>Tool</th><th>Job</th><th>Where</th></tr></thead><tbody>'
             + "".join(f'<tr><td><b>{a}</b></td><td>{b}</td><td class="m">{c}</td></tr>' for a, b, c in tools)
             + '</tbody></table></div>')
    H.append('<div class="setup"><h3>Setting up a computer</h3><p>These five steps are needed once per computer. Enter the commands in a terminal, in '
             'the project folder. They install Node.js (at least 20.9) and the database PostgreSQL 17.</p>'
             '<div class="osgrid">' + "".join(os_block(*o) for o in SETUP_OS) + '</div>'
             '<p class="oscheck"><b>Check:</b> start the app with <code>npm run dev</code> and open this address in the browser: '
             '<code>http://localhost:3000/api/health</code>. If everything works, it shows <code>{"ok":true,"db":"up"}</code>. Login'
             ' only works at <code>http://localhost:3000</code>, because this address is set in <code>BETTER_AUTH_URL</code>.</p></div>')
    H.append('<div class="cmds" style="margin-top:16px">'
             '<div class="card"><h3>Every day</h3>' + code(
                 "# start the app\nnpm run dev\n# then open in the browser:\n# http://localhost:3000") + '</div>'
             '<div class="card"><h3>Database</h3>' + code(
                 "# update the tables\nnpm run db:migrate\n# fill in reference and demo data\nnpm run db:seed -- --demo\n# view the data\nnpm run db:studio") + '</div>'
             '<div class="card"><h3>Before every commit</h3>' + code(
                 "# check the code, run the tests\nnpm run check\n# create the finished app\nnpm run build") + '</div>'
             '</div></section>')

    # 9 new feature
    H.append('<section aria-labelledby="s12">' + h2("12", "plus", "Adding a feature", "s12"))
    H.append('<ol class="steps">'
             '<li><b>Plan</b><p>Describe the feature briefly in <code>docs/FEATURES.md</code>: what it does, which data it needs, which '
             'rules apply and what is still open.</p></li>'
             '<li><b>Define rules and data</b><p>Add new status values to <code>status.ts</code>, with a test. Add new tables to '
             '<code>schema.ts</code>, then transfer them to the database with <code>npm run db:generate</code> and <code>npm run '
             'db:migrate</code>.</p></li>'
             '<li><b>Define what is visible</b><p>Specify on the server which details a page receives. Examples are '
             '<code>OfferCard</code> and <code>OfferDetail</code>. The page shows exactly these details.</p></li>'
             '<li><b>Build the five stations</b><div class="mini"><span class="c-app">Route</span><b><i>→</i><span class="c-auth">Auth</span></b><b><i>→</i><span class="c-zod">Zod</span></b><b><i>→</i><span class="c-dal">DAL</span></b><b><i>→</i><span class="c-db">Drizzle</span></b></div><p>Then add the new address to the list in <code>docs/FRONTEND.md</code>.</p></li>'
             '</ol>')
    H.append('</section>')
    H.append('<footer><p>Sources: <code>README.md</code>, <code>docs/FRONTEND.md</code>, <code>docs/FEATURES.md</code> and the code in '
             '<code>src/</code> as of 2026-12-18. The platform is a prototype and contains only fictional demo data. This page must be updated '
             'whenever the code changes.</p></footer>')
    H.append('</main><script>(function(){var r=document.documentElement,b=document.querySelectorAll("[data-theme-set]");'
             'function s(t){if(t==="dark")r.dataset.theme="dark";else delete r.dataset.theme;'
             'b.forEach(function(x){x.setAttribute("aria-pressed",String(x.dataset.themeSet===t))});'
             'try{localStorage.setItem("kw-theme",t)}catch(e){}}'
             'b.forEach(function(x){x.addEventListener("click",function(){s(x.dataset.themeSet)})});'
             's(r.dataset.theme==="dark"?"dark":"light");'
             'document.querySelectorAll(".seg a[hreflang]").forEach(function(a){a.addEventListener("click",function(){'
             'if(location.hash)a.href=a.getAttribute("href").split("#")[0]+location.hash})})})();</script></body></html>')
    return "".join(H)


OUT.write_text(page(), encoding="utf-8")
print("wrote", OUT, OUT.stat().st_size, "bytes")
