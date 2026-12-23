#!/usr/bin/env python3
"""Nabewerking van de kennisbanken op raakpunt.com.

De kennisbanken worden in een ander project gemaakt en hier in hun geheel
vervangen. Dit script zet daarna de site-laag er weer op en maakt de inhoud
leesbaar zonder JavaScript:

1. Kop: titel met " | Raakpunt", canonical, favicons en deelgegevens.
2. Navigatie bovenaan: Home, Dienst, Kennis, Artikelen en Neem contact op.
3. De strook "Wat je hier vindt" onder de kerncijfers.
   Voor de kennisbank vertrouwenswerk ook een eigen zoektitel en de regel "Lees ook".
4. GoatCounter.
5. Statische inhoud: kerncijfers, rubrieken, alle onderwerpen en alle vragen
   van de ingangen staan als gewone HTML in de pagina. Zoekmachines en
   AI-zoekdiensten die geen JavaScript uitvoeren, lezen zo de hele kennisbank.
   Het script op de pagina vervangt die inhoud bij het laden door dezelfde
   inhoud, dus voor bezoekers verandert er niets.

Gebruik (vanuit de hoofdmap van de repository):

    python3 tools/kennisbank.py            # beide kennisbanken bijwerken
    python3 tools/kennisbank.py --check    # alleen controleren, niets schrijven

Nodig: Python 3 met Playwright (pip install playwright; playwright install chromium).
Het script is idempotent: nog een keer draaien verandert niets.
"""

import functools
import html
import http.server
import os
import re
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
BASIS = "https://www.raakpunt.com/"

BOOKING = ("https://bookings.cloud.microsoft/bookwithme/user/948a0fbf51d94b419a5db0539b9b426a@raakpunt.com/"
           "meetingtype/SVRwCe7HMUGxuT6WGxi68g2?anonymous&amp;ismsaljsauthenabled")

KENNISBANKEN = {
    "kennisbank-vertrouwenswerk.html": {"dienst": "dienst-vertrouwenspersoon.html", "onderwerp": "vp",
        # Titel en omschrijving voor zoekmachines; ze vervangen die uit het bronbestand.
        "titel": "Vertrouwenspersoon en de Arbowet: kennisbank | Raakpunt",
        "beschrijving": "Wat zegt de Arbowet over de vertrouwenspersoon, melden en ongewenst gedrag? Per onderwerp de kern, de officiële bron en de datum van controle.",
        "verder": [("vertrouwenspersoon-verplicht.html", "Is een vertrouwenspersoon verplicht?"),
                   ("wat-doet-een-extern-vertrouwenspersoon.html", "Wat doet een vertrouwenspersoon?"),
                   ("dienst-vertrouwenspersoon.html", "Extern vertrouwenspersoon voor jouw organisatie")]},
    "kennisbank-aanbestedingsrecht.html": {"dienst": "dienst-organisatieadvies.html", "onderwerp": "tender"},
}

GOATCOUNTER = ('<!-- Bezoekers tellen zonder cookies of persoonsgegevens (GoatCounter) -->\n'
               '<script data-goatcounter="https://raakpunt.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>\n')

NAV_CSS = """.kb-nav{display:flex;align-items:center;gap:22px;font-size:14.5px;font-weight:500}
.kb-nav a{color:var(--ink);text-decoration:none;opacity:.8}
.kb-nav a:hover{opacity:1}
.kb-nav a.kb-cta{opacity:1;border:1.5px solid var(--ink);padding:8px 16px;font-weight:600}
@media(max-width:640px){.kb-nav a.kb-hide{display:none}}
"""

WAAROM_CSS = """.waarom{list-style:none;margin:22px 0 0;padding:18px 0 0;border-top:1px solid rgba(255,255,255,.3);display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px 28px}
.waarom li{font-size:14.5px;line-height:1.55;color:rgba(255,255,255,.9)}
.waarom b{display:block;font-size:15.5px;color:var(--onhero);margin-bottom:2px}
.waarom a{color:var(--onhero);font-weight:600;text-decoration:underline;text-underline-offset:3px}
@media(max-width:760px){.waarom{grid-template-columns:1fr}}
"""

WAAROM_HTML = f"""<ul class="waarom" aria-label="Wat je hier vindt">
<li><b>Gecontroleerd en gedateerd</b>Bij elk onderwerp de officiële bron en de datum waarop die is gecontroleerd.</li>
<li><b>Wet en praktijk apart</b>Je ziet wat uit de wet volgt en wat praktijkadvies is.</li>
<li><b>Een mens achter de tekst</b>Past het niet precies op jouw situatie? <a data-goatcounter-click="kennismaking-plannen-kennisbank" href="{BOOKING}" target="_blank" rel="noopener">Plan een kennismaking</a> of mail naar <a href="mailto:daan@raakpunt.com">daan@raakpunt.com</a>.</li>
</ul>"""

