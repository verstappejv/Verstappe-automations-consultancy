"""Verbeterpunten: korte adviezen die elke week opnieuw uit de metingen volgen.

Elk punt heeft een bevinding met cijfers (Afgeleid uit de metingen), waarop het invloed heeft,
een concrete aanpak (advies, dus een Aanname), een prioriteit en de inspanning.
Een punt verschijnt alleen als de cijfers het laten zien; zonder gegevens geen advies.
Tekst van buiten (zoekwoorden, namen, sites) gaat altijd door E(): nooit als code op de pagina.
"""

import datetime as dt
import html
from collections import Counter

PRIORITEIT = {'Hoog': 0, 'Middel': 1, 'Laag': 2}
INSPANNING = {'Klein': 0, 'Middel': 1, 'Groot': 2}
GEZIEN, AFGELEID = '<span class="z g">Gezien</span>', '<span class="z a">Afgeleid</span>'
AANNAME = '<span class="z s">Aanname</span>'


def E(tekst):  # noqa: N802  zelfde naam als in de paginabouwer
    return html.escape(str(tekst), quote=True)


def heel(n):
    return f'{int(n):,}'.replace(',', '.')


def plek(p):
    return f'{p:.1f}'.replace('.', ',')


def procent(x):
    return f'{x * 100:.0f}%'


def aantal(n, enkel, meer):
    return f'{n} {enkel if n == 1 else meer}'


def punt(titel, bevinding, invloed, aanpak, prioriteit, inspanning):
    return {
        'titel': titel,
        'bevinding': bevinding,
        'invloed': invloed,
        'aanpak': aanpak,
        'prioriteit': prioriteit,
        'inspanning': inspanning,
    }


def opsomming(namen):
    namen = [f'"{E(n)}"' for n in namen]
    return namen[0] if len(namen) == 1 else ', '.join(namen[:-1]) + ' en ' + namen[-1]


# ---------- de regels ----------
def net_niet_bovenaan(g):
    kansen = sorted(
        (z for z in g.get('zoekwoorden', []) if z['positie'] and 4 <= z['positie'] <= 20 and z['vertoningen'] >= 10),
        key=lambda z: -z['vertoningen'],
    )
    if not kansen:
        return None
    vert, kliks, top = sum(z['vertoningen'] for z in kansen), sum(z['kliks'] for z in kansen), kansen[0]
    return punt(
        "Pagina's die net niet bovenaan staan naar de top 3",
        f'{aantal(len(kansen), "zoekwoord staat", "zoekwoorden staan")} in Google op plek 4 tot 20: '
        f'samen {heel(vert)} vertoningen en '
        f'{heel(kliks)} kliks in 28 dagen. Grootste: "{E(top["naam"])}" op plek {plek(top["positie"])} '
        f'met {heel(top["vertoningen"])} vertoningen.',
        ['Websitebezoek', 'Aanvragen'],
        [
            'Zoek in Search Console (Prestaties, filter op het zoekwoord) welke pagina verschijnt op '
            f'"{E(top["naam"])}".',
            'Zet het zoekwoord letterlijk in de paginatitel, de hoofdkop en de eerste alinea.',
            'Beantwoord op die pagina concreet: voor wie, wat levert het op, hoe lang duurt het en wat kost het.',
            "Link vanaf de homepage en verwante pagina's naar deze pagina.",
            'Controleer na 4 tot 6 weken de positie op het tabblad Eigen site.',
        ],
        'Hoog' if vert >= 200 else 'Middel',
        'Klein',
    )


def weinig_kliks_bovenaan(g):
    zwak = sorted(
        (
            z
            for z in g.get('zoekwoorden', [])
            if z['positie'] and z['positie'] <= 3 and z['vertoningen'] >= 30 and z['kliks'] / z['vertoningen'] < 0.05
        ),
        key=lambda z: -z['vertoningen'],
    )
    if not zwak:
        return None
    top = zwak[0]
    return punt(
        'Zoekresultaat aantrekkelijker maken',
        f'{aantal(len(zwak), "zoekwoord staat", "zoekwoorden staan")} in de top 3, '
        'maar minder dan 5% van de zoekers klikt. Grootste: '
        f'"{E(top["naam"])}": {heel(top["vertoningen"])} vertoningen, {heel(top["kliks"])} kliks.',
        ['Websitebezoek'],
        [
            'Herschrijf de paginatitel (hoogstens 60 tekens): zoekwoord vooraan, daarna het voordeel voor de klant.',
            'Schrijf de beschrijving onder de titel in Google (de "meta description") met iets concreets: '
            'duur, resultaat, startdatum of prijs.',
            'Controleer of de pagina op de telefoon snel en goed leesbaar is.',
        ],
        'Middel',
        'Klein',
    )


