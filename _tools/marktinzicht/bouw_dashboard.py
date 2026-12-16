"""Bouwt de beveiligde pagina TPI/marktinzicht/dashboard/index.html uit de versleutelde metingen.

Proefpagina met nepgegevens, zonder wachtwoord:  bouw_dashboard.py --proef proef.html
Teksten van andere websites gaan altijd door E(): zij mogen nooit als code op de pagina komen.
"""

import datetime as dt
import html
import os
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode

from gemeenschappelijk import DATA, lees_data, versleutel_pagina

PAGINA = DATA.parent / 'index.html'
SJABLOON = Path(__file__).resolve().parent / 'dashboard_sjabloon.html'
LEEG = '<p>Geen gegevens.</p>'
GEZIEN, AFGELEID = '<span class="z g">Gezien</span>', '<span class="z a">Afgeleid</span>'


def E(tekst):  # noqa: N802  zelfde naam als in de bestaande scripts
    return html.escape(str(tekst), quote=True)


def euro(centen):
    heel, rest = divmod(centen, 100)
    return f'€ {heel:,}'.replace(',', '.') + (f',{rest:02d}' if rest else '')


def getal(x):
    return f'{x:.2f}'.replace('.', ',')


def datum(iso):
    return '.'.join(reversed(iso.split('-'))).replace('.', '-') if iso else 'geen gegevens'


def link(url, tekst='bron'):
    if not url.startswith(('https://', 'http://')):
        return E(tekst)
    return f'<a href="{E(url)}" target="_blank" rel="noopener noreferrer">{E(tekst)}</a>'


def tabel(koppen, rijen):
    if not rijen:
        return LEEG
    kop = ''.join(f'<th scope="col">{k}</th>' for k in koppen)
    lijf = ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in rij) + '</tr>' for rij in rijen)
    return f'<div class="schuif" tabindex="0"><table><tr>{kop}</tr>{lijf}</table></div>'


# ---------- zoektrends ----------
def trendtekst(t):
    if t['verschil'] is None:
        return 'Te weinig gegevens voor een trend'
    pijl = {'stijgend': '▲', 'dalend': '▼', 'stabiel': '▬'}[t['trend']]
    return f'{pijl} {t["trend"].capitalize()} ({t["verschil"]:+d}%)'


def lijn(term, t):
    r = t['reeks']
    if len(r) < 2 or not any(r):
        return ''
    # Vaste schaal van 0 tot 100, zodat een klein verschil niet groot lijkt.
    punten = ' '.join(f'{"L" if i else "M"}{i / (len(r) - 1) * 100:.1f} {54 - x * 0.52:.1f}' for i, x in enumerate(r))
    return (
        f'<svg class="lijn" viewBox="0 0 100 56" preserveAspectRatio="none" role="img" tabindex="0" '
        f'aria-label="Verloop van {E(term)} per week, van {r[0]} naar {r[-1]} op een schaal van 100" '
        f'data-weken="{E(",".join(datum(w) for w in t["weken"]))}" data-waarden="{E(",".join(map(str, r)))}">'
        f'<path d="{punten}"/><line y1="0" y2="56" visibility="hidden"/></svg>'
    )


def bouw_overzicht(termen, opmerking):
    """De grootste termen en de sterkste stijgers over alle thema's heen."""
    meetbaar = [(n, t) for n, t in termen.items() if n in opmerking and t['verschil'] is not None]

    def rijen(lijst):
        return [
            [
                E(n),
                getal(t['score']),
                trendtekst(t),
                f'<span class="heel">{datum(t["gemeten"])}</span>',
                E(opmerking[n]),
            ]
            for n, t in lijst
        ]

    kop = ['Zoekterm', f'Score {AFGELEID}', f'Trend {AFGELEID}', 'Gemeten', 'Let op']
    grootste = sorted(meetbaar, key=lambda p: -p[1]['score'])[:15]
    stijgers = sorted((p for p in meetbaar if p[1]['trend'] == 'stijgend'), key=lambda p: -p[1]['verschil'])[:15]
    stijgend = tabel(kop, rijen(stijgers)) if stijgers else '<p>Geen stijgers gevonden.</p>'
    return f'<h3>Meest gezocht</h3>{tabel(kop, rijen(grootste))}<h3>Sterkste stijgers</h3>{stijgend}'


