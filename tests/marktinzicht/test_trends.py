"""Zoektrends met een nepbron: groeperen, trend bepalen en vooral geen kosten maken."""

import datetime as dt

import pytest
import trends
from trends import BronFout, SerpApi

VANDAAG = '2030-06-05'
CONF = {
    'anker': 'anker',
    'geo': 'NL',
    'periode': 'today 12-m',
    'themas': [
        {
            'thema': 'Thema',
            'termen': [
                {'term': t, 'score_14dec': s}
                for t, s in (('klein', 'te weinig'), ('groot', '29,7'), ('midden', '1,2'), ('b', '1,1'), ('c', '0,9'))
            ],
        }
    ],
}


def weken(aantal=52):
    laatste = dt.date.fromisoformat(VANDAAG) - dt.timedelta(days=3)  # lopende, onvolledige week
    return [(laatste - dt.timedelta(days=7 * i)).isoformat() for i in reversed(range(aantal))]


class NepBron:
    def __init__(self, tegoed=250, fout_bij=()):
        self.over, self.fout_bij, self.vragen = tegoed, fout_bij, []

    def tegoed(self):
        return self.over

    def reeksen(self, termen, geo, periode):
        self.vragen.append(termen)
        if set(termen) & set(self.fout_bij):
            raise BronFout('code 500')
        return weken(), {t: [50 if t == 'anker' else 25] * 52 for t in termen}


def test_groepen_op_grootte():
    assert trends.maak_groepen(CONF, {}) == [['groot', 'midden', 'b', 'c'], ['klein']]
    assert trends.maak_groepen(CONF, {'klein': {'score': 99}})[0][0] == 'klein'


@pytest.mark.parametrize(
    ('reeks', 'verwacht'),
    [
        ([20] * 12 + [30] * 4, ('stijgend', 50)),
        ([20] * 12 + [10] * 4, ('dalend', -50)),
        ([20] * 12 + [22] * 4, ('stabiel', 10)),
        ([0, 1] * 8, ('te weinig gegevens', None)),
        ([20] * 10, ('te weinig gegevens', None)),
    ],
)
def test_trend(reeks, verwacht):
    assert trends.bepaal_trend(reeks) == verwacht


def test_lopende_week_telt_niet_en_anker_is_een():
    uit = trends.verwerk(weken(), {'anker': [50] * 51 + [1], 'x': [25] * 51 + [100]}, 'anker', VANDAAG)
    assert (uit['anker']['score'], uit['x']['score'], len(uit['x']['reeks'])) == (1.0, 0.5, 51)
    assert not uit['x']['grof']
    assert trends.verwerk(weken(), {'anker': [3] * 52, 'x': [90] * 52}, 'anker', VANDAAG)['x']['grof']


def test_ronde_telt_en_meet_een_keer_per_week():
    data, bron = {}, NepBron()
    assert trends.ronde(CONF, data, VANDAAG, bron) == '2 vergelijkingen gelukt, 0 mislukt'
    assert data['trends']['teller'] == {'2030-06': 2}
    assert data['trends']['historie'][VANDAAG]['groot'] == 0.5
    assert trends.ronde(CONF, data, '2030-06-07', bron) == 'deze week al gemeten'
    assert len(bron.vragen) == 2


def test_mislukte_vergelijking_houdt_oude_meting():
    data = {}
    trends.ronde(CONF, data, VANDAAG, NepBron())
    trends.ronde(CONF, data, '2030-06-12', NepBron(fout_bij=['klein']))
    termen = data['trends']['termen']
    assert (termen['klein']['gemeten'], termen['midden']['gemeten']) == (VANDAAG, '2030-06-12')


@pytest.mark.parametrize(('tegoed', 'teller'), [(1, 0), (250, 199)])
def test_geen_verzoek_bij_te_weinig_tegoed_of_maandgrens(tegoed, teller):
    bron = NepBron(tegoed)
    data = {'trends': {'termen': {}, 'historie': {}, 'teller': {'2030-06': teller}}}
    with pytest.raises(BronFout):
        trends.ronde(CONF, data, VANDAAG, bron)
    assert bron.vragen == []


def test_betaald_abonnement_stopt():
    with pytest.raises(BronFout, match='betaald'):
        SerpApi('nep', lambda pad, p: {'plan_monthly_price': 25, 'total_searches_left': 1000}).tegoed()
    assert SerpApi('nep', lambda pad, p: {'plan_monthly_price': 0.0, 'total_searches_left': 7}).tegoed() == 7


def test_serpapi_antwoord_lezen():
    antwoord = {
        'interest_over_time': {
            'timeline_data': [
                {'timestamp': '1735430400', 'values': [{'query': 'a', 'extracted_value': 8}]},
                {'timestamp': '1736035200', 'values': [{'query': 'a', 'extracted_value': 9}]},
            ]
        }
    }
    assert SerpApi('nep', lambda pad, p: antwoord).reeksen(['a'], 'NL', 'x') == (
        ['2024-12-29', '2025-01-05'],
        {'a': [8, 9]},
    )
    with pytest.raises(BronFout):
        SerpApi('nep', lambda pad, p: antwoord).reeksen(['a', 'b'], 'NL', 'x')
    with pytest.raises(BronFout):
        SerpApi('nep', lambda pad, p: {'error': 'geen resultaten'}).reeksen(['a'], 'NL', 'x')


def test_sleutel_komt_niet_in_foutmelding(monkeypatch):
    def kapot(url, timeout):
        raise OSError(url)

    monkeypatch.setattr(trends.urllib.request, 'urlopen', kapot)
    with pytest.raises(BronFout) as fout:
        SerpApi('heel-geheim').tegoed()
    assert 'heel-geheim' not in str(fout.value)