def afhankelijk_van_naam(g):
    merk = {z['naam']: z for z in g.get('merk') or []}
    met, zonder = merk.get('BRANDED'), merk.get('NON_BRANDED')
    if not met or not zonder or met['kliks'] + zonder['kliks'] < 20:
        return None
    aandeel = met['kliks'] / (met['kliks'] + zonder['kliks'])
    if aandeel < 0.5:
        return None
    return punt(
        'Meer nieuwe klanten via onderwerpen in plaats van de naam',
        f'{procent(aandeel)} van de kliks uit Google komt van mensen die al op de naam TPI of Torpstra zoeken. '
        'Wie TPI nog niet kent, vindt de site weinig.',
        ['Nieuwe klanten', 'Naamsbekendheid'],
        [
            'Maak per kerndienst één heldere pagina met de woorden die klanten zelf gebruiken (zie Zoektrends).',
            'Publiceer elke maand één artikel over een veel gezocht onderwerp en link naar de dienstpagina.',
            "Verwijs vanuit LinkedIn-berichten naar die pagina's in plaats van naar de homepage.",
        ],
        'Hoog' if aandeel >= 0.7 else 'Middel',
        'Middel',
    )


def onderwerpen_zonder_tpi(g, trends):
    zoek = g.get('zoekwoorden', [])
    gat = []
    for term, t in sorted(trends.get('termen', {}).items(), key=lambda p: -p[1].get('score', 0)):
        if t.get('verschil') is None or t['score'] < 0.5 or t.get('trend') == 'dalend':
            continue
        woorden = set(term.lower().split())
        if not any(woorden <= set(z['naam'].lower().split()) for z in zoek):
            gat.append((term, t['score']))
    if not gat:
        return None
    voorbeelden = ', '.join(f'"{E(n)}" (score {plek(s)})' for n, s in gat[:3])
    return punt(
        'Inhoud maken voor gezochte onderwerpen waar TPI ontbreekt',
        f'{aantal(len(gat), "goed gezochte term", "goed gezochte termen")} uit Zoektrends '
        f'{"levert" if len(gat) == 1 else "leveren"} torpstra.nl geen enkele vertoning op, '
        f'bijvoorbeeld {voorbeelden}.',
        ['Vindbaarheid', 'Nieuwe klanten'],
        [
            'Kies alleen termen die bij het aanbod passen; lees de "Let op" bij Zoektrends.',
            'Maak per gekozen term een pagina of artikel met de term in de titel en de tussenkoppen.',
            'Bestaat er al een passende pagina, voeg de term daar dan toe in plaats van een nieuwe te maken.',
        ],
        'Middel',
        'Middel',
    )


def stijgende_vraag(trends, vers):
    stijgers = sorted(
        (
            (n, t)
            for n, t in trends.get('termen', {}).items()
            if t.get('trend') == 'stijgend' and t.get('score', 0) >= 0.3 and t.get('gemeten', '') > vers
        ),
        key=lambda p: -p[1]['verschil'],
    )
    if not stijgers:
        return None
    voorbeelden = ', '.join(f'"{E(n)}" ({t["verschil"]:+d}%)' for n, t in stijgers[:3])
    return punt(
        'Inspelen op stijgende vraag',
        f'{aantal(len(stijgers), "zoekterm stijgt", "zoektermen stijgen")} sterk in de laatste 4 weken, '
        f'bijvoorbeeld {voorbeelden}.',
        ['Aanbod', 'Marketing'],
        [
            'Bespreek of TPI hier een training of workshop voor heeft of snel kan maken.',
            'Plaats binnen 2 weken een LinkedIn-bericht of artikel over het onderwerp.',
            'Kijk over 4 weken op Zoektrends of de stijging doorzet voordat er groot in geïnvesteerd wordt.',
        ],
        'Middel',
        'Klein',
    )


