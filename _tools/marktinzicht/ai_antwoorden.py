"""AI-antwoorden: welke bureaus noemt de AI van Google (AI Mode) bij vaste vragen?

Stelt elke week de vragen uit _tools/ai_zichtbaarheid.json, via SerpApi, vanuit Nederland en
in het Nederlands. Kijkt wie er in de tekst genoemd wordt en welke sites als bron dienen.
Deelt de maandgrens en de kostenbewaking met trends.py.

Eén proefvraag zonder iets op te slaan:  ai_antwoorden.py --proef
"""

import datetime as dt
import json
import os
import re
import sys

from gemeenschappelijk import AI_CONF, domein, herken, lees_data, schrijf_data
from trends import MAANDGRENS, MIN_DAGEN, BronFout, SerpApi

MAX_TEKST = 6000
MAX_HISTORIE = 60
NEDERLANDS = re.compile(r'\b(de|het|een|voor|met|bij|van|zijn)\b', re.IGNORECASE)


def blokteksten(blok):
    """Alle leesbare tekst uit een antwoordblok, ook uit geneste lijsten en tabellen."""
    if isinstance(blok, str):
        return [blok]
    if isinstance(blok, list):
        return [t for deel in blok for t in blokteksten(deel)]
    if isinstance(blok, dict):
        velden = ('title', 'snippet', 'text', 'list', 'text_blocks', 'table')
        return [t for v in velden if v in blok for t in blokteksten(blok[v])]
    return []


class GoogleAI(SerpApi):
    naam = 'Google AI Mode via SerpApi'

    def antwoord(self, vraag):
        """Geeft (tekst, [{'url': bronlink}]), de vorm die herken() verwacht."""
        data = self._haal('search.json', {'engine': 'google_ai_mode', 'q': vraag, 'gl': 'nl', 'hl': 'nl'})
        tekst = '\n'.join(blokteksten(data.get('text_blocks') or [])) or data.get('reconstructed_markdown') or ''
        if data.get('error') or not tekst.strip():
            raise BronFout('geen AI-antwoord ontvangen')
        return tekst.strip(), [{'url': r['link']} for r in data.get('references') or [] if r.get('link')]


def verwerk(vraag, tekst, links, namen, vandaag):
    genoemd, alleen_bron = herken(tekst, links, namen)
    # Een bureau dat al in de vraag staat, is niet door de AI aanbevolen.
    in_vraag = herken(vraag['tekst'], [], namen)[0] if vraag['soort'] == 'open' else []
    return {
        'soort': vraag['soort'],
        'vraag': vraag['tekst'],
        'gemeten': vandaag,
        'genoemd': [n for n in genoemd if n not in in_vraag],
        'alleen_bron': [n for n in alleen_bron if n not in in_vraag],
        'bronnen': [d for d in dict.fromkeys(domein(x) for x in links) if d],
        'antwoord': tekst[:MAX_TEKST],
    }


def ronde(conf, data, vandaag, bron):
    """Werkt data bij en geeft een statusregel zonder namen (het logboek is openbaar)."""
    deel = data.setdefault('ai_antwoorden', {'vragen': {}, 'historie': {}})
    if deel.get('laatst') and (dt.date.fromisoformat(vandaag) - dt.date.fromisoformat(deel['laatst'])).days < MIN_DAGEN:
        return 'deze week al gemeten'
    vragen, maand = conf['vragen'], vandaag[:7]
    gedeeld = data.setdefault('trends', {'termen': {}, 'historie': {}, 'teller': {}})
    if gedeeld['teller'].get(maand, 0) + len(vragen) > MAANDGRENS:
        raise BronFout(f'eigen maandgrens van {MAANDGRENS} opvragingen bereikt')
    if bron.tegoed() < len(vragen):
        raise BronFout('te weinig gratis tegoed')
    nieuw = {}
    for nummer, vraag in enumerate(vragen):
        gedeeld['teller'] = {maand: gedeeld['teller'].get(maand, 0) + 1}
        try:
            tekst, links = bron.antwoord(vraag['tekst'])
        except BronFout:
            # Drie keer mis op rij aan het begin is een storing: dan geen tegoed meer gebruiken.
            if nummer == 2 and not nieuw:
                raise BronFout('eerste drie vragen zonder antwoord') from None
            continue
        nieuw[vraag['id']] = verwerk(vraag, tekst, links, conf['namen'], vandaag)
    if not nieuw:
        raise BronFout('geen enkel antwoord ontvangen')
    # Een gestopte vraag verdwijnt; een mislukte vraag houdt de vorige meting met de oude datum.
    actueel = {v['id'] for v in vragen}
    deel['vragen'] = {k: v for k, v in {**deel['vragen'], **nieuw}.items() if k in actueel}
    deel['historie'][vandaag] = {k: v['genoemd'] for k, v in nieuw.items() if v['soort'] == 'open'}
    deel['historie'] = dict(sorted(deel['historie'].items())[-MAX_HISTORIE:])
    deel['laatst'] = vandaag
    deel['eigen'] = [n['naam'] for n in conf['namen'] if n.get('eigen')]
    return f'{len(nieuw)} vragen beantwoord, {len(vragen) - len(nieuw)} zonder antwoord'


def proef(conf, bron):
    """Eén vraag; het openbare logboek krijgt alleen aantallen."""
    voor = bron.tegoed()
    tekst, links = bron.antwoord(conf['vragen'][0]['tekst'])
    uit = verwerk(conf['vragen'][0], tekst, links, conf['namen'], '')
    nl = sum(d.endswith('.nl') for d in uit['bronnen'])
    print(f'Antwoord: {len(tekst)} tekens, {len(NEDERLANDS.findall(tekst))} Nederlandse woordjes.')
    print(f'Bronnen: {len(links)} links, {len(uit["bronnen"])} sites, waarvan {nl} met .nl.')
    print(f'Herkende bureaus: {len(uit["genoemd"])} genoemd, {len(uit["alleen_bron"])} alleen als bron.')
    print(f'Gebruikt tegoed: {voor - bron.tegoed()}.')


def main():
    wachtwoord, sleutel = os.environ.get('TPI_PW', ''), os.environ.get('SERPAPI_KEY', '').strip()
    if not wachtwoord:
        print('TPI_PW is niet ingesteld; niets gedaan.')
        return 1
    conf = json.loads(AI_CONF.read_text(encoding='utf-8'))
    if '--proef' in sys.argv:
        try:
            proef(conf, GoogleAI(sleutel))
        except BronFout as fout:
            print(f'Proefvraag mislukt: {fout}.')
            return 1
        return 0
    data = lees_data(wachtwoord)
    vandaag = dt.datetime.now(dt.UTC).date().isoformat()
    goed = True
    if not sleutel:
        status = 'niet ingesteld'
    else:
        try:
            status = ronde(conf, data, vandaag, GoogleAI(sleutel))
        except BronFout as fout:
            status, goed = f'mislukt: {fout}', False
    data.setdefault('bronnen', {})['AI-antwoorden van Google'] = {'datum': vandaag, 'status': status}
    schrijf_data(wachtwoord, data)
    print(f'AI-antwoorden: {status}.')
    return 0 if goed else 1


if __name__ == '__main__':
    sys.exit(main())