# Containers die het script op de pagina vult; hier krijgen ze dezelfde inhoud alvast als HTML.
CONTAINERS = ["facts", "nav", "ingpanel", "list", "foot"]


def kop(s, naam):
    """Titel, canonical, favicons en deelgegevens."""
    m = re.search(r"<title>(.*?)</title>", s, re.S)
    titel = html.unescape(m.group(1).strip()) if m else ""
    if titel and not titel.endswith("| Raakpunt"):
        titel = titel + " | Raakpunt"
        s = s.replace(m.group(0), f"<title>{html.escape(titel, quote=False)}</title>", 1)
    if 'rel="canonical"' not in s:
        d = re.search(r'<meta name="description" content="([^"]*)">', s)
        beschrijving = d.group(1) if d else ""
        blok = (f'\n<link rel="canonical" href="{BASIS}{naam}">\n'
                '<link rel="icon" href="favicon.svg" type="image/svg+xml">\n'
                '<link rel="icon" href="favicon-32.png" sizes="32x32" type="image/png">\n'
                '<link rel="apple-touch-icon" href="apple-touch-icon.png">\n'
                '<meta property="og:type" content="website">\n'
                '<meta property="og:site_name" content="Raakpunt">\n'
                f'<meta property="og:title" content="{html.escape(titel)}">\n'
                f'<meta property="og:description" content="{beschrijving}">\n'
                f'<meta property="og:url" content="{BASIS}{naam}">\n'
                f'<meta property="og:image" content="{BASIS}og-raakpunt.jpg">\n'
                '<meta name="twitter:card" content="summary_large_image">')
        anker = d.group(0) if d else "</title>"
        s = s.replace(anker, anker + blok, 1)
    return s


def zoektitel(s, naam):
    """Eigen titel en omschrijving voor zoekmachines, ook in de deelgegevens."""
    c = KENNISBANKEN[naam]
    if "titel" in c:
        t = html.escape(c["titel"])
        s = re.sub(r"<title>.*?</title>", lambda m: f"<title>{t}</title>", s, count=1, flags=re.S)
        s = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + t, s, count=1)
    if "beschrijving" in c:
        d = html.escape(c["beschrijving"])
        s = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + d, s, count=1)
        s = re.sub(r'(<meta property="og:description" content=")[^"]*', lambda m: m.group(1) + d, s, count=1)
    return s


def verder(s, naam):
    """Regel met links naar de uitlegpagina's en de dienst, onder de strook "Wat je hier vindt"."""
    s = re.sub(r'\n<p class="kb-verder">.*?</p>', "", s, count=1, flags=re.S)
    links = KENNISBANKEN[naam].get("verder")
    if not links:
        return s
    if WAAROM_HTML not in s:
        raise SystemExit(f"{naam}: strook Wat je hier vindt niet gevonden; links niet gezet")
    regel = "".join(f'<a href="{u}">{html.escape(t)}</a>' for u, t in links)
    return s.replace(WAAROM_HTML, WAAROM_HTML + f'\n<p class="kb-verder"><span>Lees ook</span>{regel}</p>', 1)


def navigatie(s, naam):
    c = KENNISBANKEN[naam]
    nav = ('<nav class="kb-nav" aria-label="Site"><a class="kb-hide" href="index.html#diensten">Diensten</a>'
           '<a class="kb-hide" href="index.html#over-daan">Over Daan</a><a class="kb-hide" href="index.html#werkwijze">Werkwijze</a>'
           '<a class="kb-hide" href="kennis.html">Kennis</a><a class="kb-hide" href="artikelen/">Artikelen</a>'
           f'<a class="kb-cta" href="index.html?onderwerp={c["onderwerp"]}#contact">Neem contact op</a></nav>')
    s2, n = re.subn(r'<nav class="kb-nav"[^>]*>.*?</nav>', nav, s, count=1, flags=re.S)
    if not n:
        # Nieuwe versie zonder navigatie: zet die achter het logo in de kopbalk.
        if "</div></header>" not in s:
            raise SystemExit(f"{naam}: kopbalk niet gevonden; navigatie niet gezet")
        s2 = s.replace("</div></header>", nav + "\n</div></header>", 1)
    s2 = s2.replace('<a class="brand" href="https://www.raakpunt.com">', '<a class="brand" href="index.html">', 1)
    if ".kb-nav{" not in s2:
        i = s2.index("</style>")
        s2 = s2[:i] + NAV_CSS + s2[i:]
    return s2


def huisstijl(s):
    """De kennisbank in de stijl van de rest van de site: licht, rustige labels, geen zijstrepen.
    De opmaak staat in site/kennisbank.css, dat na de stijlen van de kennisbank wordt geladen."""
    # "Zonder Oordeel · Kennisbank" boven de kop wordt alleen de dienstnaam; de kop zegt al dat het een kennisbank is.
    s = re.sub(r'(<div class="eyebrow"><span class="rule"></span>[^<]*?) · Kennisbank</div>', r'\1</div>', s, count=1)
    if 'href="kennisbank.css"' not in s:
        s = s.replace("</head>", '<link rel="stylesheet" href="kennisbank.css">\n</head>', 1)
    return s


