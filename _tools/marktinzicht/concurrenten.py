"""Wijzigingswacht: wat bieden concurrenten aan, voor welke prijs, en wat is er veranderd?

Leest per bureau de goedgekeurde openbare pagina's, hoogstens één keer per week.
Van een pagina bewaren we geen volledige tekst: alleen koppen over aanbod, bedragen met
korte context, en vingerafdrukken (hashes) van de regels om veranderingen te zien.

Nodig: TPI_PW, en de concurrentenlijst in CONCURRENTEN_JSON of in concurrenten.json (alleen lokaal).
Het logboek toont alleen aantallen, want dat is openbaar.
"""

import datetime as dt
import hashlib
import json
import os
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path

from gemeenschappelijk import Geblokkeerd, NietOpgehaald, Ophaler, lees_data, schrijf_data, zelfde_site

LIJST = Path(__file__).resolve().parent / 'concurrenten.json'
MAX_BUREAUS, MAX_PAGINAS = 20, 5
MIN_DAGEN = 6  # wekelijks; een dag speling omdat GitHub soms later start
STERK_GEWIJZIGD = 0.5

# ---------- pagina lezen ----------
OVERSLAAN = {'script', 'style', 'noscript', 'svg', 'template', 'nav', 'footer'}
BLOK = set(
    'p div li ul ol h1 h2 h3 h4 h5 h6 td th tr table br section article header main aside dt dd button option'.split()
)


class _Regels(HTMLParser):
    def __init__(self):
        super().__init__()
        self.delen, self.diep = [], []

    def handle_starttag(self, tag, attrs):
        if tag in OVERSLAAN:
            self.diep.append(tag)
        elif tag in BLOK:
            self.delen.append('\n')
            if re.fullmatch('h[1-6]', tag):
                self.delen.append(f'\x00{tag[1]}')
        else:
            self.delen.append(' ')

    def handle_endtag(self, tag):
        if tag in self.diep:
            while self.diep.pop() != tag:
                pass
        elif tag in BLOK:
            self.delen.append('\n')

    def handle_data(self, data):
        if not self.diep:
            self.delen.append(data.replace('\n', ' '))


def lees_regels(html):
    """Geeft [(kopniveau of 0, tekst)] in leesvolgorde."""
    lezer = _Regels()
    lezer.feed(html)
    lezer.close()
    uit = []
    for ruw in ''.join(lezer.delen).split('\n'):
        niveau = 0
        if m := re.search(r'\x00(\d)', ruw):
            niveau, ruw = int(m[1]), re.sub(r'\x00\d', '', ruw)
        if tekst := re.sub(r'\s+', ' ', ruw).strip():
            uit.append((niveau, tekst))
    return uit


# ---------- bedragen ----------
GETAL = r'\d{1,3}(?:[.,\s]\d{3})+(?!\d)(?:,\d{2}(?!\d))?|\d+(?:[.,]\d{2}(?!\d))?'
BEDRAG = re.compile(rf'(?:€|\bEUR\b)\s*(?P<voor>{GETAL})|(?<![\d.,])(?P<na>{GETAL})\s?€')
GROOT = re.compile(r'(?i)(?:\s?[-–]\s?€?\s?\d+)?\s?(?:k\b|mln|miljoen|miljard|duizend)')
GEEN_PRIJS = re.compile(
    r'(?i)bespa|aan tijd|verdien|terug in|omzet|boete|subsidie|budget|salaris|loonkosten|korting|termijn'
    r'|per dag voor het|per avond voor het|uur per week|[×=]|gemiddeld|gerekend|\brekent|keer per maand|\bposten\b'
    r'|in plaats van|\bdaarna €|scheelt|werkgeverslasten|\bbruto\b|overnacht|eigen naam|handwerk|gaat weg'
)
WEL_PRIJS = re.compile(
    r'(?i)\bvanaf\b|\bexcl|\bincl|btw|\bvat\b|p\.p\.|kost|prijs|tarie[fv]|investering|eenmalig|all-in'
    r'|\bper (?:persoon|deelnemer|sessie|dagdeel|dag|maand|uur|team|groep)|inschrijv|enrol'
)
DUUR = re.compile(
    r'(?i)\b\d+(?:[.,]\d)?\s*(?:lesdag(?:en)?|dagde(?:el|len)|dag(?:en)?|uur|uren|we(?:ek|ken)|maand(?:en)?|sessies)\b'
)
PER_JAAR = re.compile(r'(?i)^.{0,6}per jaar')  # vaak een besparing; alleen een prijs als er btw bij staat
KAAL = re.compile(r'[\s\d.,€–-]+')
ALGEMENE_KOP = re.compile(
    r'(?i)^(?:de )?(?:prij[sz]|investering|kosten|tarie|wat kost|in het kort|veelgestelde|faq|startdata|inschrijven)'
)
AANBOD = re.compile(
    r'(?i)train|cursus|opleiding|masterclass|workshop|\bbelt\b|programma|traject|pakket|scan\b|diagnose|sessie|sprint'
)