def bouw_verwant(deel):
    if not deel:
        return ''
    uit = []
    for term, v in deel.items():
        blokken = ''
        for kop, sleutel, kolom in (('Stijgt', 'stijgend', 'Stijging'), ('Vaakst gezocht', 'top', 'Score van 100')):
            rijen = [[E(x['term']), E(x['waarde'])] for x in v[sleutel]]
            blokken += f'<h4>{kop}</h4>{tabel(["Zoekopdracht", kolom], rijen)}'
        uit.append(
            f'<details><summary>{E(term)}</summary><p>Gemeten: {datum(v["gemeten"])} {GEZIEN}</p>{blokken}</details>'
        )
    return (
        '<h3>Wat zoeken mensen nog meer?</h3><p>Zoekopdrachten die Google zelf aan deze termen koppelt, '
        'over de laatste 3 maanden. Hier staan ook woorden die nog niet in de lijst zitten.</p>' + ''.join(uit)
    )


def bouw_trends(deel):
    uit = []
    for groep in deel.get('themas', []):
        kaarten, rijen, stil = [], [], []
        gevonden = [(t, deel['termen'].get(t['term'])) for t in groep['termen']]
        for t, m in sorted(gevonden, key=lambda p: -(p[1] or {'score': -1})['score']):
            naam = E(t['term'])
            if not m:
                rijen.append([naam, 'nog niet gemeten', '', '', E(t['opmerking'])])
                continue
            score = getal(m['score']) + (' (grof)' if m['grof'] else '')
            rijen.append([naam, score, trendtekst(m), datum(m['gemeten']), E(t['opmerking'])])
            if m['verschil'] is None:
                stil.append(naam)
                continue
            let_op = f'<p class="klein"><b>Let op:</b> {E(t["opmerking"])}</p>' if t['opmerking'] else ''
            kaarten.append(
                f'<div class="term"><h4>{naam}</h4><p><b>{trendtekst(m)}</b></p><p class="klein">Score {score}</p>'
                f'{lijn(t["term"], m)}<p class="uitlezing">{datum(m["weken"][0])} tot {datum(m["weken"][-1])}</p>'
                f'{let_op}</div>'
            )
        uit.append(
            f'<details><summary>{E(groep["thema"])}: {len(kaarten)} van {len(gevonden)} termen meetbaar</summary>'
        )
        uit.append(f'<div class="rooster">{"".join(kaarten)}</div>' if kaarten else '')
        if stil:
            uit.append(f'<p>Te weinig gezocht voor een trend: {", ".join(stil)}.</p>')
        kop = ['Zoekterm', f'Score {AFGELEID}', f'Trend {AFGELEID}', 'Gemeten', 'Let op']
        uit.append(f'<details><summary>Alle cijfers in een tabel</summary>{tabel(kop, rijen)}</details></details>')
    if not uit:
        return LEEG
    uitleg = '<p class="klein">"Grof" betekent: door afronding bij Google is deze score minder nauwkeurig.</p>'
    opmerking = {t['term']: t['opmerking'] for g in deel['themas'] for t in g['termen']}
    gemeten = sum(n in deel['termen'] for n in opmerking)
    stand = (
        f'<p>{gemeten} van {len(opmerking)} zoektermen gemeten. De termen wisselen per week; '
        'elke meting bevat een heel jaar.</p>'
    )
    return (
        stand
        + uitleg
        + bouw_overzicht(deel['termen'], opmerking)
        + bouw_verwant(deel.get('verwant', {}))
        + "<h3>Alle thema's</h3>"
        + ''.join(uit)
    )


# ---------- concurrenten ----------
def wijziging_tekst(w):
    oud, nieuw = (', '.join(euro(c) for c in w.get(k, [])) for k in ('oud', 'nieuw'))
    bedrag = (
        f' ({oud or "geen"} → {nieuw or "geen"})' if oud and nieuw else f' ({oud or nieuw})' if oud or nieuw else ''
    )
    product = f': {w["product"]}' if w.get('product') else ''
    return f'{w["soort"].capitalize()}{product}{bedrag}'


def recente_wijzigingen(deel, vandaag, dagen):
    grens = (dt.date.fromisoformat(vandaag) - dt.timedelta(days=dagen)).isoformat()
    return sorted(
        (w for w in deel.get('wijzigingen', []) if w['datum'] > grens), key=lambda w: w['datum'], reverse=True
    )


def bouw_wijzigingen(deel, vandaag):
    if not deel.get('paginas'):
        return LEEG
    rijen = [
        [datum(w['datum']), E(w['naam']), E(wijziging_tekst(w)), f'{link(w["url"])} {GEZIEN}']
        for w in recente_wijzigingen(deel, vandaag, 56)
    ]
    return (
        tabel(['Datum', 'Bureau', 'Wat is er veranderd', 'Bron'], rijen)
        if rijen
        else '<p>Geen wijzigingen gevonden.</p>'
    )