def goatcounter(s):
    if "gc.zgo.at" in s:
        return s
    return s.replace("</body>", GOATCOUNTER + "</body>", 1)


def container_re(cid):
    # Een lege container, of een container die al statische inhoud tussen de merktekens heeft.
    return re.compile(
        r'(<(div)\b[^>]*\bid="' + cid + r'"[^>]*>)(?:<!--statisch:' + cid + r'-->.*?<!--/statisch:' + cid + r'-->)?(</div>)',
        re.S)


def statisch_invullen(s, naam, inhoud):
    for cid in CONTAINERS:
        rx = container_re(cid)
        if not rx.search(s):
            raise SystemExit(f"{naam}: container #{cid} niet gevonden")
        s = rx.sub(lambda m: m.group(1) + f"<!--statisch:{cid}-->" + inhoud[cid] + f"<!--/statisch:{cid}-->" + m.group(3), s, count=1)
    return s


def waarom(s):
    if 'class="waarom"' not in s:
        anker = "<!--/statisch:facts--></div>"
        if anker not in s:
            raise SystemExit("strook Wat je hier vindt: anker na de kerncijfers niet gevonden")
        s = s.replace(anker, anker + "\n" + WAAROM_HTML, 1)
    if ".waarom{" not in s:
        i = s.index("</style>")
        s = s[:i] + WAAROM_CSS + s[i:]
    return s


def momentopname(namen):
    """Laat het script op elke pagina de inhoud opbouwen en neem die over."""
    from playwright.sync_api import sync_playwright

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE)

    class Stil(handler.func):
        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Stil, directory=SITE))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    poort = srv.server_address[1]
    uit = {}
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            ctx = b.new_context(viewport={"width": 1280, "height": 900})
            ctx.route("**/gc.zgo.at/**", lambda r: r.abort())
            ctx.route("**/fonts.googleapis.com/**", lambda r: r.abort())
            for naam in namen:
                pg = ctx.new_page()
                fouten = []
                pg.on("pageerror", lambda e: fouten.append(str(e)))
                pg.goto(f"http://127.0.0.1:{poort}/{naam}")
                pg.wait_for_function("document.querySelectorAll('#list article.topic').length > 0")
                d = pg.evaluate("""() => {
                  const strip = h => h.replace(/<!--\\/?statisch:[a-z]+-->/g, '');
                  const r = {};
                  r.facts = strip(document.getElementById('facts').innerHTML);
                  r.nav = strip(document.getElementById('nav').innerHTML).replace(/ class="on"/g, '');
                  r.list = strip(document.getElementById('list').innerHTML);
                  r.foot = document.getElementById('foot').innerHTML;
                  const tabs = [...document.querySelectorAll('#ingtabs .tab')];
                  const delen = [];
                  for (const t of tabs) { t.click(); delen.push(strip(document.getElementById('ingpanel').innerHTML)); }
                  r.ingpanel = delen.join('');
                  r.aantal = document.querySelectorAll('#list article.topic').length;
                  r.vragen = tabs.length;
                  return r;
                }""")
                if fouten:
                    raise SystemExit(f"{naam}: scriptfouten op de pagina: {fouten}")
                uit[naam] = d
                pg.close()
            b.close()
    finally:
        srv.shutdown()
    return uit


def main():
    alleen_check = "--check" in sys.argv
    namen = [n for n in KENNISBANKEN if os.path.exists(os.path.join(SITE, n))]
    bron = {}
    for naam in namen:
        s = open(os.path.join(SITE, naam), encoding="utf-8").read()
        s = huisstijl(goatcounter(navigatie(zoektitel(kop(s, naam), naam), naam)))
        bron[naam] = s
        # Tijdelijk wegschrijven, zodat de momentopname met de juiste kop en navigatie draait.
        if not alleen_check:
            open(os.path.join(SITE, naam), "w", encoding="utf-8").write(s)
    snap = momentopname(namen)
    veranderd = []
    for naam in namen:
        pad = os.path.join(SITE, naam)
        oud = open(pad, encoding="utf-8").read()
        s = verder(waarom(statisch_invullen(bron[naam], naam, snap[naam])), naam)
        if s != oud:
            veranderd.append(naam)
            if not alleen_check:
                open(pad, "w", encoding="utf-8").write(s)
        print(f"{naam}: {snap[naam]['aantal']} onderwerpen en de vragen van {snap[naam]['vragen']} ingangen als HTML in de pagina")
    if alleen_check and veranderd:
        print("Niet bijgewerkt: " + ", ".join(veranderd) + ". Draai python3 tools/kennisbank.py")
        sys.exit(1)
    print("Bijgewerkt: " + (", ".join(veranderd) if veranderd else "niets, alles was al in orde"))


if __name__ == "__main__":
    main()
