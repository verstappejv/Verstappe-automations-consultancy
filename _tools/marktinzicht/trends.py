"""Zoektrends: hoe ontwikkelt de zoekinteresse in Nederland zich per zoekterm?

Google Trends geeft geen aantallen, alleen een relatieve score. In elke vergelijking zit
daarom hetzelfde anker (score 1,0), zodat termen onderling te vergelijken zijn.
Termen van vergelijkbare grootte gaan samen in één vergelijking: naast een heel populaire
term zou een kleine term anders op nul worden afgerond.

Er zijn meer termen dan er per week in het gratis tegoed passen. Daarom wisselen ze: nieuwe
termen eerst, dan wat het langst wacht. Er gaat niets verloren, want elke meting bevat een heel jaar.
Termen die bijna niemand zoekt, komen maar eens per 8 weken terug.

Kostenbewaking: vooraf vragen we het resterende tegoed op (gratis). Bij een betaald
abonnement, te weinig tegoed of de eigen maandgrens haalt het script niets op.

Nodig: TPI_PW, SERPAPI_KEY, en de termen in ZOEKTERMEN_JSON of zoektermen.json (alleen lokaal).
Overstappen op een andere bron: alleen de klasse SerpApi vervangen.
"""

import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from gemeenschappelijk import lees_data, schrijf_data

LIJST = Path(__file__).resolve().parent / 'zoektermen.json'
MAANDGRENS = 200  # het gratis plan heeft er 250; de rest is reserve
PER_VERGELIJKING = 4  # plus het anker; Google staat er hoogstens 5 toe
MIN_DAGEN = 6
STIL_DAGEN = 55  # termen zonder meetbare interesse
GROEPEN_PER_RONDE = 20
VERWANT_PER_RONDE = 4
VERWANT_DAGEN = 27
RESERVE = 12  # blijft over voor de AI-vragen (ai_antwoorden.py), die hetzelfde tegoed gebruiken
GROF_ANKER = 10  # onder deze ankerwaarde weegt afronding zwaar mee
VERSCHIL = 0.25  # pas vanaf 25% noemen we iets stijgend of dalend


class BronFout(Exception):
    """De bron gaf geen bruikbaar antwoord. De tekst bevat nooit de sleutel."""


class SerpApi:
    naam = 'Google Trends via SerpApi'
    adres = 'https://trends.google.com/trends/explore'

    def __init__(self, sleutel, haal=None):
        self._sleutel, self._haal = sleutel, haal or self._via_internet

    def _via_internet(self, pad, params):
        url = f'https://serpapi.com/{pad}?' + urllib.parse.urlencode({**params, 'api_key': self._sleutel})
        try:
            with urllib.request.urlopen(url, timeout=90) as antwoord:  # noqa: S310  vast https-adres
                return json.load(antwoord)
        except urllib.error.HTTPError as fout:
            raise BronFout(f'code {fout.code}') from None
        except (OSError, ValueError) as fout:
            raise BronFout(type(fout).__name__) from None

    def tegoed(self):
        """Resterende opvragingen. Geeft een fout bij een betaald abonnement."""
        account = self._haal('account.json', {})
        if account.get('plan_monthly_price'):
            raise BronFout('betaald abonnement gevonden; uit voorzorg niets opgehaald')
        return int(account.get('total_searches_left') or 0)

    def reeksen(self, termen, geo, periode):
        """Geeft ([begindatum per week], {term: [0-100]})."""
        data = self._haal(
            'search.json',
            {
                'engine': 'google_trends',
                'data_type': 'TIMESERIES',
                'q': ','.join(termen),
                'geo': geo,
                'date': periode,
                'hl': 'nl',
                'tz': '-60',
            },
        )
        punten = data.get('interest_over_time', {}).get('timeline_data', [])
        if data.get('error') or not punten:
            raise BronFout('geen tijdreeks ontvangen')
        datums, uit = [], {t: [] for t in termen}
        for punt in punten:
            datums.append(dt.datetime.fromtimestamp(int(punt['timestamp']), dt.UTC).date().isoformat())
            waarden = {w.get('query'): w.get('extracted_value') for w in punt.get('values', [])}
            for term in termen:
                uit[term].append(waarden.get(term))
        if any(None in reeks for reeks in uit.values()):
            raise BronFout('onvolledige tijdreeks ontvangen')
        return datums, uit

    def verwant(self, term, geo):
        """Wat zoeken mensen nog meer? Geeft {'stijgend': [...], 'top': [...]} van de laatste 3 maanden."""
        data = self._haal(
            'search.json',
            {
                'engine': 'google_trends',
                'data_type': 'RELATED_QUERIES',
                'q': term,
                'geo': geo,
                'date': 'today 3-m',
                'hl': 'nl',
                'tz': '-60',
            },
        )
        # "Geen resultaten" is een geldig antwoord: er wordt te weinig gezocht.
        if data.get('error') and 'any results' not in data['error']:
            raise BronFout('geen verwante zoekopdrachten ontvangen')
        gevonden = data.get('related_queries') or {}
        return {
            naam: [
                {'term': str(x.get('query', '')), 'waarde': str(x.get('value', ''))}
                for x in (gevonden.get(sleutel) or [])[:10]
            ]
            for naam, sleutel in (('stijgend', 'rising'), ('top', 'top'))
        }


