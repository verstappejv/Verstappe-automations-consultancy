"""Zoektrends: hoe ontwikkelt de zoekinteresse in Nederland zich per zoekterm?

Google Trends geeft geen aantallen, alleen een relatieve score. In elke vergelijking zit
daarom hetzelfde anker (score 1,0), zodat termen onderling te vergelijken zijn.
Termen van vergelijkbare grootte gaan samen in één vergelijking: naast een heel populaire
term zou een kleine term anders op nul worden afgerond.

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


def oude_score(tekst):
    try:
        return float(str(tekst).replace(',', '.'))
    except ValueError:
        return 0.0


def maak_groepen(conf, vorige):
    """Vergelijkbare groottes bij elkaar, op basis van de laatst bekende score."""
    termen = {}
    for thema in conf['themas']:
        for t in thema['termen']:
            if t['term'] != conf['anker']:
                bekend = vorige.get(t['term'], {}).get('score')
                termen[t['term']] = oude_score(t.get('score_14dec')) if bekend is None else bekend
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


def ronde(conf, data, vandaag, bron):
    """Werkt data bij en geeft een statusregel zonder zoektermen (het logboek is openbaar)."""
    deel = data.setdefault('trends', {'termen': {}, 'historie': {}, 'teller': {}})
    if deel.get('laatst') and (dt.date.fromisoformat(vandaag) - dt.date.fromisoformat(deel['laatst'])).days < MIN_DAGEN:
        return 'deze week al gemeten'
    groepen = maak_groepen(conf, deel['termen'])
    maand = vandaag[:7]
    gebruikt = deel['teller'].get(maand, 0)
    if gebruikt + len(groepen) > MAANDGRENS:
        raise BronFout(f'eigen maandgrens van {MAANDGRENS} opvragingen bereikt')
    if bron.tegoed() < len(groepen):
        raise BronFout('te weinig gratis tegoed')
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
    # Thema en opmerking horen bij de pagina; zo heeft de paginabouwer de lijst zelf niet nodig.
    deel['themas'] = [
        {
            'thema': g['thema'],
            'termen': [{'term': t['term'], 'opmerking': t.get('opmerking') or ''} for t in g['termen']],
        }
        for g in conf['themas']
    ]
    return f'{gelukt} vergelijkingen gelukt, {mislukt} mislukt'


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
            status = ronde(json.loads(ruw), data, vandaag, SerpApi(sleutel))
        except BronFout as fout:
            status, goed = f'mislukt: {fout}', False
    data.setdefault('bronnen', {})['Google Trends'] = {'datum': vandaag, 'status': status}
    schrijf_data(wachtwoord, data)
    print(f'Google Trends: {status}.')
    return 0 if goed else 1


if __name__ == '__main__':
    sys.exit(main())