def naar_centen(getal):
    """'3.300,00' -> 330000; '1,795' -> 179500; '995' -> 99500."""
    g = re.sub(r'\s', '', getal)
    if m := re.fullmatch(r'(\d{1,3}(?:[.,]\d{3})+|\d+)(?:[.,](\d{2}))?', g):
        return int(re.sub(r'[.,]', '', m[1])) * 100 + int(m[2] or 0)
    return None


def _btw(tekst):
    excl, incl = re.search(r'(?i)\bex(?:cl)?\b', tekst), re.search(r'(?i)\bincl\w*\.?\s*(?:\d+%\s*)?btw', tekst)
    return 'excl.' if excl and re.search(r'(?i)btw|vat', tekst) else 'incl.' if incl else 'niet vermeld'


def zoek_bedragen(regels):
    """Bedragen met context. Soort: 'prijs', 'geen prijs' of 'onduidelijk'. Bij twijfel nooit 'prijs'."""
    titel = next((t for n, t in regels if n == 1), '')
    kop, uit = titel, []
    for i, (niveau, tekst) in enumerate(regels):
        if niveau and not ALGEMENE_KOP.search(tekst) and not BEDRAG.search(tekst):
            kop = tekst
        elif niveau and ALGEMENE_KOP.search(tekst):
            kop = titel or kop
        vorige = regels[i - 1][1] if i else ''
        volgende = regels[i + 1][1] if i + 1 < len(regels) else ''
        for m in BEDRAG.finditer(tekst):
            if GROOT.match(tekst, m.end()):
                continue
            centen = naar_centen(m['voor'] or m['na'])
            if not centen:
                continue
            # In een lange zin telt alleen het stuk rond het bedrag.
            nabij = tekst[max(0, m.start() - 60) : m.end() + 60]
            if GEEN_PRIJS.search(nabij):
                soort = 'geen prijs'
            elif PER_JAAR.search(tekst[m.end() :]) and not re.search(r'(?i)btw', nabij):
                soort = 'onduidelijk'
            elif WEL_PRIJS.search(nabij):
                soort = 'prijs'
            elif len(tekst) <= 60 and (WEL_PRIJS.search(volgende[:60]) or DUUR.search(f'{vorige[:60]} {tekst}')):
                soort = 'prijs'
            elif KAAL.fullmatch(tekst) and AANBOD.search(kop):
                soort = 'prijs'
            else:
                soort = 'onduidelijk'
            buurt = f'{tekst} {volgende}' if len(tekst) <= 60 else nabij
            duur = DUUR.search(tekst if len(tekst) <= 160 else nabij) or DUUR.search(vorige[:40])
            uit.append(
                {
                    'product': kop[:120],
                    'centen': centen,
                    'vanaf': bool(re.search(r'(?i)\bvanaf\b', tekst[max(0, m.start() - 20) : m.start()])),
                    'btw': _btw(buurt),
                    'duur': duur[0] if duur else '',
                    'soort': soort,
                    'context': nabij[:160],
                }
            )
    return uit


