#!/usr/bin/env python3
"""Bouwt de artikelpagina's van raakpunt.com.

Bron: content/artikelen/*.md (kop met slug, titel, datum, linkedin, rubriek, optioneel reeks;
daarna elke regel een alinea). Uitvoer:
  site/artikelen/index.html        overzicht, nieuwste eerst, zonder datums
  site/artikelen/<slug>.html       een pagina per artikel, met datum en link naar LinkedIn
  site/index.html                  blok met de drie nieuwste artikelen tussen de ARTIKELEN-markeringen
  site/sitemap.xml                 alle pagina's, artikelen met datum

Opmaak, kop en voet worden overgenomen uit site/index.html, zodat menu en huisstijl gelijk blijven.
Gebruik: python3 tools/artikelen.py
"""
import glob
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
BRON = os.path.join(ROOT, "content", "artikelen")
DOMEIN = "https://www.raakpunt.com"

MAANDEN = ["januari", "februari", "maart", "april", "mei", "juni", "juli",
           "augustus", "september", "oktober", "november", "december"]
RUBRIEKEN = {  # volgorde van de filterknoppen en kleur per rubriek
    "Vertrouwenswerk": "amber",
    "Tenderwerk": "blue",
    "Mijn pad": "sage",
}
REEKSEN = {
    "als-geld-geen-rol-zou-spelen": "Reeks: Als geld geen rol zou spelen",
}

# Links onder elk artikel naar de uitleg en de dienst die erbij horen, per rubriek.
VERDER = {
    "Vertrouwenswerk": [
        ("vertrouwenspersoon-verplicht.html", "Is een vertrouwenspersoon verplicht?"),
        ("wat-doet-een-extern-vertrouwenspersoon.html", "Wat doet een vertrouwenspersoon?"),
        ("dienst-vertrouwenspersoon.html", "Extern vertrouwenspersoon voor jouw organisatie"),
    ],
    "Tenderwerk": [
        ("winnende-tendertekst-schrijven.html", "Hoe schrijf je een winnende tendertekst?"),
        ("moet-ik-inschrijven.html", "Moet ik op deze aanbesteding inschrijven?"),
        ("dienst-organisatieadvies.html", "Organisatieadvies en tenders"),
    ],
}

EXTRA_CSS = """
  /* ---------- ARTIKELEN ---------- */
  .art-hero{background:var(--cream);color:var(--ink-text);padding-block:0;border-bottom:1px solid rgba(32,38,26,.14);}
  .art-hero .wrap{padding-block:72px 60px;}
  @media (max-width:640px){ .art-hero .wrap{padding-block:48px 40px;} .art-body p{font-size:17px;} }
  .art-label{display:flex;align-items:center;gap:8px;margin-bottom:16px;font-size:15px;color:var(--paper-text);}
  .art-label::before{content:"";width:10px;height:10px;border-radius:50%;background:var(--kleur,var(--sage));}
  .k-amber{--kleur:var(--amber);} .k-blue{--kleur:var(--blue);} .k-sage{--kleur:var(--sage);}
  .art-hero h1{font-size:clamp(2rem,4.4vw,3.1rem);line-height:1.1;color:var(--ink-text);max-width:24ch;}
  .art-hero.long h1{font-size:clamp(1.7rem,3.4vw,2.4rem);max-width:34ch;}
  .art-hero p.lead{margin-top:22px;font-size:18px;line-height:1.65;color:var(--paper-text);max-width:60ch;}
  .art-meta{margin-top:24px;font-size:14.5px;color:var(--paper-text);}
  .art-meta a{color:var(--sage-deep);}
  .art-body{padding-block:64px 40px;}
  .art-body p{max-width:66ch;font-size:18px;line-height:1.75;color:var(--ink-text);margin:0 0 20px;}
  .art-body a{color:var(--sage-deep);}
  .art-fig{margin:28px 0 32px;max-width:560px;}
  .art-fig img{width:100%;height:auto;display:block;}
  .art-body hr{border:0;text-align:left;max-width:66ch;margin:32px 0;}
  .art-body hr::after{content:"· · ·";color:var(--sage);letter-spacing:.3em;font-size:18px;}
  .art-reeks{max-width:66ch;background:var(--cream-deep);border-left:3px solid var(--sage);padding:22px 26px;margin:36px 0 0;}
  .art-reeks .eyebrow{color:var(--sage-deep);margin-bottom:10px;}
  .art-reeks ol,.art-reeks ul{margin:0;padding-left:22px;}
  .art-reeks li{margin:6px 0;}
  .art-reeks li a{color:var(--ink-text);}
  .art-reeks li.nu{font-weight:600;}
  .art-nav{display:flex;justify-content:space-between;gap:16px 32px;flex-wrap:wrap;max-width:66ch;margin-top:44px;padding-top:22px;border-top:1px solid rgba(32,38,26,.14);font-size:15px;}
  .art-nav a{color:var(--sage-deep);font-weight:600;text-decoration:none;}
  .art-nav a:hover{text-decoration:underline;}
  .art-nav span{display:block;font-size:14px;color:var(--paper-text);margin-bottom:4px;font-weight:500;}
  .art-filter{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 30px;}
  .art-filter button{font-family:var(--font-body);font-size:15px;padding:8px 16px;min-height:40px;border:1px solid var(--sage-deep);border-radius:999px;background:transparent;color:var(--sage-deep);cursor:pointer;transition:background-color .2s,color .2s;}
  .art-filter button[aria-pressed="true"]{background:var(--sage-deep);color:var(--cream);}
  .art-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:2px;background:rgba(32,38,26,.08);}
  .art-card{background:var(--cream-deep);border-left:3px solid var(--sage);padding:28px 30px;display:flex;flex-direction:column;gap:12px;text-decoration:none;color:inherit;}
  .art-card.amber{border-left-color:var(--amber);}
  .art-card.blue{border-left-color:var(--blue);}
  .art-card.sage{border-left-color:var(--sage);}
  .art-card:hover h3{text-decoration:underline;}
  .art-card .tag{font-size:14px;color:var(--paper-text);}
  .art-card h3{font-size:1.3rem;line-height:1.25;color:var(--ink);}
  .art-card p{margin:0;font-size:15px;color:var(--paper-text);}
  .art-card .lees{margin-top:auto;font-weight:600;font-size:14.5px;color:var(--sage-deep);}
  .art-card[hidden]{display:none;}
  .art-more{margin-top:30px;}
"""