def ai_zichtbaarheid(ai):
    open_vragen = [v for v in ai.get('vragen', {}).values() if v['soort'] == 'open']
    if not open_vragen:
        return None
    eigen = set(ai.get('eigen', []))
    genoemd = sum(bool(eigen & set(v['genoemd'])) for v in open_vragen)
    if genoemd >= len(open_vragen) / 2:
        return None
    anderen = Counter(n for v in open_vragen for n in v['genoemd'] if n not in eigen).most_common(2)
    bronnen = Counter(d for v in open_vragen for d in v['bronnen']).most_common(3)
    concurrent = ' Het vaakst genoemd: ' + ', '.join(f'{E(n)} ({x} keer)' for n, x in anderen) + '.' if anderen else ''
    sites = ', '.join(E(d) for d, _ in bronnen)
    return punt(
        'Vaker genoemd worden in AI-antwoorden',
        f'TPI wordt genoemd in {genoemd} van de {len(open_vragen)} vaste testvragen aan de AI van Google.{concurrent}',
        ['AI-zichtbaarheid', 'Naamsbekendheid'],
        [
            'Zet per dienst feitelijk op de site: wat, voor wie, waar, hoe lang, prijs en resultaat. '
            'AI-antwoorden bestaan uit zulke feiten.',
            f'Zorg dat TPI vermeld staat op de sites die de AI het vaakst als bron gebruikt: {sites}.'
            if sites
            else 'Zorg dat TPI vermeld staat op vergelijkingssites en in branchelijsten.',
            'Vraag tevreden klanten om een Google-review waarin de dienst bij naam genoemd wordt.',
        ],
        'Hoog' if genoemd == 0 else 'Middel',
        'Middel',
    )


def google_ai(g):
    ai = g.get('ai')
    if not ai:
        return None
    vert, kliks = ai['totaal']['vertoningen'], ai['totaal']['kliks']
    if vert == 0:
        bevinding = 'torpstra.nl verscheen de laatste 28 dagen niet in de AI-functies van Google Zoeken.'
    elif vert >= 100 and kliks / vert < 0.01:
        bevinding = (
            f'torpstra.nl verscheen {heel(vert)} keer in de AI-functies van Google Zoeken, '
            f'maar dat leverde {heel(kliks)} kliks op.'
        )
    else:
        return None
    return punt(
        'Zichtbaar worden in de AI-functies van Google',
        bevinding,
        ['AI-zichtbaarheid', 'Websitebezoek'],
        [
            'Begin elke dienstpagina met een kort, direct antwoord op de vraag van de klant (2 tot 3 zinnen).',
            'Voeg een blok met veelgestelde vragen toe, met concrete antwoorden en cijfers.',
            'Geef de pagina een duidelijke reden om door te klikken: een checklist, prijsoverzicht of startdata.',
        ],
        'Middel',
        'Middel',
    )


def telefoon(g):
    soort = {z['naam'].upper(): z for z in g.get('apparaten') or []}
    tel, pc = soort.get('MOBILE'), soort.get('DESKTOP')
    if not tel or not pc or not tel['positie'] or not pc['positie'] or tel['vertoningen'] < 50:
        return None
    if tel['positie'] - pc['positie'] < 3:
        return None
    return punt(
        'Telefoonversie van de site verbeteren',
        f'Op de telefoon staat torpstra.nl gemiddeld op plek {plek(tel["positie"])}, op de computer op plek '
        f'{plek(pc["positie"])}.',
        ['Vindbaarheid', 'Websitebezoek'],
        [
            "Test de belangrijkste pagina's met PageSpeed Insights (gratis, pagespeed.web.dev).",
            'Los eerst de rode punten op: trage afbeeldingen, te kleine knoppen, tekst die buiten beeld valt.',
        ],
        'Laag',
        'Middel',
    )


