"""Eigen site: hoe wordt torpstra.nl gevonden in Google en Bing?

Google Search Console, via een serviceaccount dat alleen mag lezen:
- zoekwoorden en pagina's van de laatste 28 dagen, vergeleken met de 28 dagen ervoor (alleen Nederland);
- de totalen per dag, de eerste keer zo ver terug als Google bewaart (ongeveer 16 maanden);
- merk en niet-merk (zoekt iemand op de naam, of vindt hij TPI via een onderwerp?);
- vertoningen en kliks in de AI-functies van Google Zoeken (Google meet dit vanaf 18-05-2026).
Bing Webmaster Tools, via een API-sleutel: zoekwoorden en totalen per dag.

Elke week één keer. Het logboek is openbaar: hier wordt nooit een zoekwoord of sleutel geprint.
Nodig: TPI_PW, GOOGLE_SA_JSON en/of BING_API_KEY. Ontbreekt er een, dan slaat de robot die bron over.

Proef zonder iets op te slaan (print alleen aantallen):  eigen_site.py --proef
Lokaal leest de proef de Google-sleutel uit C:\\TPI-data\\google-sleutel.json.
"""

import base64
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from gemeenschappelijk import USER_AGENT, lees_data, schrijf_data

DOMEIN = 'torpstra.nl'
LAND = 'NLD'
DAGEN = 28
HISTORIE_DAGEN = 486  # ongeveer 16 maanden: zo ver gaat Search Console terug
BIJWERK_DAGEN = 40  # daarna alleen de laatste weken opnieuw; Google past soms nog cijfers aan
MIN_DAGEN = 6
MAX_ZOEKWOORDEN = 1000
MAX_PAGINAS = 300
PER_PAGINA = 25_000  # het maximum per verzoek bij Search Console
LOKALE_SLEUTEL = Path('C:/TPI-data/google-sleutel.json')
SCOPE = 'https://www.googleapis.com/auth/webmasters.readonly'
TOKEN_URL = 'https://oauth2.googleapis.com/token'
GSC = 'https://www.googleapis.com/webmasters/v3'
BING = 'https://ssl.bing.com/webmaster/api.svc/json'
GOOGLE, BING_NAAM = 'Google Search Console', 'Bing Webmaster Tools'


class BronFout(Exception):
    """De bron gaf geen bruikbaar antwoord. De tekst bevat nooit een sleutel of zoekwoord."""


class GeenToegang(BronFout):
    """Het robot-account mag (nog) niet bij de cijfers van de site."""


def via_internet(url, data=None, kop=None):
    verzoek = urllib.request.Request(url, data=data, headers={'User-Agent': USER_AGENT, **(kop or {})})  # noqa: S310
    try:
        with urllib.request.urlopen(verzoek, timeout=90) as antwoord:  # noqa: S310  vaste https-adressen
            return json.load(antwoord)
    except urllib.error.HTTPError as fout:
        if fout.code in (401, 403):
            raise GeenToegang(f'code {fout.code}') from None
        raise BronFout(f'code {fout.code}') from None
    except (OSError, ValueError) as fout:
        raise BronFout(type(fout).__name__) from None


def iso(d):
    return d.isoformat()


def eigen_host(url, domein=DOMEIN):
    """Hoort dit adres (of deze domeinproperty) bij de eigen site?"""
    if url.startswith('sc-domain:'):
        return url.removeprefix('sc-domain:').strip('/').lower() == domein
    return (urllib.parse.urlsplit(url).hostname or '').lower().removeprefix('www.') == domein


def cijfers(kliks, vertoningen, positie=None):
    return {'kliks': int(kliks), 'vertoningen': int(vertoningen), 'positie': positie}


def recent(deel, vandaag):
    laatst = deel.get('laatst')
    return bool(laatst) and (dt.date.fromisoformat(vandaag) - dt.date.fromisoformat(laatst)).days < MIN_DAGEN


# ---------- Google Search Console ----------
def b64url(ruw):
    return base64.urlsafe_b64encode(ruw).rstrip(b'=').decode()