# ---------------------------------------------------------------- bron inlezen

def lees_artikelen():
    arts = []
    for pad in sorted(glob.glob(os.path.join(BRON, "*.md"))):
        tekst = open(pad, encoding="utf-8").read()
        m = re.match(r"---\n(.*?)\n---\n(.*)", tekst, re.S)
        if not m:
            raise SystemExit(f"Geen kop gevonden in {pad}")
        kop = dict(re.findall(r"^(\w+): (.*)$", m.group(1), re.M))
        for veld in ("slug", "titel", "datum", "linkedin", "rubriek"):
            if veld not in kop:
                raise SystemExit(f"Veld {veld} ontbreekt in {pad}")
        if kop["rubriek"] not in RUBRIEKEN:
            raise SystemExit(f"Onbekende rubriek {kop['rubriek']} in {pad}")
        kop["regels"] = [r.strip() for r in m.group(2).split("\n") if r.strip()]
        kop["beelden"] = [b for r in kop["regels"] for b in re.findall(r"^!\[[^\]]*\]\(([^)]+)\)$", r)]
        kop["tekstregels"] = [r for r in kop["regels"] if not r.startswith("![")]
        arts.append(kop)
    arts.sort(key=lambda a: a["datum"], reverse=True)
    return arts


def datum_nl(iso):
    j, m, d = iso.split("-")
    return f"{int(d)} {MAANDEN[int(m) - 1]} {j}"


def inline(tekst):
    """Escape en zet [tekst](url) om in een link."""
    delen = re.split(r"(\[[^\]]+\]\([^)]+\))", tekst)
    uit = []
    for deel in delen:
        m = re.fullmatch(r"\[([^\]]+)\]\(([^)]+)\)", deel)
        if m:
            uit.append(f'<a href="{html.escape(m.group(2))}">{html.escape(m.group(1))}</a>')
        else:
            uit.append(html.escape(deel, quote=False))
    return "".join(uit)


def platte_tekst(tekst):
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", tekst)


def zonder_knipoog(tekst):
    """Emoticons als ;) en :) passen in het artikel, niet in een fragment op een overzicht."""
    return re.sub(r"\s*[;:]-?\)", "", tekst).strip()