def _vinger(tekst):
    return hashlib.sha256(re.sub(r'\W+', ' ', tekst.lower()).strip().encode()).hexdigest()[:12]


def lees_pagina(html):
    regels = lees_regels(html)
    koppen = {t[:120]: None for n, t in regels if 1 <= n <= 4 and AANBOD.search(t) and not t.endswith('?')}
    return {
        'regels': [_vinger(t) for _, t in regels],
        'aanbod': list(koppen),
        'bedragen': zoek_bedragen(regels),
    }


# ---------- vergelijken ----------
def deel_gewijzigd(oud, nieuw):
    grootste = max(len(oud), len(nieuw))
    return 1 - sum((Counter(oud) & Counter(nieuw)).values()) / grootste if grootste else 0.0


def _prijzen(meting, soort='prijs'):
    uit = {}
    for b in meting['bedragen']:
        if b['soort'] == soort:
            uit.setdefault(b['product'], set()).add(b['centen'])
    return uit


def vergelijk(oud, nieuw):
    """Geeft alleen veranderingen die echt in de bron te zien zijn."""
    if deel_gewijzigd(oud['regels'], nieuw['regels']) > STERK_GEWIJZIGD:
        return [{'soort': 'pagina sterk gewijzigd, controleren'}]
    uit = []
    voor, na = _prijzen(oud), _prijzen(nieuw)
    for product in voor.keys() & na.keys():
        if voor[product] != na[product]:
            weg, bij = sorted(voor[product] - na[product]), sorted(na[product] - voor[product])
            een_op_een = len(weg) == len(bij) == 1
            uit.append(
                {
                    'soort': 'prijswijziging' if een_op_een else 'bedragen gewijzigd, controleren',
                    'product': product,
                    'oud': weg,
                    'nieuw': bij,
                }
            )
    # Bedragen die de robot niet begrijpt, meldt hij wel als ze veranderen. Een mens beslist.
    vaag_voor, vaag_na = _prijzen(oud, 'onduidelijk'), _prijzen(nieuw, 'onduidelijk')
    for product in vaag_voor.keys() & vaag_na.keys():
        if vaag_voor[product] != vaag_na[product] and product not in {w['product'] for w in uit}:
            uit.append(
                {
                    'soort': 'bedragen gewijzigd, controleren',
                    'product': product,
                    'oud': sorted(vaag_voor[product] - vaag_na[product]),
                    'nieuw': sorted(vaag_na[product] - vaag_voor[product]),
                }
            )
    oud_aanbod, nieuw_aanbod = set(oud['aanbod']) | voor.keys(), set(nieuw['aanbod']) | na.keys()
    for product in sorted(nieuw_aanbod - oud_aanbod):
        uit.append({'soort': 'nieuw op de pagina', 'product': product, 'nieuw': sorted(na.get(product, ()))})
    for product in sorted(oud_aanbod - nieuw_aanbod):
        uit.append({'soort': 'niet meer op de pagina', 'product': product, 'oud': sorted(voor.get(product, ()))})
    return sorted(uit, key=lambda w: (w['soort'], w['product']))


# ---------- ronde ----------
def lees_lijst():
    ruw = os.environ.get('CONCURRENTEN_JSON', '').strip()
    if not ruw and LIJST.exists():
        ruw = LIJST.read_text(encoding='utf-8')
    return controleer_lijst(json.loads(ruw)['concurrenten']) if ruw else []