def maak_jwt(sa, nu):
    """Een ondertekend verzoek om een toegangsbewijs (RS256), zoals Google het voorschrijft."""
    kop = {'alg': 'RS256', 'typ': 'JWT'}
    if sa.get('private_key_id'):
        kop['kid'] = sa['private_key_id']
    claims = {'iss': sa['client_email'], 'scope': SCOPE, 'aud': TOKEN_URL, 'iat': nu, 'exp': nu + 3600}
    inhoud = '.'.join(b64url(json.dumps(x, separators=(',', ':')).encode()) for x in (kop, claims))
    sleutel = serialization.load_pem_private_key(sa['private_key'].encode(), password=None)
    return inhoud + '.' + b64url(sleutel.sign(inhoud.encode(), padding.PKCS1v15(), hashes.SHA256()))


def lees_sa(ruw):
    try:
        sa = json.loads(ruw)
        if sa.get('type') != 'service_account' or not sa.get('client_email') or not sa.get('private_key'):
            raise ValueError
        serialization.load_pem_private_key(sa['private_key'].encode(), password=None)
    except (ValueError, TypeError, AttributeError):
        raise BronFout('de Google-sleutel is geen geldige serviceaccount-sleutel') from None
    return sa


class SearchConsole:
    def __init__(self, sa, haal=via_internet, klok=time.time):
        self._sa, self._haal, self._klok, self._token = sa, haal, klok, None

    def _kop(self):
        if not self._token:
            body = urllib.parse.urlencode(
                {
                    'grant_type': 'urn:ietf:params:oauth:grant-type:jwt-bearer',
                    'assertion': maak_jwt(self._sa, int(self._klok())),
                }
            ).encode()
            antwoord = self._haal(TOKEN_URL, body, {'Content-Type': 'application/x-www-form-urlencoded'})
            self._token = antwoord.get('access_token')
            if not self._token:
                raise BronFout('geen toegangsbewijs van Google ontvangen')
        return {'Authorization': f'Bearer {self._token}'}

    def sites(self):
        return self._haal(f'{GSC}/sites', None, self._kop()).get('siteEntry') or []

    def vraag(self, site, **body):
        """Alle rijen van één vraag, zo nodig in delen van 25.000."""
        url = f'{GSC}/sites/{urllib.parse.quote(site, safe="")}/searchAnalytics/query'
        rijen, start = [], 0
        while True:
            verzoek = json.dumps({**body, 'rowLimit': PER_PAGINA, 'startRow': start}).encode()
            nieuw = self._haal(url, verzoek, {**self._kop(), 'Content-Type': 'application/json'}).get('rows') or []
            rijen += nieuw
            if len(nieuw) < PER_PAGINA or start >= 3 * PER_PAGINA:
                return rijen
            start += PER_PAGINA


def kies_site(sites, domein=DOMEIN):
    """Liefst de domeinproperty: die bevat alle varianten (www, http en https)."""
    bruikbaar = [
        s['siteUrl']
        for s in sites
        if s.get('permissionLevel') != 'siteUnverifiedUser' and eigen_host(s.get('siteUrl', ''), domein)
    ]
    volgorde = sorted(bruikbaar, key=lambda u: (not u.startswith('sc-domain:'), not u.startswith('https'), 'www.' in u))
    return volgorde[0] if volgorde else None


def rij_cijfers(rij, met_positie=True):
    positie = round(rij['position'], 1) if met_positie and rij.get('position') else None
    return cijfers(rij.get('clicks', 0), rij.get('impressions', 0), positie)


def samenvoegen(nu, vorig, limiet, met_positie=True):
    """De grootste (naar vertoningen) met de cijfers van de vorige periode erbij."""
    oud = {r['keys'][0]: rij_cijfers(r, met_positie) for r in vorig}
    top = sorted(nu, key=lambda r: (-r.get('impressions', 0), -r.get('clicks', 0), r['keys'][0]))[:limiet]
    return [{'naam': r['keys'][0], **rij_cijfers(r, met_positie), 'vorig': oud.get(r['keys'][0])} for r in top]


