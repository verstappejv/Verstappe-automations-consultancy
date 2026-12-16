"""AI-antwoorden met nepantwoorden: herkennen, kosten begrenzen en oude metingen bewaren."""

import ai_antwoorden as a
import pytest
from trends import BronFout

VANDAAG = '2030-06-05'
CONF = {
    'vragen': [
        {'id': 'v1', 'soort': 'open', 'tekst': 'Welk bureau is goed?'},
        {'id': 'v2', 'soort': 'open', 'tekst': 'Wat is een alternatief voor Bureau Alfa?'},
        {'id': 'v3', 'soort': 'open', 'tekst': 'Wie nog meer?'},
        {'id': 'm1', 'soort': 'merk', 'tekst': 'Wat doet Eigen Bureau?'},
    ],
    'namen': [
        {'naam': 'Eigen Bureau', 'eigen': True, 'patronen': ['eigen bureau'], 'domeinen': ['eigen.example']},
        {'naam': 'Bureau Alfa', 'patronen': ['bureau alfa'], 'domeinen': ['alfa.example']},
        {'naam': 'Bureau Beta', 'patronen': ['bureau beta'], 'domeinen': ['beta.example']},
    ],
}
ANTWOORD = {
    'text_blocks': [
        {'type': 'paragraph', 'snippet': 'Bekijk Bureau Beta voor een training.'},
        {'type': 'list', 'list': [{'snippet': 'Ook goed: Bureau Alfa', 'list': ['dieper']}]},
        {'type': 'table', 'table': [['kop', 'cel']]},
    ],
    'references': [
        {'link': 'https://www.eigen.example/x'},
        {'link': 'https://nieuws.example/'},
        {'title': 'geen link'},
    ],
}


class Haal:
    def __init__(self, tegoed=250, fout_bij=(), antwoord=ANTWOORD):
        self.over, self.fout_bij, self.antwoord, self.vragen = tegoed, fout_bij, antwoord, []

    def __call__(self, pad, params):
        if pad == 'account.json':
            return {'total_searches_left': self.over}
        self.vragen.append(params)
        return {'error': 'leeg'} if params['q'] in self.fout_bij else self.antwoord


def bron(**kw):
    haal = Haal(**kw)
    return a.GoogleAI('sleutel', haal), haal


def test_antwoord_wordt_gelezen_in_het_nederlands():
    g, haal = bron()
    tekst, links = g.antwoord('vraag')
    assert tekst.split('\n')[1:] == ['Ook goed: Bureau Alfa', 'dieper', 'kop', 'cel']
    assert links == [{'url': 'https://www.eigen.example/x'}, {'url': 'https://nieuws.example/'}]
    assert (haal.vragen[0]['gl'], haal.vragen[0]['hl']) == ('nl', 'nl')


def test_zonder_blokken_telt_de_markdown():
    g, _ = bron(antwoord={'reconstructed_markdown': 'Hallo', 'references': None})
    assert g.antwoord('vraag') == ('Hallo', [])


def test_ronde_herkent_bureaus_en_negeert_naam_uit_de_vraag():
    data = {}
    assert a.ronde(CONF, data, VANDAAG, bron()[0]) == '4 vragen beantwoord, 0 zonder antwoord'
    deel = data['ai_antwoorden']
    assert deel['vragen']['v1']['genoemd'] == ['Bureau Beta', 'Bureau Alfa']
    assert deel['vragen']['v1']['alleen_bron'] == ['Eigen Bureau']
    assert deel['vragen']['v1']['bronnen'] == ['eigen.example', 'nieuws.example']
    assert deel['vragen']['v2']['genoemd'] == ['Bureau Beta']
    assert set(deel['historie'][VANDAAG]) == {'v1', 'v2', 'v3'}
    assert deel['eigen'] == ['Eigen Bureau']
    assert data['trends']['teller'] == {'2030-06': 4}


def test_een_keer_per_week():
    data, (g, haal) = {}, bron()
    a.ronde(CONF, data, VANDAAG, g)
    assert a.ronde(CONF, data, '2030-06-07', g) == 'deze week al gemeten'
    assert len(haal.vragen) == 4


def test_mislukte_vraag_houdt_oude_meting():
    data = {}
    a.ronde(CONF, data, VANDAAG, bron()[0])
    assert a.ronde(CONF, data, '2030-06-12', bron(fout_bij=['Wie nog meer?'])[0]).startswith('3 vragen')
    assert data['ai_antwoorden']['vragen']['v3']['gemeten'] == VANDAAG
    assert 'v3' not in data['ai_antwoorden']['historie']['2030-06-12']


def test_stopt_bij_storing_zonder_verder_tegoed_te_gebruiken():
    g, haal = bron(antwoord={})
    with pytest.raises(BronFout):
        a.ronde(CONF, {}, VANDAAG, g)
    assert len(haal.vragen) == 3


@pytest.mark.parametrize(('teller', 'tegoed'), [(197, 250), (0, 3)])
def test_gedeelde_kostengrens(teller, tegoed):
    g, haal = bron(tegoed=tegoed)
    data = {'trends': {'termen': {}, 'historie': {}, 'teller': {'2030-06': teller}}}
    with pytest.raises(BronFout):
        a.ronde(CONF, data, VANDAAG, g)
    assert not haal.vragen


def test_proef_logt_alleen_aantallen(capsys):
    a.proef(CONF, bron()[0])
    uit = capsys.readouterr().out
    assert '2 genoemd' in uit
    assert 'Bureau Beta' not in uit
    assert 'example' not in uit
