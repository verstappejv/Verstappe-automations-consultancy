"""Eigen site (Search Console en Bing) met nepantwoorden: inloggen, kiezen, optellen en fouten."""

import base64
import datetime as dt
import json

import eigen_site as e
import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

VANDAAG = '2030-06-10'
SLEUTEL = rsa.generate_private_key(public_exponent=65537, key_size=2048)
SA = {
    'type': 'service_account',
    'client_email': 'robot@proef.iam.gserviceaccount.com',
    'private_key_id': 'abc',
    'private_key': SLEUTEL.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    ).decode(),
}


def ontb64(tekst):
    return base64.urlsafe_b64decode(tekst + '=' * (-len(tekst) % 4))


def test_jwt_is_goed_ondertekend():
    kop, claims, handtekening = e.maak_jwt(SA, 1_000).split('.')
    assert json.loads(ontb64(kop)) == {'alg': 'RS256', 'typ': 'JWT', 'kid': 'abc'}
    inhoud = json.loads(ontb64(claims))
    assert inhoud == {
        'iss': SA['client_email'],
        'scope': 'https://www.googleapis.com/auth/webmasters.readonly',
        'aud': 'https://oauth2.googleapis.com/token',
        'iat': 1_000,
        'exp': 4_600,
    }
    SLEUTEL.public_key().verify(ontb64(handtekening), f'{kop}.{claims}'.encode(), padding.PKCS1v15(), hashes.SHA256())


@pytest.mark.parametrize('ruw', ['geen json', '{"type": "service_account"}', json.dumps({**SA, 'private_key': 'x'})])
def test_ongeldige_sleutel_geeft_nette_fout(ruw):
    with pytest.raises(e.BronFout, match='geen geldige'):
        e.lees_sa(ruw)


def test_kiest_de_eigen_domeinproperty():
    sites = [
        {'siteUrl': 'https://www.torpstra.nl/', 'permissionLevel': 'siteRestrictedUser'},
        {'siteUrl': 'sc-domain:torpstra.nl', 'permissionLevel': 'siteRestrictedUser'},
        {'siteUrl': 'sc-domain:niettorpstra.nl', 'permissionLevel': 'siteOwner'},
    ]
    assert e.kies_site(sites) == 'sc-domain:torpstra.nl'
    assert e.kies_site(sites[:1]) == 'https://www.torpstra.nl/'
    assert e.kies_site([{'siteUrl': 'sc-domain:torpstra.nl', 'permissionLevel': 'siteUnverifiedUser'}]) is None
    assert e.kies_site(sites[2:]) is None


def rij(sleutel, kliks, vert, pos=5.0):
    return {'keys': [sleutel], 'clicks': kliks, 'impressions': vert, 'ctr': 0, 'position': pos}


class NepGoogle:
    """Beantwoordt verzoeken zoals Search Console, op basis van de gevraagde onderdelen."""

    def __init__(self, sites=None, ai_fout=False, eind='2030-06-07'):
        self.sites = (
            [{'siteUrl': 'sc-domain:torpstra.nl', 'permissionLevel': 'siteRestrictedUser'}] if sites is None else sites
        )
        self.ai_fout, self.eind, self.verzoeken, self.tokens = ai_fout, eind, [], 0

    def __call__(self, url, data=None, kop=None):
        if url == e.TOKEN_URL:
            self.tokens += 1
            assert b'jwt-bearer' in data
            return {'access_token': 'tok'}
        assert kop['Authorization'] == 'Bearer tok'
        if url.endswith('/sites'):
            return {'siteEntry': self.sites}
        assert '/sites/sc-domain%3Atorpstra.nl/searchAnalytics/query' in url
        body = json.loads(data)
        self.verzoeken.append(body)
        assert body['dimensionFilterGroups'][0]['filters'][0]['expression'] == 'NLD'
        if body.get('scope') == 'generativeAi' and self.ai_fout:
            raise e.BronFout('code 400')
        dims, nu = body.get('dimensions', []), body['startDate'] > '2030-05-01'
        if dims == ['date']:
            start = dt.date.fromisoformat(body['startDate'])
            dagen = (dt.date.fromisoformat(self.eind) - start).days + 1
            return {'rows': [rij((start + dt.timedelta(days=i)).isoformat(), 2, 50) for i in range(dagen)]}
        if dims == ['query']:
            if nu:
                return {'rows': [rij('lean training', 5, 300, 8.25), rij('nieuw woord', 1, 40, 3.0)]}
            return {'rows': [rij('lean training', 2, 100, 11.0)]}
        if dims == ['page']:
            return {'rows': [rij('https://torpstra.nl/a', 3, 90)]}
        if dims == ['brandedClassification']:
            return {'rows': [rij('BRANDED', 1, 2), rij('NON_BRANDED', 3, 4)]}
        if dims == ['device']:
            return {'rows': [rij('MOBILE', 1, 2)]}
        return {'rows': [rij('', 60 if nu else 40, 2000 if nu else 1500, 9.0)]}