def totaal(rijen, met_positie=True):
    return rij_cijfers(rijen[0], met_positie) if rijen else cijfers(0, 0)


def google_ronde(bron, data, vandaag):
    deel = data.setdefault('eigen_site', {}).setdefault('google', {})
    if recent(deel, vandaag):
        return 'deze week al gemeten', 0
    site = kies_site(bron.sites())
    if not site:
        raise GeenToegang('de site is nog niet gedeeld met het robot-account')
    land = [{'groupType': 'and', 'filters': [{'dimension': 'country', 'operator': 'equals', 'expression': LAND}]}]
    v = dt.date.fromisoformat(vandaag)

    def vraag(van, tot, **extra):
        return bron.vraag(site, startDate=iso(van), endDate=iso(tot), dimensionFilterGroups=land, **extra)

    # Google is een paar dagen achter; de laatste dag met cijfers is het eind van de periode.
    kort = vraag(v - dt.timedelta(days=14), v, dimensions=['date'])
    eind = max((dt.date.fromisoformat(r['keys'][0]) for r in kort), default=v - dt.timedelta(days=3))
    nu = (eind - dt.timedelta(days=DAGEN - 1), eind)
    vorig = (eind - dt.timedelta(days=2 * DAGEN - 1), eind - dt.timedelta(days=DAGEN))
    terug = BIJWERK_DAGEN if deel.get('dagen') else HISTORIE_DAGEN
    dagen = vraag(eind - dt.timedelta(days=terug), eind, dimensions=['date'])
    zoek_nu, zoek_vorig = vraag(*nu, dimensions=['query']), vraag(*vorig, dimensions=['query'])
    pag_nu, pag_vorig = vraag(*nu, dimensions=['page']), vraag(*vorig, dimensions=['page'])
    uit = {
        'site': site,
        'laatst': vandaag,
        'periode': [iso(nu[0]), iso(nu[1])],
        'vorige_periode': [iso(vorig[0]), iso(vorig[1])],
        'totaal': totaal(vraag(*nu)),
        'vorig': totaal(vraag(*vorig)),
        'dagen': {**deel.get('dagen', {}), **{r['keys'][0]: [int(r['clicks']), int(r['impressions'])] for r in dagen}},
        'zoekwoorden': samenvoegen(zoek_nu, zoek_vorig, MAX_ZOEKWOORDEN),
        'paginas': samenvoegen(pag_nu, pag_vorig, MAX_PAGINAS),
    }
    # Extra onderdelen: lukt er een niet, dan blijft de rest gewoon staan.
    mislukt = 0

    def probeer(maak):
        nonlocal mislukt
        try:
            return maak()
        except GeenToegang:
            raise
        except BronFout:
            mislukt += 1
            return None

    uit['apparaten'] = probeer(lambda: samenvoegen(vraag(*nu, dimensions=['device']), [], 10))
    uit['merk'] = probeer(
        lambda: samenvoegen(
            vraag(*nu, dimensions=['brandedClassification']), vraag(*vorig, dimensions=['brandedClassification']), 5
        )
    )
    ai = {'scope': 'generativeAi'}
    uit['ai'] = probeer(
        lambda: {
            'totaal': totaal(vraag(*nu, **ai), False),
            'vorig': totaal(vraag(*vorig, **ai), False),
            'paginas': samenvoegen(vraag(*nu, dimensions=['page'], **ai), [], 50, False),
        }
    )
    if uit['ai'] is not None:
        uit['ai']['zoekwoorden'] = probeer(lambda: samenvoegen(vraag(*nu, dimensions=['query'], **ai), [], 200, False))
    uit['weken'] = {**deel.get('weken', {}), vandaag: uit['totaal']}
    deel.clear()
    deel.update(uit)
    status = f"{len(uit['zoekwoorden'])} zoekwoorden en {len(uit['paginas'])} pagina's opgehaald"
    return status + (f'; {mislukt} extra onderdelen niet beschikbaar' if mislukt else ''), mislukt


