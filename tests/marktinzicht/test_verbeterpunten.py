"""Verbeterpunten: alleen advies als de cijfers het laten zien, in de goede volgorde en veilig weergegeven."""

import verbeterpunten as v

VANDAAG = '2030-06-10'


def z(naam, kliks, vert, pos=None):
    return {'naam': naam, 'kliks': kliks, 'vertoningen': vert, 'positie': pos, 'vorig': None}


def c(kliks, vert):
    return {'kliks': kliks, 'vertoningen': vert, 'positie': None}


def google(**extra):
    return {'totaal': c(100, 5000), 'zoekwoorden': [], **extra}


def titels(data):
    return [p['titel'] for p in v.bepaal(data, VANDAAG)]


def test_zonder_gegevens_geen_advies():
    assert v.bepaal({}, VANDAAG) == []
    assert 'te weinig metingen' in v.bouw({}, VANDAAG)


def test_net_niet_bovenaan():
    g = google(zoekwoorden=[z('lean training', 3, 250, 7.0), z('top', 50, 400, 1.5), z('klein', 0, 5, 8.0)])
    p = v.net_niet_bovenaan(g)
    assert p['prioriteit'] == 'Hoog'
    assert '1 zoekwoord staat' in p['bevinding'] and '"lean training" op plek 7,0' in p['bevinding']
    assert v.net_niet_bovenaan(google(zoekwoorden=[z('top', 50, 400, 1.5)])) is None


def test_weinig_kliks_bovenaan():
    assert v.weinig_kliks_bovenaan(google(zoekwoorden=[z('a', 1, 100, 2.0)]))['prioriteit'] == 'Middel'
    assert v.weinig_kliks_bovenaan(google(zoekwoorden=[z('a', 20, 100, 2.0)])) is None


def test_afhankelijk_van_naam():
    merk = [z('BRANDED', 80, 100), z('NON_BRANDED', 20, 900)]
    p = v.afhankelijk_van_naam(google(merk=merk))
    assert p['prioriteit'] == 'Hoog' and '80%' in p['bevinding']
    assert v.afhankelijk_van_naam(google(merk=[z('BRANDED', 20, 100), z('NON_BRANDED', 80, 900)])) is None
    assert v.afhankelijk_van_naam(google(merk=[z('BRANDED', 5, 10), z('NON_BRANDED', 1, 9)])) is None


def test_onderwerpen_zonder_tpi():
    trends = {
        'termen': {
            'lean training': {'score': 2.0, 'verschil': 10, 'trend': 'stabiel'},
            'six sigma': {'score': 1.0, 'verschil': 30, 'trend': 'stijgend'},
            'klein': {'score': 0.1, 'verschil': 0, 'trend': 'stabiel'},
            'daalt': {'score': 3.0, 'verschil': -40, 'trend': 'dalend'},
        }
    }
    p = v.onderwerpen_zonder_tpi(google(zoekwoorden=[z('lean training online', 1, 10, 5.0)]), trends)
    assert p['bevinding'].startswith('1 goed gezochte term uit Zoektrends levert') and '"six sigma"' in p['bevinding']
    assert 'lean training' not in p['bevinding'] and 'daalt' not in p['bevinding']


def test_stijgende_vraag_alleen_recent():
    trends = {'termen': {'copilot training': {'score': 0.5, 'verschil': 60, 'trend': 'stijgend', 'gemeten': VANDAAG}}}
    assert '"copilot training" (+60%)' in v.stijgende_vraag(trends, '2030-05-27')['bevinding']
    assert v.stijgende_vraag(trends, VANDAAG) is None


def ai(genoemd_per_vraag):
    vragen = {
        f'v{i}': {'soort': 'open', 'genoemd': g, 'bronnen': ['gids.example', 'gids.example', 'lijst.example']}
        for i, g in enumerate(genoemd_per_vraag)
    }
    return {'eigen': ['TPI'], 'vragen': {**vragen, 'm1': {'soort': 'merk', 'genoemd': ['TPI'], 'bronnen': []}}}


def test_ai_zichtbaarheid():
    p = v.ai_zichtbaarheid(ai([['Alfa'], ['Alfa', 'Beta'], []]))
    assert p['prioriteit'] == 'Hoog'
    assert 'genoemd in 0 van de 3' in p['bevinding'] and 'Alfa (2 keer)' in p['bevinding']
    assert 'gids.example, lijst.example' in p['aanpak'][1]
    assert v.ai_zichtbaarheid(ai([['TPI'], ['TPI'], []])) is None
    assert v.ai_zichtbaarheid(ai([['TPI'], [], [], []]))['prioriteit'] == 'Middel'


def test_google_ai():
    assert 'verscheen de laatste 28 dagen niet' in v.google_ai(google(ai={'totaal': c(0, 0)}))['bevinding']
    assert v.google_ai(google(ai={'totaal': c(0, 500)}))['titel']
    assert v.google_ai(google(ai={'totaal': c(20, 500)})) is None
    assert v.google_ai(google()) is None


def test_telefoon():
    slecht = [z('MOBILE', 5, 300, 14.0), z('DESKTOP', 20, 300, 8.0)]
    assert v.telefoon(google(apparaten=slecht))['prioriteit'] == 'Laag'
    assert v.telefoon(google(apparaten=[z('MOBILE', 5, 300, 9.0), z('DESKTOP', 20, 300, 8.0)])) is None


def test_bing():
    b = {'totaal': c(1, 40), 'zoekwoorden': [z('a', 1, 40)]}
    assert 'verscheen torpstra.nl 40 keer' in v.bing(b, None)['bevinding']
    assert v.bing({'totaal': c(50, 4000), 'zoekwoorden': []}, google()) is None
    assert v.bing(None, None) is None


def test_prijzen_concurrenten():
    w = [
        {'datum': '2030-06-01', 'soort': 'prijswijziging', 'naam': 'Alfa'},
        {'datum': '2030-01-01', 'soort': 'prijswijziging', 'naam': 'Beta'},
        {'datum': '2030-06-02', 'soort': 'nieuw op de pagina', 'naam': 'Gamma'},
    ]
    assert v.prijzen_concurrenten({'wijzigingen': w}, VANDAAG)['bevinding'].startswith(
        '1 prijswijziging bij 1 concurrent'
    )
    assert v.prijzen_concurrenten({}, VANDAAG) is None


def test_volgorde_eerst_hoog_en_klein():
    data = {
        'eigen_site': {
            'google': google(
                zoekwoorden=[z('lean training', 3, 250, 7.0)], merk=[z('BRANDED', 60, 100), z('NON_BRANDED', 40, 900)]
            ),
            'bing': {'totaal': c(1, 40), 'zoekwoorden': []},
        }
    }
    assert titels(data) == [
        "Pagina's die net niet bovenaan staan naar de top 3",
        'Meer nieuwe klanten via onderwerpen in plaats van de naam',
        'Beter vindbaar in Bing en Copilot',
    ]


def test_tekst_van_buiten_wordt_nooit_code():
    data = {'eigen_site': {'google': google(zoekwoorden=[z('<script>x</script>', 3, 250, 7.0)])}}
    uit = v.bouw(data, VANDAAG)
    assert '<script>' not in uit and '&lt;script&gt;' in uit
    assert 'href="#vp1"' in uit and 'id="vp1"' in uit