def bouw_prijzen(deel):
    bureaus = {}
    for url, p in deel.get('paginas', {}).items():
        bureaus.setdefault(p['naam'], []).append((url, p))
    uit = []
    for naam in sorted(bureaus, key=str.lower):
        rijen, gezien, problemen = [], set(), []
        for url, p in bureaus[naam]:
            if p['status'] != 'ok':
                problemen.append(f'<li>{link(url, "pagina")}: {E(p["status"])}</li>')
            for b in p.get('bedragen', []):
                sleutel = (b['product'], b['centen'])
                if b['soort'] != 'prijs' or sleutel in gezien:
                    continue
                gezien.add(sleutel)
                prijs = ('vanaf ' if b['vanaf'] else '') + euro(b['centen'])
                rijen.append(
                    [f'<b>{prijs}</b>', E(b['product']), E(b['duur'] or 'niet gevonden'), E(b['btw'])]
                    + [E(b['context']), f'{link(url)} {datum(p["gemeten"])} {GEZIEN}']
                )
        aantal = f'{len(rijen)} {"bedrag" if len(rijen) == 1 else "bedragen"}' if rijen else 'geen prijs gevonden'
        fouten = f'<p><b>Niet gelukt bij de laatste poging:</b></p><ul>{"".join(problemen)}</ul>' if problemen else ''
        kop = ['Prijs', 'Onderdeel', 'Duur', 'Btw', 'Tekst bij de bron', 'Bron']
        uit.append(f'<details><summary>{E(naam)}: {aantal}</summary>{fouten}{tabel(kop, rijen)}</details>')
    return ''.join(uit) or LEEG


# ---------- AI-antwoorden ----------
def ai_stand(deel):
    """Per meting (datum, in hoeveel open vragen TPI genoemd is, aantal open vragen), oudste eerst."""
    eigen = set(deel.get('eigen', []))
    return [
        (d, sum(bool(eigen & set(namen)) for namen in vragen.values()), len(vragen))
        for d, vragen in sorted(deel.get('historie', {}).items())
    ]


def opsomming(namen):
    return ', '.join(E(n) for n in namen) or 'geen'


def bouw_ai(deel):
    vragen = list(deel.get('vragen', {}).values())
    if not vragen:
        return LEEG
    open_vragen = [v for v in vragen if v['soort'] == 'open']
    genoemd = Counter(n for v in open_vragen for n in v['genoemd'])
    als_bron = Counter(n for v in open_vragen for n in v['alleen_bron'])
    sites = Counter(d for v in open_vragen for d in v['bronnen'])
    eigen = deel.get('eigen', [])
    namen = eigen + sorted((set(genoemd) | set(als_bron)) - set(eigen), key=lambda n: (-genoemd[n], -als_bron[n], n))
    blokken = []
    for v in vragen:
        zelf = 'https://www.google.com/search?' + urlencode({'udm': 50, 'hl': 'nl', 'gl': 'nl', 'q': v['vraag']})
        blokken.append(
            f'<details><summary>{E(v["vraag"])}</summary>'
            f'<p><b>Genoemd:</b> {opsomming(v["genoemd"])}<br><b>Alleen als bron:</b> {opsomming(v["alleen_bron"])}<br>'
            f'<b>Gebruikte sites:</b> {opsomming(v["bronnen"])}</p><p class="antwoord">{E(v["antwoord"])}</p>'
            f'<p>Gemeten: {datum(v["gemeten"])}. {link(zelf, "Vraag zelf stellen")} {GEZIEN}</p></details>'
        )
    stand = [[datum(d), f'{x} van {n}'] for d, x, n in reversed(ai_stand(deel)[-12:])]
    return (
        f'<h3>TPI genoemd, per meting {AFGELEID}</h3>{tabel(["Datum", "Open vragen waarin TPI genoemd wordt"], stand)}'
        f'<h3>Bureaus in de {len(open_vragen)} open vragen {AFGELEID}</h3>'
        + tabel(['Bureau', 'Genoemd in de tekst', 'Alleen als bron'], [[E(n), genoemd[n], als_bron[n]] for n in namen])
        + f'<h3>Sites waar de AI zich op baseert {AFGELEID}</h3>'
        + tabel(['Site', 'Aantal vragen'], [[E(d), n] for d, n in sites.most_common(20)])
        + '<h3>Alle vragen en antwoorden</h3>'
        + ''.join(blokken)
    )