# ---------- Bing Webmaster Tools ----------
class Bing:
    def __init__(self, sleutel, haal=via_internet):
        self._sleutel, self._haal = sleutel, haal

    def _vraag(self, methode, **params):
        url = f'{BING}/{methode}?' + urllib.parse.urlencode({**params, 'apikey': self._sleutel})
        antwoord = self._haal(url, None, {'Accept': 'application/json'})
        if not isinstance(antwoord, dict) or not isinstance(antwoord.get('d'), list):
            raise BronFout('onverwacht antwoord van Bing')
        return antwoord['d']

    def sites(self):
        return self._vraag('GetUserSites')

    def zoekwoorden(self, site):
        return self._vraag('GetQueryStats', siteUrl=site)

    def paginas(self, site):
        return self._vraag('GetPageStats', siteUrl=site)

    def verkeer(self, site):
        return self._vraag('GetRankAndTrafficStats', siteUrl=site)


def bing_datum(waarde):
    """Bing schrijft '/Date(1316156400000-0700)/': milliseconden sinds 1970 (UTC)."""
    gevonden = re.search(r'\((-?\d+)', str(waarde))
    return dt.datetime.fromtimestamp(int(gevonden[1]) / 1000, dt.UTC).date() if gevonden else None


def bing_optellen(rijen, van, tot, sleutel):
    per = {}
    for r in rijen:
        d = bing_datum(r.get('Date'))
        naam = str(r.get(sleutel) or '')
        if not d or not naam or not van <= d <= tot:
            continue
        x = per.setdefault(naam, {'kliks': 0, 'vertoningen': 0, 'som': 0.0, 'gewicht': 0})
        vert, pos = int(r.get('Impressions') or 0), float(r.get('AvgImpressionPosition') or 0)
        x['kliks'] += int(r.get('Clicks') or 0)
        x['vertoningen'] += vert
        if pos > 0 and vert:
            x['som'] += pos * vert
            x['gewicht'] += vert
    return {
        n: cijfers(x['kliks'], x['vertoningen'], round(x['som'] / x['gewicht'], 1) if x['gewicht'] else None)
        for n, x in per.items()
    }


def bing_lijst(rijen, eind, sleutel, limiet):
    nu = bing_optellen(rijen, eind - dt.timedelta(days=DAGEN - 1), eind, sleutel)
    vorig = bing_optellen(rijen, eind - dt.timedelta(days=2 * DAGEN - 1), eind - dt.timedelta(days=DAGEN), sleutel)
    top = sorted(nu.items(), key=lambda p: (-p[1]['vertoningen'], -p[1]['kliks'], p[0]))[:limiet]
    return [{'naam': n, **c, 'vorig': vorig.get(n)} for n, c in top]


def bing_site(bron):
    sites = [str(s.get('Url') or '') for s in bron.sites()]
    eigen = sorted((u for u in sites if eigen_host(u)), key=lambda u: (not u.startswith('https'), 'www.' in u))
    if not eigen:
        raise GeenToegang('de site staat niet in het Bing-account')
    return eigen[0]