def controleer_lijst(lijst):
    """Alleen bureaus met goedgekeurde pagina's doen mee."""
    actief = [c for c in lijst if c.get('goedgekeurd') and c.get('paginas')]
    if len(actief) > MAX_BUREAUS:
        raise SystemExit(f'Te veel bureaus: {len(actief)}, hoogstens {MAX_BUREAUS}.')
    for nummer, c in enumerate(actief, 1):
        if len(c['paginas']) > MAX_PAGINAS:
            raise SystemExit(f"Bureau {nummer} heeft te veel pagina's, hoogstens {MAX_PAGINAS}.")
        if not all(zelfde_site(c['paginas'][0], url) for url in c['paginas']):
            raise SystemExit(f"Bureau {nummer} heeft pagina's op verschillende sites.")
    return actief


def _te_vroeg(vorige, vandaag):
    datum = (vorige or {}).get('geprobeerd')
    return bool(datum) and (dt.date.fromisoformat(vandaag) - dt.date.fromisoformat(datum)).days < MIN_DAGEN


def meet_bureau(bureau, paginas, vandaag, ophaler):
    """Geeft ({url: nieuwe stand}, [wijzigingen]) zonder de oude gegevens aan te passen."""
    standen, wijzigingen, blokkade = {}, [], None
    for url in bureau['paginas']:
        oud = paginas.get(url)
        if _te_vroeg(oud, vandaag):
            continue
        stand = {**(oud or {}), 'naam': bureau['naam'], 'geprobeerd': vandaag}
        try:
            if blokkade:
                raise Geblokkeerd(blokkade)
            meting = lees_pagina(ophaler.pagina(url))
            if not meting['regels']:
                raise NietOpgehaald('geen leesbare tekst')
        except (Geblokkeerd, NietOpgehaald) as fout:
            # De vorige meting blijft staan: een storing is geen verdwenen training.
            stand['status'] = str(fout)
            if isinstance(fout, Geblokkeerd):
                blokkade = str(fout)
        else:
            if oud and 'regels' in oud:
                basis = {'datum': vandaag, 'naam': bureau['naam'], 'url': url, 'label': 'Gezien'}
                wijzigingen += [{**basis, **w} for w in vergelijk(oud, meting)]
            stand.update(meting, status='ok', gemeten=vandaag)
        standen[url] = stand
    return standen, wijzigingen


def ronde(lijst, data, vandaag, maak_ophaler=Ophaler):
    deel = data.setdefault('concurrenten', {'paginas': {}, 'wijzigingen': []})
    with ThreadPoolExecutor(8) as groep:  # verschillende sites tegelijk; per site één voor één
        uitkomsten = list(groep.map(lambda b: meet_bureau(b, deel['paginas'], vandaag, maak_ophaler()), lijst))
    telling = Counter()
    for standen, wijzigingen in uitkomsten:
        deel['paginas'].update(standen)
        deel['wijzigingen'] += wijzigingen
        telling['wijzigingen'] += len(wijzigingen)
        for stand in standen.values():
            telling['gelezen' if stand['status'] == 'ok' else 'mislukt'] += 1
    return telling


def main():
    wachtwoord = os.environ.get('TPI_PW', '')
    if not wachtwoord:
        print('TPI_PW is niet ingesteld; niets gedaan.')
        return 1
    lijst = lees_lijst()
    if not lijst:
        print("Geen goedgekeurde concurrentenpagina's; niets gedaan.")
        return 1
    data = lees_data(wachtwoord)
    telling = ronde(lijst, data, dt.datetime.now(dt.UTC).date().isoformat())
    if telling['gelezen'] + telling['mislukt']:
        data.setdefault('bronnen', {})['Concurrenten'] = {
            'datum': dt.datetime.now(dt.UTC).date().isoformat(),
            'status': f"{telling['gelezen']} pagina's gelezen, {telling['mislukt']} mislukt",
        }
        schrijf_data(wachtwoord, data)
    print(
        f"{len(lijst)} bureaus; {telling['gelezen']} pagina's gelezen, "
        f'{telling["mislukt"]} mislukt, {telling["wijzigingen"]} wijzigingen.'
    )
    # Alles mislukt is een storing: dan geen groen vinkje.
    return 1 if telling['mislukt'] and not telling['gelezen'] else 0


if __name__ == '__main__':
    sys.exit(main())
