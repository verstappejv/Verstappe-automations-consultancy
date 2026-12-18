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
from urllib.parse import urlencode, urlsplit

from gemeenschappelijk import DATA, lees_data, versleutel_pagina
from verbeterpunten import bouw as bouw_verbeterpunten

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


def lijn(term, t, hoogste=100, eenheid=' van 100'):
    r = t['reeks']
    if len(r) < 2 or not any(r):
        return ''
    # Vaste schaal vanaf 0, zodat een klein verschil niet groot lijkt.
    stap = 52 / (hoogste or 1)
    punten = ' '.join(f'{"L" if i else "M"}{i / (len(r) - 1) * 100:.1f} {54 - x * stap:.1f}' for i, x in enumerate(r))
    schaal = ' op een schaal van 100' if eenheid == ' van 100' else ''
    return (
        f'<svg class="lijn" viewBox="0 0 100 56" preserveAspectRatio="none" role="img" tabindex="0" '
        f'aria-label="Verloop van {E(term)} per week, van {r[0]} naar {r[-1]}{schaal}" data-eenheid="{E(eenheid)}" '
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


# ---------- eigen site (Search Console en Bing) ----------
def heel(n):
    return f'{int(n):,}'.replace(',', '.')


def procent(deel, geheel):
    return (f'{deel / geheel * 100:.1f}'.replace('.', ',') + '%') if geheel else '–'


def plek(p):
    return f'{p:.1f}'.replace('.', ',') if p else '–'


def verschil(nu, oud):
    if not oud:
        return 'nieuw' if nu else '–'
    p = round((nu - oud) / oud * 100)
    return f'{"▲" if p > 0 else "▼" if p < 0 else "▬"} {p:+d}%'


def tegel(titel, nu, oud, opmaak=heel, label=GEZIEN, lager_beter=False):
    if oud:
        voor = f'28 dagen ervoor: {opmaak(oud)}' + ('' if lager_beter else f' ({verschil(nu, oud)})')
    else:
        voor = '28 dagen ervoor: geen gegevens'
    return (
        f'<div class="tegel"><p>{titel} {label}</p><b>{opmaak(nu) if nu else "0"}</b><p class="klein">{voor}</p></div>'
    )


def per_week(dagen):
    """Hele weken (maandag tot en met zondag) uit de dagtotalen; een dag zonder cijfers telt als 0."""
    if not dagen:
        return [], [], []
    eerste = dt.date.fromisoformat(min(dagen))
    laatste = dt.date.fromisoformat(max(dagen))
    maandag = eerste - dt.timedelta(days=eerste.weekday())
    weken, kliks, vert = [], [], []
    while maandag + dt.timedelta(days=6) <= laatste:
        week = [dagen.get((maandag + dt.timedelta(days=i)).isoformat(), [0, 0]) for i in range(7)]
        weken.append(maandag.isoformat())
        kliks.append(sum(w[0] for w in week))
        vert.append(sum(w[1] for w in week))
        maandag += dt.timedelta(days=7)
    return weken, kliks, vert


def weekgrafieken(dagen):
    weken, kliks, vert = per_week(dagen)
    if len(weken) < 2:
        return ''
    blokken = ''
    for titel, reeks, eenheid in (('Kliks per week', kliks, ' kliks'), ('Vertoningen per week', vert, ' vertoningen')):
        t = {'reeks': reeks, 'weken': weken}
        blokken += (
            f'<div class="term"><h4>{titel}</h4><p class="klein">Hoogste week: {heel(max(reeks))}</p>'
            f'{lijn(titel.lower(), t, max(reeks), eenheid)}'
            f'<p class="uitlezing">{datum(weken[0])} tot {datum(weken[-1])}</p></div>'
        )
    return f'<div class="rooster twee-g">{blokken}</div>'


def pad(url):
    deel = urlsplit(url)
    return (deel.path or '/') + (f'?{deel.query}' if deel.query else '')


def zoekrijen(lijst, met_positie=True, pagina=False, met_verschil=True):
    rijen = []
    for z in lijst:
        naam = link(z['naam'], pad(z['naam'])) if pagina else E(z['naam'])
        oud = (z.get('vorig') or {}).get('vertoningen')
        rij = [naam, heel(z['kliks']), heel(z['vertoningen']), procent(z['kliks'], z['vertoningen'])]
        rij += [plek(z['positie'])] if met_positie else []
        rij += [verschil(z['vertoningen'], oud)] if met_verschil else []
        rijen.append(rij)
    return rijen


def zoekkop(eerste, met_positie=True, met_verschil=True):
    kop = [eerste, f'Kliks {GEZIEN}', f'Vertoningen {GEZIEN}', f'Klikpercentage {AFGELEID}']
    kop += [f'Positie {GEZIEN}'] if met_positie else []
    kop += [f'Verschil vertoningen {AFGELEID}'] if met_verschil else []
    return kop


def trends_koppeling(trends, zoekwoorden):
    """Per gemeten zoekterm: wordt torpstra.nl gevonden op zoekwoorden waar alle woorden van de term in staan?"""
    meetbaar = [(n, t) for n, t in trends.get('termen', {}).items() if t.get('verschil') is not None]
    rijen = []
    for n, t in sorted(meetbaar, key=lambda p: -p[1]['score'])[:40]:
        woorden = set(n.lower().split())
        passend = [z for z in zoekwoorden if woorden <= set(z['naam'].lower().split())]
        vert = sum(z['vertoningen'] for z in passend)
        beste = min((z['positie'] for z in passend if z['positie']), default=None)
        gevonden = heel(vert) if vert else '<b>niet gevonden</b>'
        rijen.append(
            [E(n), getal(t['score']), trendtekst(t), gevonden, heel(sum(z['kliks'] for z in passend)), plek(beste)]
        )
    kop = ['Zoekterm', f'Score Trends {AFGELEID}', f'Trend {AFGELEID}', f'Vertoningen TPI {AFGELEID}']
    return tabel(kop + [f'Kliks TPI {AFGELEID}', f'Beste positie {GEZIEN}'], rijen)


MERK = {'BRANDED': 'Met de naam (TPI, Torpstra)', 'NON_BRANDED': 'Zonder de naam (via een onderwerp)'}
APPARAAT = {'DESKTOP': 'Computer', 'MOBILE': 'Telefoon', 'TABLET': 'Tablet'}


def bouw_google(g, trends):
    zoek = g.get('zoekwoorden', [])
    nu, oud = g['totaal'], g['vorig']
    bron = link('https://search.google.com/search-console', 'Google Search Console')
    uit = (
        f'<h3>Google</h3><p>Periode: {datum(g["periode"][0])} tot en met {datum(g["periode"][1])}, vergeleken met de '
        f'28 dagen ervoor. Alleen zoekers in Nederland. Bron: {bron}, opgehaald op {datum(g["laatst"])}.</p>'
        '<div class="tegels">'
        + tegel('Kliks', nu['kliks'], oud['kliks'])
        + tegel('Vertoningen', nu['vertoningen'], oud['vertoningen'])
        + tegel(
            'Klikpercentage',
            nu['kliks'] / nu['vertoningen'] if nu['vertoningen'] else 0,
            oud['kliks'] / oud['vertoningen'] if oud['vertoningen'] else 0,
            lambda x: procent(x, 1),
            AFGELEID,
        )
        + tegel('Gemiddelde positie', nu.get('positie') or 0, oud.get('positie') or 0, plek, lager_beter=True)
        + '</div>'
        + weekgrafieken(g.get('dagen', {}))
    )
    if g.get('merk'):
        rijen = [[E(MERK.get(z['naam'], z['naam'])), *zoekrijen([z])[0][1:]] for z in g['merk']]
        uit += f'<h3>Op de naam of via een onderwerp?</h3>{tabel(zoekkop("Soort zoekopdracht"), rijen)}'
        uit += '<p class="klein">Google bepaalt zelf welke zoekopdrachten de naam bevatten.</p>'
    ai = g.get('ai')
    if ai:
        uit += (
            '<h3>In de AI-functies van Google Zoeken</h3>'
            '<p>Hoe vaak torpstra.nl verscheen of werd aangeklikt in de AI-functies van Google Zoeken. '
            'Google meet dit apart sinds 18-05-2026; een positie geeft Google hier niet.</p><div class="tegels">'
            + tegel('Kliks vanuit AI', ai['totaal']['kliks'], ai['vorig']['kliks'])
            + tegel('Vertoningen in AI', ai['totaal']['vertoningen'], ai['vorig']['vertoningen'])
            + '</div>'
        )
        if ai.get('zoekwoorden'):
            rijen = zoekrijen(ai['zoekwoorden'][:25], met_positie=False, met_verschil=False)
            uit += f'<h4>Zoekwoorden</h4>{tabel(zoekkop("Zoekwoord", False, False), rijen)}'
        rijen = zoekrijen(ai.get('paginas', [])[:15], met_positie=False, pagina=True, met_verschil=False)
        uit += f"<h4>Pagina's</h4>{tabel(zoekkop('Pagina', False, False), rijen)}"
    kansen = sorted(
        (z for z in zoek if z['positie'] and 4 <= z['positie'] <= 20 and z['vertoningen'] >= 10),
        key=lambda z: -z['vertoningen'],
    )[:20]
    uit += (
        f'<h3>Kansen: vaak gezien, maar niet bovenaan {AFGELEID}</h3>'
        '<p>Zoekwoorden waarop torpstra.nl op plek 4 tot 20 staat. Wie bovenaan staat, krijgt veel meer kliks. '
        'Een betere pagina over dit onderwerp kan hier het meeste opleveren.</p>'
        + tabel(zoekkop('Zoekwoord'), zoekrijen(kansen))
    )
    nieuw = sorted((z for z in zoek if not (z.get('vorig') or {}).get('vertoningen')), key=lambda z: -z['vertoningen'])
    uit += f'<h3>Nieuwe zoekwoorden</h3>{tabel(zoekkop("Zoekwoord"), zoekrijen(nieuw[:15]))}'
    uit += f'<h3>Vaakst gezien</h3>{tabel(zoekkop("Zoekwoord"), zoekrijen(zoek[:30]))}'
    if len(zoek) > 30:
        uit += (
            f'<details><summary>Alle zoekwoorden ({min(len(zoek), 300)} van {len(zoek)} getoond)</summary>'
            f'{tabel(zoekkop("Zoekwoord"), zoekrijen(zoek[:300]))}</details>'
        )
    uit += f"<h3>Pagina's</h3>{tabel(zoekkop('Pagina'), zoekrijen(g.get('paginas', [])[:30], pagina=True))}"
    uit += (
        '<h3>Zoektrends naast de eigen site</h3><p>De meest gezochte termen uit Zoektrends. "Niet gevonden" betekent: '
        'torpstra.nl verscheen niet op zoekwoorden met al deze woorden. Dat is een mogelijke kans, geen zekerheid.</p>'
        + trends_koppeling(trends, zoek)
    )
    if g.get('apparaten'):
        rijen = [
            [E(APPARAAT.get(z['naam'].upper(), z['naam'])), *zoekrijen([z], met_verschil=False)[0][1:]]
            for z in g['apparaten']
        ]
        uit += f'<h3>Computer of telefoon</h3>{tabel(zoekkop("Apparaat", True, False), rijen)}'
    return uit


def bouw_bing(b):
    nu, oud = b['totaal'], b['vorig']
    bron = link('https://www.bing.com/webmasters', 'Bing Webmaster Tools')
    uit = (
        f'<h3>Bing</h3><p>Periode: {datum(b["periode"][0])} tot en met {datum(b["periode"][1])}. '
        'De totalen tellen alle onderdelen van Bing mee, ook de chatfunctie. '
        f'Bron: {bron}, opgehaald op {datum(b["laatst"])}.</p>'
        '<div class="tegels">'
        + tegel('Kliks', nu['kliks'], oud['kliks'])
        + tegel('Vertoningen', nu['vertoningen'], oud['vertoningen'])
        + '</div>'
        + weekgrafieken(b.get('dagen', {}))
        + f'<h4>Zoekwoorden</h4>{tabel(zoekkop("Zoekwoord"), zoekrijen(b.get("zoekwoorden", [])[:30]))}'
    )
    if b.get('paginas'):
        uit += f"<h4>Pagina's</h4>{tabel(zoekkop('Pagina'), zoekrijen(b['paginas'][:20], pagina=True))}"
    return uit


def bouw_eigen(deel, trends):
    if not deel.get('google') and not deel.get('bing'):
        return (
            '<p>Geen gegevens. De robot staat klaar, maar heeft nog geen toegang tot de cijfers van torpstra.nl. '
            'Zie "Status bronnen" bij Bronnen en methode.</p>'
        )
    google = bouw_google(deel['google'], trends) if deel.get('google') else f'<h3>Google</h3>{LEEG}'
    bing = bouw_bing(deel['bing']) if deel.get('bing') else f'<h3>Bing</h3>{LEEG}'
    return google + bing


def eigen_nieuws(deel, vers):
    g = deel.get('google')
    if not g or g.get('laatst', '') <= vers:
        return []
    nu, oud = g['totaal'], g['vorig']
    if len(g.get('weken', {})) == 1:
        tekst = f'eerste meting: {heel(nu["kliks"])} kliks en {heel(nu["vertoningen"])} vertoningen in 28 dagen'
    elif oud['kliks'] >= 10 and abs(nu['kliks'] - oud['kliks']) >= 0.2 * oud['kliks']:
        tekst = (
            f'{heel(nu["kliks"])} kliks in 28 dagen ({verschil(nu["kliks"], oud["kliks"])} ten opzichte van daarvoor)'
        )
    else:
        return []
    return [f'<li><b>torpstra.nl in Google</b>: {tekst} {GEZIEN}</li>']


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
    eigen = eigen_nieuws(data.get('eigen_site', {}), vers)
    punten = (prijs + eigen + ai + zoek + overig)[:5]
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
        'eigen': bouw_eigen(data.get('eigen_site', {}), trends),
        'verbeterpunten': bouw_verbeterpunten(data, vandaag),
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


def nep_eigen_site(vandaag):
    eind = dt.date.fromisoformat(vandaag) - dt.timedelta(days=3)
    dagen = {(eind - dt.timedelta(days=i)).isoformat(): [3 + i % 4, 120 + (i * 7) % 60] for i in range(120)}

    def z(naam, kliks, vert, pos, vorig=None):
        return {'naam': naam, 'kliks': kliks, 'vertoningen': vert, 'positie': pos, 'vorig': vorig}

    def c(kliks, vert, pos=None):
        return {'kliks': kliks, 'vertoningen': vert, 'positie': pos}

    zoek = [
        z('proef merknaam', 40, 90, 1.2, c(35, 80, 1.3)),
        z('proef training kans', 6, 400, 7.4, c(2, 250, 9.1)),
        z('proefanker cursus', 1, 60, 14.0, None),
        z('<b>proef</b> & code', 0, 12, 33.0, c(0, 20, 30.0)),
    ]
    periode = [(eind - dt.timedelta(days=27)).isoformat(), eind.isoformat()]
    return {
        'google': {
            'site': 'sc-domain:proef.example',
            'laatst': vandaag,
            'periode': periode,
            'vorige_periode': periode,
            'totaal': c(310, 9100, 11.4),
            'vorig': c(260, 8800, 12.0),
            'dagen': dagen,
            'weken': {vandaag: c(310, 9100, 11.4)},
            'zoekwoorden': zoek,
            'paginas': [z('https://proef.example/trainingen/', 120, 3000, 6.1, c(100, 2900, 6.5))],
            'apparaten': [z('DESKTOP', 200, 5000, 9.0), z('MOBILE', 110, 4100, 14.2)],
            'merk': [
                z('BRANDED', 190, 400, 1.4, c(140, 380, 1.5)),
                z('NON_BRANDED', 120, 8700, 12.1, c(120, 8400, 13.0)),
            ],
            'ai': {
                'totaal': c(4, 300),
                'vorig': c(1, 120),
                'paginas': [z('https://proef.example/blog/', 4, 300, None)],
                'zoekwoorden': [z('proef ai vraag', 2, 80, None)],
            },
        },
        'bing': {
            'site': 'https://proef.example/',
            'laatst': vandaag,
            'periode': periode,
            'totaal': c(25, 900),
            'vorig': c(20, 950),
            'dagen': dagen,
            'zoekwoorden': [z('proef bing woord', 3, 60, 4.2, c(1, 40, 5.0))],
            'paginas': None,
        },
    }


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
        'eigen_site': nep_eigen_site(vandaag),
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