def intro(art, lengte=170):
    tekst = zonder_knipoog(platte_tekst(art["tekstregels"][0]))
    if len(tekst) < 90 and len(art["tekstregels"]) > 1:
        tekst += " " + zonder_knipoog(platte_tekst(art["tekstregels"][1]))
    if len(tekst) <= lengte:
        return tekst
    kort = tekst[:lengte].rsplit(" ", 1)[0].rstrip(",;:.!?\"' ")
    return kort + "…"


# ---------------------------------------------------------------- sjabloon uit index.html

def sjabloon():
    s = open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
    head_links = re.search(r'(<link rel="preconnect".*?\n<link rel="stylesheet"[^>]*>)', s, re.S).group(1)
    stijl = re.search(r"<style>(.*?)</style>", s, re.S).group(1)
    stijl = re.sub(r"\n  /\* ---------- ARTIKELEN ---------- \*/.*", "\n", stijl, flags=re.S)
    kop = re.search(r"(<header>.*?</header>)", s, re.S).group(1)
    voet = re.search(r"(<footer>.*?</footer>)", s, re.S).group(1)
    scripts = re.findall(r"<script>.*?</script>", s, re.S)
    nav_script = next(x for x in scripts if "nav-toggle" in x)
    return head_links, stijl, kop, voet, nav_script


def herschrijf_links(fragment, prefix):
    """Relatieve links uit index.html geschikt maken voor pagina's in een submap."""
    def vervang(m):
        attr, url = m.group(1), m.group(2)
        if re.match(r"^(https?:|mailto:|tel:|data:|//)", url):
            return m.group(0)
        if url.startswith("#"):
            url = "index.html" + url
        return f'{attr}="{prefix}{url}"'
    return re.sub(r'(href|src)="([^"]*)"', vervang, fragment)


def pagina(titel, beschrijving, canoniek, inhoud, extra_head=""):
    head_links, stijl, kop, voet, nav_script = sjabloon()
    kop = herschrijf_links(kop, "../").replace('href="../artikelen/"', 'href="./"')
    voet = herschrijf_links(voet, "../").replace('href="../artikelen/"', 'href="./"')
    return f"""<!DOCTYPE html>
<html lang="nl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
{head_links}
<title>{html.escape(titel)}</title>
<meta name="description" content="{html.escape(beschrijving)}">
<link rel="canonical" href="{canoniek}">
<meta property="og:title" content="{html.escape(titel)}">
<meta property="og:description" content="{html.escape(beschrijving)}">
<meta property="og:url" content="{canoniek}">
<meta property="og:site_name" content="Raakpunt">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="icon" href="../favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="../apple-touch-icon.png">
{extra_head}<style>{stijl}{EXTRA_CSS}</style>
<link rel="stylesheet" href="../basis.css">
</head>
<body>
<!-- Gegenereerd door tools/artikelen.py; wijzig de bron in content/artikelen. -->
{kop}

{inhoud}

{voet}
{nav_script}
<!-- Bezoekers tellen zonder cookies of persoonsgegevens (GoatCounter) -->
<script data-goatcounter="https://raakpunt.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
<script src="../whatsapp-knop.js" defer></script>
</body>
</html>
"""


CTA = """<section class="cta-band">
  <div class="wrap">
    <h2>Een eerste gesprek is vrijblijvend</h2>
    <p>Nieuwsgierig of er een match is? Stuur een bericht of mail direct, ik reageer binnen één werkdag.</p>
    <div class="ctas">
      <a class="btn btn-primary" href="../index.html#contact">Neem contact op</a>
    </div>
  </div>
</section>"""


def kaart(art, prefix):
    kleur = RUBRIEKEN[art["rubriek"]]
    return (f'<a class="art-card {kleur}" href="{prefix}{art["slug"]}.html" data-rubriek="{html.escape(art["rubriek"])}">'
            f'<span class="tag">{html.escape(art["rubriek"])}</span>'
            f'<h3>{html.escape(art["titel"])}</h3>'
            f'<p>{html.escape(intro(art))}</p>'
            f'<span class="lees">Lees verder →</span></a>')


# ---------------------------------------------------------------- pagina's bouwen