def bing_ronde(bron, data, vandaag):
    deel = data.setdefault('eigen_site', {}).setdefault('bing', {})
    if recent(deel, vandaag):
        return 'deze week al gemeten', 0
    site = bing_site(bron)
    verkeer = bron.verkeer(site)
    zoek = bron.zoekwoorden(site)
    datums = [d for d in (bing_datum(r.get('Date')) for r in verkeer + zoek) if d]
    eind = max(datums, default=dt.date.fromisoformat(vandaag))
    dagen = {}
    for r in verkeer:
        d = bing_datum(r.get('Date'))
        if d:
            dagen[iso(d)] = [int(r.get('Clicks') or 0), int(r.get('Impressions') or 0)]

    def periode_totaal(van, tot):
        rij = [w for d, w in dagen.items() if iso(van) <= d <= iso(tot)]
        return cijfers(sum(w[0] for w in rij), sum(w[1] for w in rij))

    mislukt = 0
    try:
        paginas = bing_lijst(bron.paginas(site), eind, 'Query', MAX_PAGINAS)
    except GeenToegang:
        raise
    except BronFout:
        paginas, mislukt = None, 1
    uit = {
        'site': site,
        'laatst': vandaag,
        'periode': [iso(eind - dt.timedelta(days=DAGEN - 1)), iso(eind)],
        'totaal': periode_totaal(eind - dt.timedelta(days=DAGEN - 1), eind),
        'vorig': periode_totaal(eind - dt.timedelta(days=2 * DAGEN - 1), eind - dt.timedelta(days=DAGEN)),
        'dagen': {**deel.get('dagen', {}), **dagen},
        'zoekwoorden': bing_lijst(zoek, eind, 'Query', MAX_ZOEKWOORDEN),
        'paginas': paginas,
    }
    deel.clear()
    deel.update(uit)
    return f'{len(uit["zoekwoorden"])} zoekwoorden opgehaald', mislukt


# ---------- starten ----------
def google_sleutel(proef=False):
    ruw = os.environ.get('GOOGLE_SA_JSON', '').strip()
    if not ruw and proef and LOKALE_SLEUTEL.exists():
        ruw = LOKALE_SLEUTEL.read_text(encoding='utf-8')
    return ruw


def proef(google_haal=via_internet, bing_haal=via_internet):
    """Controleert de sleutels en de toegang. Print alleen aantallen en ja/nee."""
    ruw, bing_sleutel = google_sleutel(proef=True), os.environ.get('BING_API_KEY', '').strip()
    if ruw:
        try:
            sc = SearchConsole(lees_sa(ruw), google_haal)
            sites = sc.sites()
            print(f'Google: sleutel werkt. Sites voor het robot-account: {len(sites)}.')
            print(f'Google: eigen site gevonden: {"ja" if kies_site(sites) else "nee (nog niet gedeeld)"}.')
        except BronFout as fout:
            print(f'Google: {type(fout).__name__}: {fout}.')
    else:
        print('Google: geen sleutel gevonden.')
    if bing_sleutel:
        try:
            bing_site(Bing(bing_sleutel, bing_haal))
            print('Bing: sleutel werkt en de eigen site is gevonden.')
        except BronFout as fout:
            print(f'Bing: {type(fout).__name__}: {fout}.')
    else:
        print('Bing: geen sleutel gevonden.')
    return 0


def meet(naam, geheim, maak_bron, ronde, data, vandaag):
    """Geeft (status, gelukt). Wachten op toegang is geen fout: dat ligt buiten de robot."""
    if not geheim:
        return 'niet ingesteld', True
    try:
        status, _ = ronde(maak_bron(geheim), data, vandaag)
    except GeenToegang as fout:
        return f'wacht op toegang: {fout}', True
    except BronFout as fout:
        return f'mislukt: {fout}', False
    return status, True


def main():
    if '--proef' in sys.argv:
        return proef()
    wachtwoord = os.environ.get('TPI_PW', '')
    if not wachtwoord:
        print('TPI_PW is niet ingesteld; niets gedaan.')
        return 1
    data = lees_data(wachtwoord)
    vandaag = dt.datetime.now(dt.UTC).date().isoformat()
    goed = True
    bronnen = (
        (GOOGLE, google_sleutel(), lambda g: SearchConsole(lees_sa(g)), google_ronde),
        (BING_NAAM, os.environ.get('BING_API_KEY', '').strip(), Bing, bing_ronde),
    )
    for naam, geheim, maak, ronde in bronnen:
        status, gelukt = meet(naam, geheim, maak, ronde, data, vandaag)
        goed &= gelukt
        data.setdefault('bronnen', {})[naam] = {'datum': vandaag, 'status': status}
        print(f'{naam}: {status}.')
    schrijf_data(wachtwoord, data)
    return 0 if goed else 1


if __name__ == '__main__':
    sys.exit(main())
