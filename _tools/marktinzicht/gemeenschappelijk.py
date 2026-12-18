"""Gedeeld gereedschap: netjes ophalen van openbare pagina's en versleuteld bewaren.

Regels die hier worden afgedwongen:
- robots.txt van de site volgen;
- minstens 5 seconden tussen twee verzoeken aan dezelfde site;
- een eerlijke naam (User-Agent) meesturen;
- bij een blokkade of captcha stoppen met die site, niet eromheen werken;
- gegevens alleen versleuteld opslaan (de opslagplaats is openbaar).

De logboeken van GitHub Actions zijn ook openbaar: print hier nooit namen of adressen.
"""

import base64
import gzip
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path

from cryptography.exceptions import InvalidTag

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ai_zichtbaarheid import CONF as AI_CONF  # noqa: E402, F401
from ai_zichtbaarheid import b64, domein, herken, ontsleutel, versleutel, versleutel_pagina  # noqa: E402, F401

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'TPI' / 'marktinzicht' / 'dashboard' / 'data.enc'
USER_AGENT = 'Verstappe-marktinzicht/1.0 (+https://verstappe.com)'
WACHTTIJD = 5.0
MAX_BYTES = 6_000_000
CONTROLEPAGINA = re.compile(r'(?i)<title>\s*(just a moment|attention required|access denied|een ogenblik)|cf-chl-')


class Geblokkeerd(Exception):
    """De site wil geen robot. Deze ronde niets meer bij deze site ophalen."""


class NietOpgehaald(Exception):
    """Deze pagina lukte nu niet (storing, verwijderd of niet toegestaan)."""


def zelfde_site(a, b):
    def host(url):
        return (urllib.parse.urlsplit(url).hostname or '').removeprefix('www.')

    return host(a) == host(b)


class _AlleenZelfdeSite(urllib.request.HTTPRedirectHandler):
    """Een doorverwijzing naar een andere site volgen we niet: daarvan kennen we de regels niet."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith(('https://', 'http://')) or not zelfde_site(req.full_url, newurl):
            raise NietOpgehaald('doorverwezen naar een andere site')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def haal_via_internet(url):
    """Geeft (statuscode, tekst). Een foutcode van de site is geen uitzondering."""
    if not url.startswith(('https://', 'http://')):
        raise NietOpgehaald('geen webadres')
    verzoek = urllib.request.Request(url, headers={'User-Agent': USER_AGENT, 'Accept-Language': 'nl'})  # noqa: S310
    try:
        with urllib.request.build_opener(_AlleenZelfdeSite).open(verzoek, timeout=40) as antwoord:
            return antwoord.status, antwoord.read(MAX_BYTES).decode('utf-8', 'replace')
    except urllib.error.HTTPError as fout:
        return fout.code, ''
    except (OSError, ValueError) as fout:
        raise NietOpgehaald(type(fout).__name__) from fout


class Ophaler:
    """Haalt pagina's van één site op, met de regels van die site."""

    def __init__(self, haal=haal_via_internet, slaap=time.sleep, klok=time.monotonic):
        self._haal, self._slaap, self._klok = haal, slaap, klok
        self._robots = None
        self._vorige = None
        self._wacht = WACHTTIJD

    def _verzoek(self, url):
        if self._vorige is not None:
            rest = self._wacht - (self._klok() - self._vorige)
            if rest > 0:
                self._slaap(rest)
        try:
            return self._haal(url)
        finally:
            self._vorige = self._klok()

    def _lees_robots(self, url):
        deel = urllib.parse.urlsplit(url)
        status, tekst = self._verzoek(f'{deel.scheme}://{deel.netloc}/robots.txt')
        if status in (401, 403, 429):
            raise Geblokkeerd(f'robots.txt geweigerd (code {status})')
        if status >= 500:
            raise NietOpgehaald(f'robots.txt onbereikbaar (code {status})')
        regels = urllib.robotparser.RobotFileParser()
        regels.parse(tekst.splitlines() if status == 200 else [])
        self._wacht = max(WACHTTIJD, float(regels.crawl_delay(USER_AGENT) or 0))
        self._robots = regels

    def pagina(self, url):
        if self._robots is None:
            self._lees_robots(url)
        if not self._robots.can_fetch(USER_AGENT, url):
            raise NietOpgehaald('niet toegestaan door robots.txt')
        status, tekst = self._verzoek(url)
        if status in (401, 403, 429) or CONTROLEPAGINA.search(tekst[:20000]):
            raise Geblokkeerd(f'site weigert de robot (code {status})')
        if status != 200:
            raise NietOpgehaald(f'code {status}')
        return tekst


def lees_data(wachtwoord, pad=DATA):
    """Leest de versleutelde metingen. Een verkeerd wachtwoord stopt alles, zodat niets wordt overschreven."""
    if not pad.exists():
        return {}
    pakket = json.loads(pad.read_text(encoding='utf-8'))
    try:
        ruw = ontsleutel(wachtwoord, *(base64.b64decode(pakket[k]) for k in ('salt', 'iv', 'ct')))
    except InvalidTag:
        raise SystemExit('TPI_PW past niet bij de opgeslagen gegevens. Er is niets gewijzigd.') from None
    return json.loads(gzip.decompress(ruw))


def schrijf_data(wachtwoord, data, pad=DATA):
    if not wachtwoord:
        raise ValueError('Zonder wachtwoord wordt er niets opgeslagen.')
    ruw = gzip.compress(json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode())
    salt, iv, ct = versleutel(wachtwoord, ruw)
    pad.parent.mkdir(parents=True, exist_ok=True)
    tijdelijk = pad.with_suffix('.tmp')
    tijdelijk.write_text(json.dumps({'salt': b64(salt), 'iv': b64(iv), 'ct': b64(ct)}), encoding='utf-8')
    tijdelijk.replace(pad)