def test_google_ronde_haalt_alles_op():
    nep, data = NepGoogle(), {}
    status, mislukt = e.google_ronde(e.SearchConsole(SA, nep, lambda: 1_000), data, VANDAAG)
    g = data['eigen_site']['google']
    assert (status, mislukt) == ("2 zoekwoorden en 1 pagina's opgehaald", 0)
    assert nep.tokens == 1
    assert g['periode'] == ['2030-05-11', '2030-06-07']
    assert g['vorige_periode'] == ['2030-04-13', '2030-05-10']
    assert g['totaal'] == {'kliks': 60, 'vertoningen': 2000, 'positie': 9.0}
    assert g['vorig']['kliks'] == 40
    assert g['zoekwoorden'][0] == {
        'naam': 'lean training',
        'kliks': 5,
        'vertoningen': 300,
        'positie': 8.2,
        'vorig': {'kliks': 2, 'vertoningen': 100, 'positie': 11.0},
    }
    assert g['zoekwoorden'][1]['vorig'] is None
    assert len(g['dagen']) == e.HISTORIE_DAGEN + 1
    assert g['ai']['totaal'] == {'kliks': 60, 'vertoningen': 2000, 'positie': None}
    assert [m['naam'] for m in g['merk']] == ['NON_BRANDED', 'BRANDED']
    assert list(g['weken']) == [VANDAAG]


def test_tweede_week_haalt_alleen_recente_dagen_en_bewaart_historie():
    data = {}
    e.google_ronde(e.SearchConsole(SA, NepGoogle()), data, VANDAAG)
    assert e.google_ronde(e.SearchConsole(SA, NepGoogle()), data, '2030-06-12')[0] == 'deze week al gemeten'
    nep = NepGoogle(eind='2030-06-14')
    e.google_ronde(e.SearchConsole(SA, nep), data, '2030-06-17')
    datum_vragen = [v for v in nep.verzoeken if v.get('dimensions') == ['date']]
    assert datum_vragen[1]['startDate'] == '2030-05-05'
    g = data['eigen_site']['google']
    assert len(g['dagen']) == e.HISTORIE_DAGEN + 8
    assert list(g['weken']) == [VANDAAG, '2030-06-17']


def test_zonder_toegang_wacht_de_robot():
    data = {}
    with pytest.raises(e.GeenToegang):
        e.google_ronde(e.SearchConsole(SA, NepGoogle(sites=[])), data, VANDAAG)
    assert 'laatst' not in data['eigen_site']['google']


def test_mislukt_extra_onderdeel_laat_de_rest_staan():
    data = {}
    status, mislukt = e.google_ronde(e.SearchConsole(SA, NepGoogle(ai_fout=True)), data, VANDAAG)
    assert mislukt == 1
    assert 'extra onderdelen niet beschikbaar' in status
    assert data['eigen_site']['google']['ai'] is None
    assert data['eigen_site']['google']['merk']


def ms(datum):
    d = dt.datetime.fromisoformat(datum).replace(tzinfo=dt.UTC)
    return f'/Date({int(d.timestamp() * 1000) + 7 * 3600 * 1000}-0700)/'


def test_bing_datum():
    assert e.bing_datum('/Date(1316156400000-0700)/') == dt.date(2011, 9, 16)
    assert e.bing_datum(None) is None