def bekende_grootte(t):
    return oude_score(t.get('score_14dec', t.get('verwacht')))


def oude_score(tekst):
    try:
        return float(str(tekst).replace(',', '.'))
    except ValueError:
        return 0.0


def dagen_sinds(datum, vandaag):
    return (dt.date.fromisoformat(vandaag) - dt.date.fromisoformat(datum)).days


def aan_de_beurt(conf, vorige, vandaag):
    """Nieuwe termen eerst (in de volgorde van de lijst), daarna wat naar verhouding het langst wacht."""
    nieuw, wachtend = [], []
    for thema in conf['themas']:
        for t in thema['termen']:
            m = vorige.get(t['term'])
            if t['term'] == conf['anker']:
                continue
            if not m:
                nieuw.append(t['term'])
                continue
            # Bij een grove meting kan een kleine term onterecht op nul staan: die komt snel terug.
            wacht = MIN_DAGEN if m['verschil'] is not None or m['grof'] else STIL_DAGEN
            verhouding = dagen_sinds(m['gemeten'], vandaag) / wacht
            if verhouding >= 1:
                wachtend.append((-verhouding, -m['score'], t['term']))
    return nieuw + [w[-1] for w in sorted(wachtend)]


def maak_groepen(conf, vorige, keuze=None):
    """Vergelijkbare groottes bij elkaar, op basis van de laatst bekende score."""
    termen = {}
    for thema in conf['themas']:
        for t in thema['termen']:
            if t['term'] != conf['anker'] and (keuze is None or t['term'] in keuze):
                bekend = vorige.get(t['term'], {}).get('score')
                termen[t['term']] = bekende_grootte(t) if bekend is None else bekend
    volgorde = sorted(termen, key=lambda t: (-termen[t], t))
    return [volgorde[i : i + PER_VERGELIJKING] for i in range(0, len(volgorde), PER_VERGELIJKING)]


def gemiddelde(reeks):
    return sum(reeks) / len(reeks) if reeks else 0.0


def bepaal_trend(reeks):
    """Laatste 4 weken tegen de 12 weken ervoor. Bij te veel nullen geen uitspraak."""
    recent, ervoor = reeks[-4:], reeks[-16:-4]
    if len(reeks) < 16 or sum(x > 0 for x in recent + ervoor) < 12 or gemiddelde(ervoor) < 5:
        return 'te weinig gegevens', None
    verschil = gemiddelde(recent) / gemiddelde(ervoor) - 1
    richting = 'stijgend' if verschil >= VERSCHIL else 'dalend' if verschil <= -VERSCHIL else 'stabiel'
    return richting, round(verschil * 100)


def verwerk(datums, reeksen, anker, vandaag):
    """Maakt van één vergelijking de uitkomst per term. De lopende week telt niet mee."""
    grens = (dt.date.fromisoformat(vandaag) - dt.timedelta(days=7)).isoformat()
    heel = [i for i, d in enumerate(datums) if d <= grens]
    ankerwaarde = gemiddelde([reeksen[anker][i] for i in heel])
    if not ankerwaarde:
        raise BronFout('anker heeft geen waarde')
    uit = {}
    for term, waarden in reeksen.items():
        reeks = [waarden[i] for i in heel]
        richting, verschil = bepaal_trend(reeks)
        uit[term] = {
            'gemeten': vandaag,
            'score': round(gemiddelde(reeks) / ankerwaarde, 2),
            'grof': ankerwaarde < GROF_ANKER,
            'trend': richting,
            'verschil': verschil,
            'reeks': reeks,
            'weken': [datums[i] for i in heel],
        }
    return uit


def meet_verwant(conf, deel, vandaag, bron, maand):
    """Een paar hoofdtermen per ronde. Geeft (gelukt, mislukt)."""
    bewaard = deel.setdefault('verwant', {})
    beurt = kies_verwant(conf, deel, vandaag)
    mislukt = 0
    for term in beurt:
        deel['teller'] = {maand: deel['teller'].get(maand, 0) + 1}
        try:
            bewaard[term] = {'gemeten': vandaag, **bron.verwant(term, conf['geo'])}
        except BronFout:
            mislukt += 1
    deel['verwant'] = {t: bewaard[t] for t in conf.get('verwant', []) if t in bewaard}
    return len(beurt) - mislukt, mislukt