def ai_nieuws(deel, vers):
    """Alleen nieuws bij de eerste meting of als TPI vaker of minder vaak genoemd wordt."""
    stand = ai_stand(deel)
    if not stand or stand[-1][0] <= vers or (len(stand) > 1 and stand[-1][1] == stand[-2][1]):
        return []
    eerder = f' (vorige meting: {stand[-2][1]} van {stand[-2][2]})' if len(stand) > 1 else ' (eerste meting)'
    tekst = f'TPI genoemd in {stand[-1][1]} van {stand[-1][2]} antwoorden{eerder}'
    return [f'<li><b>AI van Google</b>: {tekst} {AFGELEID}</li>']


# ---------- samenvatting en geheel ----------
def bouw_samenvatting(data, vandaag):
    """Hoogstens 5 punten: eerst prijzen, dan AI, dan de sterkste trends, dan ander aanbod."""
    wijzigingen = recente_wijzigingen(data.get('concurrenten', {}), vandaag, 7)
    trends = data.get('trends', {})
    vers = (dt.date.fromisoformat(vandaag) - dt.timedelta(days=7)).isoformat()
    opmerking = {t['term']: t['opmerking'] for g in trends.get('themas', []) for t in g['termen']}
    stijgers = sorted(
        (
            (n, t)
            for n, t in trends.get('termen', {}).items()
            if t['trend'] in ('stijgend', 'dalend') and t['gemeten'] > vers
        ),
        key=lambda p: -abs(p[1]['verschil']),
    )

    def punt(w):
        return f'<li><b>{E(w["naam"])}</b>: {E(wijziging_tekst(w))} {link(w["url"])} {GEZIEN}</li>'

    prijs = [punt(w) for w in wijzigingen if w['soort'] == 'prijswijziging'][:3]
    zoek = [
        f'<li>Zoekterm <b>{E(n)}</b>: {trendtekst(t)} {AFGELEID}'
        + (f'<br>Let op: {E(opmerking[n])}' if opmerking.get(n) else '')
        + '</li>'
        for n, t in stijgers[:2]
    ]
    overig = [punt(w) for w in wijzigingen if w['soort'] != 'prijswijziging']
    ai = ai_nieuws(data.get('ai_antwoorden', {}), vers)
    punten = (prijs + ai + zoek + overig)[:5]
    if punten:
        return f'<ul>{"".join(punten)}</ul>'
    if not data.get('bronnen'):
        return LEEG
    return '<p>Geen opvallende veranderingen. Na de eerste meting valt er nog niets te vergelijken.</p>'


def bouw_pagina(data, vandaag, proef=False):
    trends, conc = data.get('trends', {}), data.get('concurrenten', {})
    gemeten = [p['gemeten'] for p in conc.get('paginas', {}).values() if p.get('gemeten')]
    waarden = {
        'vandaag': datum(vandaag),
        'proef': '<div class="let"><b>Proefpagina:</b> alle gegevens zijn verzonnen.</div>' if proef else '',
        'samenvatting': bouw_samenvatting(data, vandaag),
        'anker': E(trends.get('anker', 'lean six sigma')),
        'trends_datum': datum(trends.get('laatst')),
        'trends': bouw_trends(trends),
        'ai_datum': datum(data.get('ai_antwoorden', {}).get('laatst')),
        'ai': bouw_ai(data.get('ai_antwoorden', {})),
        'concurrenten_datum': datum(max(gemeten, default=None)),
        'wijzigingen': bouw_wijzigingen(conc, vandaag),
        'prijzen': bouw_prijzen(conc),
        'status': tabel(
            ['Bron', 'Laatste poging', 'Uitkomst'],
            [[E(n), datum(b['datum']), E(b['status'])] for n, b in sorted(data.get('bronnen', {}).items())],
        ),
    }
    # In één keer invullen: een marker in tekst van een andere site wordt zo nooit vervangen.
    return re.sub(r'\[\[(\w+)\]\]', lambda m: waarden[m[1]], SJABLOON.read_text(encoding='utf-8'))