def bouw_artikel(art, arts):
    idx = arts.index(art)
    nieuwer = arts[idx - 1] if idx > 0 else None
    ouder = arts[idx + 1] if idx + 1 < len(arts) else None
    alinea = []
    for regel in art["regels"]:
        beeld = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", regel)
        if regel.replace(" ", "") in ("···", "..."):
            alinea.append("<hr>")
        elif beeld:
            alinea.append(f'<figure class="art-fig"><img src="{html.escape(beeld.group(2))}" alt="{html.escape(beeld.group(1))}" loading="lazy" width="1080" height="1350"></figure>')
        else:
            alinea.append(f"<p>{inline(regel)}</p>")
    reeks = ""
    if art.get("reeks"):
        leden = sorted([a for a in arts if a.get("reeks") == art["reeks"]], key=lambda a: a["datum"])
        items = "".join(
            f'<li class="nu">{html.escape(a["titel"])}</li>' if a is art
            else f'<li><a href="{a["slug"]}.html">{html.escape(a["titel"])}</a></li>'
            for a in leden)
        reeks = (f'<aside class="art-reeks"><div class="eyebrow">{html.escape(REEKSEN.get(art["reeks"], "Reeks"))}</div>'
                 f'<ol>{items}</ol></aside>')
    verder = ""
    if art["rubriek"] in VERDER:
        items = "".join(f'<li><a href="../{u}">{html.escape(t)}</a></li>' for u, t in VERDER[art["rubriek"]])
        verder = f'<aside class="art-reeks"><div class="eyebrow">Meer over dit onderwerp</div><ul>{items}</ul></aside>'
    nav = '<nav class="art-nav" aria-label="Meer artikelen">'
    nav += (f'<div><span>Nieuwer</span><a href="{nieuwer["slug"]}.html">{html.escape(nieuwer["titel"])}</a></div>'
            if nieuwer else '<div></div>')
    nav += (f'<div><span>Ouder</span><a href="{ouder["slug"]}.html">{html.escape(ouder["titel"])}</a></div>'
            if ouder else '<div></div>')
    nav += '<div><span>Overzicht</span><a href="./">Alle artikelen</a></div></nav>'
    linkedin = f"https://www.linkedin.com/feed/update/urn:li:activity:{art['linkedin']}/"
    lang = " long" if len(art["titel"]) > 70 else ""
    inhoud = f"""<section class="art-hero{lang}">
  <div class="wrap">
    <div class="art-label k-{RUBRIEKEN.get(art["rubriek"], "sage")}">{html.escape(art["rubriek"])}</div>
    <h1>{html.escape(art["titel"])}</h1>
    <p class="art-meta">{datum_nl(art["datum"])}, eerder verschenen op <a href="{linkedin}" target="_blank" rel="noopener">LinkedIn</a></p>
  </div>
</section>

<section class="light-section art-body">
  <div class="wrap">
    <article>
      {chr(10).join("      " + a for a in alinea).lstrip()}
    </article>
    {reeks}
    {verder}
    {nav}
  </div>
</section>

{CTA}"""
    canoniek = f"{DOMEIN}/artikelen/{art['slug']}.html"
    ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": art["titel"],
        "datePublished": art["datum"],
        "inLanguage": "nl",
        "url": canoniek,
        "author": {"@type": "Person", "name": "Daan Kamerbeek", "url": f"{DOMEIN}/"},
        "publisher": {"@type": "Organization", "name": "Raakpunt", "url": f"{DOMEIN}/"},
    }
    if art["beelden"]:
        ld["image"] = f"{DOMEIN}/artikelen/{art['beelden'][0]}"
    extra = (f'<meta property="og:type" content="article">\n'
             + (f'<meta property="og:image" content="{DOMEIN}/artikelen/{art["beelden"][0]}">\n' if art["beelden"]
                else f'<meta property="og:image" content="{DOMEIN}/og-raakpunt.jpg">\n')
             + f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n')
    return pagina(f"{art['titel']} | Raakpunt", intro(art, 155), canoniek, inhoud, extra)


def bouw_overzicht(arts):
    knoppen = '<button type="button" data-filter="" aria-pressed="true">Alles</button>' + "".join(
        f'<button type="button" data-filter="{html.escape(r)}" aria-pressed="false">{html.escape(r)}</button>'
        for r in RUBRIEKEN if any(a["rubriek"] == r for a in arts))
    kaarten = "\n".join(kaart(a, "") for a in arts)
    inhoud = f"""<section class="art-hero">
  <div class="wrap">
    <h1>Artikelen</h1>
    <p class="lead">Wat ik zie en leer in mijn werk als vertrouwenspersoon en tenderschrijver, en over de weg naar Raakpunt. Eerder verschenen op LinkedIn.</p>
  </div>
</section>

<section class="light-section">
  <div class="wrap">
    <div class="art-filter" role="group" aria-label="Filter op onderwerp">{knoppen}</div>
    <div class="art-cards" id="art-cards">
{kaarten}
    </div>
  </div>
</section>

{CTA}

<script>
(function(){{
  var knoppen=document.querySelectorAll('.art-filter button'), kaarten=document.querySelectorAll('.art-card');
  knoppen.forEach(function(k){{k.addEventListener('click',function(){{
    var f=k.getAttribute('data-filter');
    knoppen.forEach(function(x){{x.setAttribute('aria-pressed',x===k?'true':'false');}});
    kaarten.forEach(function(c){{c.hidden=!!f && c.getAttribute('data-rubriek')!==f;}});
  }});}});
}})();
</script>"""
    beschrijving = "Artikelen van Daan Kamerbeek (Raakpunt) over vertrouwenswerk, sociale veiligheid, tenderschrijven en de weg naar een eigen bedrijf."
    extra = f'<meta property="og:type" content="website">\n<meta property="og:image" content="{DOMEIN}/og-raakpunt.jpg">\n'
    return pagina("Artikelen | Raakpunt", beschrijving, f"{DOMEIN}/artikelen/", inhoud, extra)


def bouw_homepageblok(arts):
    kaarten = "\n".join("      " + kaart(a, "artikelen/") for a in arts[:3])
    return f"""<!-- ARTIKELEN:START -->
<section class="light-section" id="artikelen">
  <div class="wrap">
    <div class="section-head">
      <h2>Wat ik zie en leer in mijn werk</h2>
    </div>
    <div class="art-cards">
{kaarten}
    </div>
    <div class="art-more"><a class="btn btn-dark" href="artikelen/">Alle artikelen</a></div>
  </div>
</section>
<!-- ARTIKELEN:END -->"""


VASTE_PAGINAS = ["", "dienst-organisatieadvies.html", "dienst-vertrouwenspersoon.html",
                 "dienst-coaching-en-training.html", "kennisbank-vertrouwenswerk.html",
                 "wat-doet-een-extern-vertrouwenspersoon.html",
                 "winnende-tendertekst-schrijven.html", "kennisbank-aanbestedingsrecht.html",
                 "moet-ik-inschrijven.html", "kansrapport.html", "vertrouwenspersonen-en-aanbestedingen.html", "vertrouwenspersoon-verplicht.html",
                 "kennis.html", "artikelen/"]


def bouw_sitemap(arts):
    regels = ['<?xml version="1.0" encoding="UTF-8"?>',
              '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for pad in VASTE_PAGINAS:
        regels.append(f"  <url><loc>{DOMEIN}/{pad}</loc></url>")
    for a in arts:
        regels.append(f"  <url><loc>{DOMEIN}/artikelen/{a['slug']}.html</loc><lastmod>{a['datum']}</lastmod></url>")
    regels.append("</urlset>")
    return "\n".join(regels) + "\n"


def main():
    arts = lees_artikelen()
    slugs = [a["slug"] for a in arts]
    if len(slugs) != len(set(slugs)):
        raise SystemExit("Dubbele slug")
    doel = os.path.join(SITE, "artikelen")
    os.makedirs(doel, exist_ok=True)
    for pad in glob.glob(os.path.join(doel, "*.html")):
        os.remove(pad)
    for a in arts:
        open(os.path.join(doel, f"{a['slug']}.html"), "w", encoding="utf-8").write(bouw_artikel(a, arts))
    open(os.path.join(doel, "index.html"), "w", encoding="utf-8").write(bouw_overzicht(arts))

    idx_pad = os.path.join(SITE, "index.html")
    s = open(idx_pad, encoding="utf-8").read()
    blok = re.compile(r"<!-- ARTIKELEN:START -->.*?<!-- ARTIKELEN:END -->", re.S)
    if not blok.search(s):
        raise SystemExit("ARTIKELEN-markeringen ontbreken in site/index.html")
    s = blok.sub(lambda m: bouw_homepageblok(arts), s)
    if "/* ---------- ARTIKELEN ---------- */" not in s:
        s = s.replace("</style>", EXTRA_CSS + "</style>", 1)
    else:
        s = re.sub(r"\n  /\* ---------- ARTIKELEN ---------- \*/.*?(?=</style>)", EXTRA_CSS, s, count=1, flags=re.S)
    open(idx_pad, "w", encoding="utf-8").write(s)
    open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8").write(bouw_sitemap(arts))
    print(f"{len(arts)} artikelen gebouwd, sitemap bijgewerkt")


if __name__ == "__main__":
    main()