def bing(b, g):
    if not b:
        return None
    vert = b['totaal']['vertoningen']
    weinig = vert < 100 or (g and g['totaal']['vertoningen'] and vert < 0.05 * g['totaal']['vertoningen'])
    if not weinig:
        return None
    return punt(
        'Beter vindbaar in Bing en Copilot',
        f'In Bing verscheen torpstra.nl {heel(vert)} keer in 28 dagen, op {heel(len(b.get("zoekwoorden", [])))} '
        'verschillende zoekwoorden. Copilot van Microsoft zoekt via Bing.',
        ['Vindbaarheid', 'AI-zichtbaarheid'],
        [
            'Laat de beheerder van torpstra.nl de sitemap indienen in Bing Webmaster Tools (Sitemaps).',
            "Zet IndexNow aan (gratis, vaak een plug-in van de website), zodat Bing nieuwe pagina's direct ziet.",
            'Los de punten op uit het SEO-rapport in Bing Webmaster Tools.',
        ],
        'Laag',
        'Klein',
    )


def prijzen_concurrenten(conc, vandaag):
    grens = (dt.date.fromisoformat(vandaag) - dt.timedelta(days=56)).isoformat()
    recent = [w for w in conc.get('wijzigingen', []) if w['datum'] > grens and w['soort'] == 'prijswijziging']
    if not recent:
        return None
    bureaus = len({w['naam'] for w in recent})
    return punt(
        'Prijsstelling toetsen aan de markt',
        f'{aantal(len(recent), "prijswijziging", "prijswijzigingen")} bij '
        f'{aantal(bureaus, "concurrent", "concurrenten")} in de laatste 8 weken.',
        ['Prijsstelling', 'Marge'],
        [
            'Vergelijk de prijzen van TPI met de gewijzigde prijzen op het tabblad Concurrenten.',
            'Bepaal of TPI zich onderscheidt op prijs of op resultaat, en maak dat zichtbaar op de site.',
        ],
        'Middel',
        'Klein',
    )


def bepaal(data, vandaag):
    eigen = data.get('eigen_site', {})
    g, b = eigen.get('google'), eigen.get('bing')
    trends = data.get('trends', {})
    vers = (dt.date.fromisoformat(vandaag) - dt.timedelta(days=14)).isoformat()
    punten = [
        net_niet_bovenaan(g) if g else None,
        weinig_kliks_bovenaan(g) if g else None,
        afhankelijk_van_naam(g) if g else None,
        onderwerpen_zonder_tpi(g, trends) if g else None,
        google_ai(g) if g else None,
        telefoon(g) if g else None,
        ai_zichtbaarheid(data.get('ai_antwoorden', {})),
        stijgende_vraag(trends, vers),
        prijzen_concurrenten(data.get('concurrenten', {}), vandaag),
        bing(b, g),
    ]
    return sorted((p for p in punten if p), key=lambda p: (PRIORITEIT[p['prioriteit']], INSPANNING[p['inspanning']]))


# ---------- weergave ----------
def bouw(data, vandaag):
    punten = bepaal(data, vandaag)
    if not punten:
        return '<p>Geen verbeterpunten: er zijn nog te weinig metingen om iets te adviseren.</p>'
    overzicht = ''.join(
        f'<tr><td>{i}</td><td><a href="#vp{i}">{E(p["titel"])}</a></td><td>{E(", ".join(p["invloed"]))}</td>'
        f'<td><span class="prio {p["prioriteit"].lower()}">{p["prioriteit"]}</span></td><td>{p["inspanning"]}</td></tr>'
        for i, p in enumerate(punten, 1)
    )
    kaarten = ''.join(
        f'<div class="vp" id="vp{i}"><h3>{i}. {E(p["titel"])}</h3>'
        f'<p class="vp-meta"><span class="prio {p["prioriteit"].lower()}">Prioriteit {p["prioriteit"].lower()}</span> '
        f'Inspanning: {p["inspanning"].lower()}</p>'
        f'<p><b>Bevinding</b> {AFGELEID}<br>{p["bevinding"]}</p>'
        f'<p><b>Invloed op:</b> {E(", ".join(p["invloed"]))}</p>'
        f'<p><b>Aanpak</b> {AANNAME}</p><ol>{"".join(f"<li>{stap}</li>" for stap in p["aanpak"])}</ol></div>'
        for i, p in enumerate(punten, 1)
    )
    return (
        '<div class="schuif" tabindex="0"><table class="smal"><tr><th scope="col">#</th>'
        '<th scope="col">Verbeterpunt</th><th scope="col">Invloed op</th><th scope="col">Prioriteit</th>'
        f'<th scope="col">Inspanning</th></tr>{overzicht}</table></div>{kaarten}'
    )