def kies_verwant(conf, deel, vandaag):
    bewaard = deel.get('verwant', {})
    beurt = [
        t
        for t in conf.get('verwant', [])
        if t not in bewaard or dagen_sinds(bewaard[t]['gemeten'], vandaag) >= VERWANT_DAGEN
    ]
    return sorted(beurt, key=lambda t: bewaard.get(t, {}).get('gemeten', ''))[:VERWANT_PER_RONDE]


def ronde(conf, data, vandaag, bron, max_groepen=GROEPEN_PER_RONDE):
    """Werkt data bij en geeft een statusregel zonder zoektermen (het logboek is openbaar)."""
    deel = data.setdefault('trends', {'termen': {}, 'historie': {}, 'teller': {}})
    beurt = aan_de_beurt(conf, deel['termen'], vandaag)
    if not beurt:
        return 'deze week al gemeten'
    maand = vandaag[:7]
    gebruikt = deel['teller'].get(maand, 0)
    if gebruikt + RESERVE >= MAANDGRENS:
        raise BronFout(f'eigen maandgrens van {MAANDGRENS} opvragingen bereikt')
    ruimte = min(MAANDGRENS - gebruikt, bron.tegoed()) - RESERVE - len(kies_verwant(conf, deel, vandaag))
    if ruimte < 1:
        raise BronFout('te weinig gratis tegoed')
    keuze = set(beurt[: min(max_groepen, ruimte) * PER_VERGELIJKING])
    groepen = maak_groepen(conf, deel['termen'], keuze)
    anker, gelukt, mislukt = conf['anker'], 0, 0
    for groep in groepen:
        deel['teller'] = {maand: deel['teller'].get(maand, 0) + 1}  # ook een mislukte poging telt, uit voorzorg
        try:
            datums, reeksen = bron.reeksen([anker, *groep], conf['geo'], conf['periode'])
            uitkomst = verwerk(datums, reeksen, anker, vandaag)
        except BronFout:
            mislukt += 1
            continue
        gelukt += 1
        if uitkomst[anker]['grof']:
            uitkomst.pop(anker)
        deel['termen'].update(uitkomst)
        deel['historie'].setdefault(vandaag, {}).update({t: u['score'] for t, u in uitkomst.items()})
    if not gelukt:
        raise BronFout('alle vergelijkingen mislukt')
    deel['laatst'], deel['anker'] = vandaag, anker
    actueel = {t['term'] for g in conf['themas'] for t in g['termen']} | {anker}
    deel['termen'] = {t: m for t, m in deel['termen'].items() if t in actueel}
    goed, fout = meet_verwant(conf, deel, vandaag, bron, maand)
    # Thema en opmerking horen bij de pagina; zo heeft de paginabouwer de lijst zelf niet nodig.
    deel['themas'] = [
        {
            'thema': g['thema'],
            'termen': [{'term': t['term'], 'opmerking': t.get('opmerking') or ''} for t in g['termen']],
        }
        for g in conf['themas']
    ]
    wachtrij = len(aan_de_beurt(conf, deel['termen'], vandaag))
    return (
        f'{gelukt} vergelijkingen gelukt, {mislukt} mislukt'
        + (f'; verwante zoekopdrachten: {goed} gelukt, {fout} mislukt' if goed or fout else '')
        + (f'; {wachtrij} zoektermen volgen in een latere week' if wachtrij else '')
    )


def aantal_groepen():
    """Bij een handmatige start mag het eenmalig meer zijn; SerpApi staat 50 per uur toe."""
    ruw = os.environ.get('TRENDS_GROEPEN', '').strip()
    return min(int(ruw), 45) if ruw.isdigit() and int(ruw) else GROEPEN_PER_RONDE


def main():
    wachtwoord, sleutel = os.environ.get('TPI_PW', ''), os.environ.get('SERPAPI_KEY', '').strip()
    if not wachtwoord:
        print('TPI_PW is niet ingesteld; niets gedaan.')
        return 1
    ruw = os.environ.get('ZOEKTERMEN_JSON', '').strip()
    if not ruw and LIJST.exists():
        ruw = LIJST.read_text(encoding='utf-8')
    data = lees_data(wachtwoord)
    vandaag = dt.datetime.now(dt.UTC).date().isoformat()
    goed = True
    if not sleutel or not ruw:
        status = 'niet ingesteld'
    else:
        try:
            status = ronde(json.loads(ruw), data, vandaag, SerpApi(sleutel), aantal_groepen())
        except BronFout as fout:
            status, goed = f'mislukt: {fout}', False
    data.setdefault('bronnen', {})['Google Trends'] = {'datum': vandaag, 'status': status}
    schrijf_data(wachtwoord, data)
    print(f'Google Trends: {status}.')
    return 0 if goed else 1


if __name__ == '__main__':
    sys.exit(main())
