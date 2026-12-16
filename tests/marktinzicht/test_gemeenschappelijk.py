"""Netjes ophalen en veilig opslaan, met nepantwoorden."""

import pytest
from gemeenschappelijk import Geblokkeerd, NietOpgehaald, Ophaler, lees_data, schrijf_data, zelfde_site

SITE = 'https://voorbeeld.example'


class NepSite:
    def __init__(self, antwoorden):
        self.antwoorden, self.gevraagd, self.geslapen, self.tijd = antwoorden, [], [], 0.0

    def haal(self, url):
        self.gevraagd.append(url)
        return self.antwoorden.get(url.removeprefix(SITE), (404, ''))

    def slaap(self, seconden):
        self.geslapen.append(seconden)
        self.tijd += seconden

    def ophaler(self):
        return Ophaler(self.haal, self.slaap, lambda: self.tijd)


def test_wacht_minstens_vijf_seconden_en_leest_robots_een_keer():
    site = NepSite({'/a': (200, 'A'), '/b': (200, 'B')})
    ophaler = site.ophaler()
    assert (ophaler.pagina(SITE + '/a'), ophaler.pagina(SITE + '/b')) == ('A', 'B')
    assert site.gevraagd == [SITE + '/robots.txt', SITE + '/a', SITE + '/b']
    assert site.geslapen == [5.0, 5.0]


def test_langere_wachttijd_van_de_site_geldt():
    site = NepSite({'/robots.txt': (200, 'User-agent: *\nCrawl-delay: 10'), '/a': (200, 'A')})
    site.ophaler().pagina(SITE + '/a')
    assert site.geslapen == [10.0]


def test_verboden_pagina_wordt_niet_opgevraagd():
    site = NepSite({'/robots.txt': (200, 'User-agent: *\nDisallow: /geheim'), '/geheim': (200, 'x')})
    with pytest.raises(NietOpgehaald):
        site.ophaler().pagina(SITE + '/geheim')
    assert SITE + '/geheim' not in site.gevraagd


@pytest.mark.parametrize(
    'antwoorden',
    [
        {'/robots.txt': (403, '')},
        {'/a': (403, '')},
        {'/a': (429, '')},
        {'/a': (200, '<title>Just a moment...</title>')},
    ],
)
def test_blokkade_herkend(antwoorden):
    with pytest.raises(Geblokkeerd):
        NepSite(antwoorden).ophaler().pagina(SITE + '/a')


def test_storing_bij_robots_betekent_niet_ophalen():
    site = NepSite({'/robots.txt': (503, ''), '/a': (200, 'A')})
    with pytest.raises(NietOpgehaald):
        site.ophaler().pagina(SITE + '/a')
    assert site.gevraagd == [SITE + '/robots.txt']


def test_zelfde_site():
    assert zelfde_site('https://www.voorbeeld.example/a', 'https://voorbeeld.example/b')
    assert not zelfde_site('https://voorbeeld.example', 'https://ander.example')


def test_opslag_is_versleuteld_en_verkeerd_wachtwoord_wijzigt_niets(tmp_path):
    pad = tmp_path / 'map' / 'data.enc'
    assert lees_data('nep-a', pad) == {}
    schrijf_data('nep-a', {'naam': 'Bureau Verzonnen'}, pad)
    inhoud = pad.read_text(encoding='utf-8')
    assert 'Verzonnen' not in inhoud
    assert lees_data('nep-a', pad) == {'naam': 'Bureau Verzonnen'}
    with pytest.raises(SystemExit):
        lees_data('nep-b', pad)
    assert pad.read_text(encoding='utf-8') == inhoud
    with pytest.raises(ValueError):
        schrijf_data('', {}, pad)