class NepBing:
    def __init__(self, sites=('https://www.torpstra.nl/', 'https://ander.example/')):
        self.sites, self.urls = sites, []

    def __call__(self, url, data=None, kop=None):
        self.urls.append(url)
        methode = url.split('/json/')[1].split('?')[0]
        if methode == 'GetUserSites':
            return {'d': [{'Url': s, 'IsVerified': True} for s in self.sites]}
        if methode == 'GetRankAndTrafficStats':
            return {'d': [{'Date': ms(f'2030-06-{d:02d}'), 'Clicks': 1, 'Impressions': 10} for d in range(1, 8)]}
        if methode == 'GetPageStats':
            raise e.BronFout('code 500')
        return {
            'd': [
                {'Query': 'lean', 'Date': ms('2030-06-03'), 'Clicks': 2, 'Impressions': 30, 'AvgImpressionPosition': 4},
                {'Query': 'lean', 'Date': ms('2030-05-27'), 'Clicks': 1, 'Impressions': 10, 'AvgImpressionPosition': 8},
                {'Query': 'lean', 'Date': ms('2030-04-20'), 'Clicks': 1, 'Impressions': 5, 'AvgImpressionPosition': -1},
                {'Query': 'oud', 'Date': ms('2030-01-01'), 'Clicks': 9, 'Impressions': 99},
            ]
        }


def test_bing_ronde_telt_op_per_periode():
    nep, data = NepBing(), {}
    status, mislukt = e.bing_ronde(e.Bing('geheim', nep), data, VANDAAG)
    b = data['eigen_site']['bing']
    assert (status, mislukt) == ('1 zoekwoorden opgehaald', 1)
    assert b['site'] == 'https://www.torpstra.nl/'
    assert b['periode'] == ['2030-05-11', '2030-06-07']
    assert b['totaal'] == {'kliks': 7, 'vertoningen': 70, 'positie': None}
    assert b['zoekwoorden'] == [
        {
            'naam': 'lean',
            'kliks': 3,
            'vertoningen': 40,
            'positie': 5.0,
            'vorig': {'kliks': 1, 'vertoningen': 5, 'positie': None},
        }
    ]
    assert b['paginas'] is None
    assert all('apikey=geheim' in u for u in nep.urls)


def test_bing_zonder_eigen_site():
    with pytest.raises(e.GeenToegang):
        e.bing_ronde(e.Bing('geheim', NepBing(sites=('https://ander.example/',))), {}, VANDAAG)


def test_bing_onverwacht_antwoord():
    with pytest.raises(e.BronFout, match='onverwacht'):
        e.Bing('geheim', lambda *a: {'fout': 1}).sites()


def test_meet_maakt_onderscheid_tussen_wachten_en_mislukken():
    def ronde_met(fout):
        def ronde(bron, data, vandaag):
            raise fout

        return ronde

    assert e.meet('x', '', None, None, {}, VANDAAG) == ('niet ingesteld', True)
    status, goed = e.meet('x', 'g', lambda g: g, ronde_met(e.GeenToegang('nog niet gedeeld')), {}, VANDAAG)
    assert (status, goed) == ('wacht op toegang: nog niet gedeeld', True)
    assert e.meet('x', 'g', lambda g: g, ronde_met(e.BronFout('code 500')), {}, VANDAAG) == ('mislukt: code 500', False)


def test_main_zonder_sleutels_slaat_status_op(monkeypatch, tmp_path, capsys):
    opgeslagen = {}
    monkeypatch.setenv('TPI_PW', 'pw')
    monkeypatch.delenv('GOOGLE_SA_JSON', raising=False)
    monkeypatch.delenv('BING_API_KEY', raising=False)
    monkeypatch.setattr(e, 'lees_data', lambda pw: {})
    monkeypatch.setattr(e, 'schrijf_data', lambda pw, data: opgeslagen.update(data))
    monkeypatch.setattr(e.sys, 'argv', ['eigen_site.py'])
    assert e.main() == 0
    assert opgeslagen['bronnen'][e.GOOGLE]['status'] == 'niet ingesteld'
    assert 'niet ingesteld' in capsys.readouterr().out


def test_proef_print_geen_zoekwoorden_of_sleutel(monkeypatch, capsys):
    monkeypatch.setenv('GOOGLE_SA_JSON', json.dumps(SA))
    monkeypatch.setenv('BING_API_KEY', 'geheim')
    e.proef(NepGoogle(), NepBing())
    uit = capsys.readouterr().out
    assert 'eigen site gevonden: ja' in uit
    assert 'Bing: sleutel werkt' in uit
    assert 'geheim' not in uit
    assert 'torpstra' not in uit