def nepdata(vandaag):
    begin = dt.date.fromisoformat(vandaag) - dt.timedelta(days=52 * 7)
    weken = [(begin + dt.timedelta(days=7 * i)).isoformat() for i in range(51)]

    def term(score, trend, verschil, reeks, grof=False):
        meting = {'gemeten': vandaag, 'score': score, 'grof': grof, 'trend': trend, 'verschil': verschil}
        return {**meting, 'reeks': reeks, 'weken': weken}

    def bedrag(product, centen, **extra):
        basis = {
            'product': product,
            'centen': centen,
            'vanaf': False,
            'btw': 'excl.',
            'duur': '1 dag',
            'soort': 'prijs',
        }
        return {**basis, 'context': f'{euro(centen)} excl. btw', **extra}

    def ai_vraag(vraag, genoemd, alleen_bron):
        basis = {'soort': 'open', 'vraag': vraag, 'gemeten': vandaag, 'genoemd': genoemd, 'alleen_bron': alleen_bron}
        return {**basis, 'bronnen': ['bureau-verzonnen.example'], 'antwoord': 'Verzonnen antwoord.\nTweede regel.'}

    url = 'https://bureau-verzonnen.example/trainingen'
    basis = {'datum': vandaag, 'naam': 'Bureau Verzonnen', 'url': url, 'label': 'Gezien'}
    termen = [('proef populair', ''), ('proef dalend', 'Wordt ook door programmeurs gezocht.'), ('proef stil', '')]
    return {
        'trends': {
            'laatst': vandaag,
            'anker': 'proefanker',
            'termen': {
                'proef populair': term(2.4, 'stijgend', 42, [20 + i // 2 + (i % 5) * 3 for i in range(51)], True),
                'proef dalend': term(0.8, 'dalend', -31, [70 - i + (i % 4) * 4 for i in range(51)]),
                'proef stil': term(0.0, 'te weinig gegevens', None, [0] * 51),
            },
            'verwant': {
                'proef populair': {
                    'gemeten': vandaag,
                    'stijgend': [{'term': 'proef verwant', 'waarde': '+250%'}],
                    'top': [{'term': 'proef vaak', 'waarde': '100'}],
                }
            },
            'themas': [{'thema': 'Proefthema', 'termen': [{'term': t, 'opmerking': o} for t, o in termen]}],
        },
        'concurrenten': {
            'paginas': {
                url: {
                    'naam': 'Bureau Verzonnen',
                    'status': 'ok',
                    'gemeten': vandaag,
                    'bedragen': [bedrag('Training Alfa', 109500), bedrag('Workshop Beta', 179500, vanaf=True, duur='')],
                },
                'https://dicht.example/': {'naam': 'Dicht Bureau', 'status': 'site weigert de robot (code 403)'},
            },
            'wijzigingen': [
                {**basis, 'soort': 'prijswijziging', 'product': 'Training Alfa', 'oud': [99500], 'nieuw': [109500]},
                {**basis, 'soort': 'nieuw op de pagina', 'product': 'Workshop Beta', 'nieuw': [179500]},
            ],
        },
        'ai_antwoorden': {
            'laatst': vandaag,
            'eigen': ['TPI (Torpstra)'],
            'historie': {
                weken[-1]: {'v1': [], 'v2': []},
                vandaag: {'v1': ['Bureau Verzonnen', 'TPI (Torpstra)'], 'v2': []},
            },
            'vragen': {
                'v1': ai_vraag('Proefvraag één?', ['Bureau Verzonnen', 'TPI (Torpstra)'], []),
                'v2': ai_vraag('Proefvraag twee?', [], ['Bureau Verzonnen']),
                'm1': {**ai_vraag('Proefvraag over TPI?', ['TPI (Torpstra)'], []), 'soort': 'merk'},
            },
        },
        'bronnen': {
            'AI-antwoorden van Google': {'datum': vandaag, 'status': '3 vragen beantwoord, 0 zonder antwoord'},
            'Google Trends': {'datum': vandaag, 'status': '1 vergelijkingen gelukt, 0 mislukt'},
            'Concurrenten': {'datum': vandaag, 'status': "1 pagina's gelezen, 1 mislukt"},
        },
    }


def main():
    vandaag = dt.datetime.now(dt.UTC).date().isoformat()
    if '--proef' in sys.argv:
        Path(sys.argv[sys.argv.index('--proef') + 1]).write_text(bouw_pagina(nepdata(vandaag), vandaag, True), 'utf-8')
        print('Proefpagina met nepgegevens gemaakt.')
        return 0
    wachtwoord = os.environ.get('TPI_PW', '')
    if not wachtwoord:
        print('TPI_PW is niet ingesteld; niets gedaan (nooit onversleuteld publiceren).')
        return 1
    PAGINA.parent.mkdir(parents=True, exist_ok=True)
    PAGINA.write_text(versleutel_pagina(wachtwoord, bouw_pagina(lees_data(wachtwoord), vandaag)), encoding='utf-8')
    print('Beveiligde pagina bijgewerkt.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
