"""Prijzen herkennen en veranderingen melden, met verzonnen bureaus."""

import json

import concurrenten
import pytest
from gemeenschappelijk import Geblokkeerd, NietOpgehaald

URL = 'https://bureau.example/trainingen'
OPVULLING = ''.join(f'<p>Vaste zin nummer {i} over het bureau.</p>' for i in range(20))


def pagina(blokken):
    return f'<h1>Ons aanbod</h1>{OPVULLING}' + ''.join(f'<h2>{k}</h2><p>{t}</p>' for k, t in blokken)


BASIS = [('Training Alfa', '€ 995,- excl. btw'), ('Workshop Beta', 'Vanaf €1.795 per team')]


@pytest.mark.parametrize(
    ('tekst', 'centen'),
    [('3.300,00', 330000), ('1,795', 179500), ('995', 99500), ('3 150', 315000), ('57,50', 5750), ('12.000', 1200000)],
)
def test_getallen(tekst, centen):
    assert concurrenten.naar_centen(tekst) == centen


def bedragen(html):
    return [(b['centen'] // 100, b['soort']) for b in concurrenten.lees_pagina(html)['bedragen']]


@pytest.mark.parametrize(
    ('html', 'verwacht'),
    [
        ('<h2>Training X</h2><div>2 lesdagen</div><div>€ 995,-</div>', [(995, 'prijs')]),
        ('<p>€ 3.300,00 ex. VAT</p>', [(3300, 'prijs')]),
        ('<p>De training kost 750 € per deelnemer</p>', [(750, 'prijs')]),
        ('<p>€ 15.525 per jaar aan tijd</p>', [(15525, 'geen prijs')]),
        ('<p>€ 12.600 per jaar</p><p>Koppeling vanaf morgen</p>', [(12600, 'onduidelijk')]),
        ('<p>Gerekend met €42 per uur</p>', [(42, 'geen prijs')]),
        ('<p>Wij haalden € 5.000 op</p>', [(5000, 'onduidelijk')]),
        ("<p>Video's die €1-10k kosten</p>", []),
        ('<p>Omzet van € 3 miljoen</p>', []),
        ('<script>var p = "€ 10"</script><nav>€ 20</nav><footer>€ 30</footer>', []),
    ],
)
def test_soort_bedrag(html, verwacht):
    assert bedragen(html) == verwacht


def test_details_bij_een_prijs():
    (b,) = concurrenten.lees_pagina('<h2>Training X</h2><p>2 dagen, vanaf € 995 excl. btw</p>')['bedragen']
    assert (b['product'], b['duur'], b['vanaf'], b['btw']) == ('Training X', '2 dagen', True, 'excl.')


def test_algemene_kop_krijgt_naam_van_de_pagina():
    (b,) = concurrenten.lees_pagina('<h1>Training X</h1><h2>Investering</h2><p>€ 995 per persoon</p>')['bedragen']
    assert b['product'] == 'Training X'


def verschil(oud, nieuw):
    return concurrenten.vergelijk(concurrenten.lees_pagina(pagina(oud)), concurrenten.lees_pagina(pagina(nieuw)))


def test_niets_veranderd():
    assert verschil(BASIS, BASIS) == []


def test_prijswijziging_met_oud_en_nieuw():
    assert verschil(BASIS, [('Training Alfa', '€ 1.095,- excl. btw'), BASIS[1]]) == [
        {'soort': 'prijswijziging', 'product': 'Training Alfa', 'oud': [99500], 'nieuw': [109500]}
    ]


def test_nieuw_en_verdwenen_aanbod():
    soorten = {(w['soort'], w['product']) for w in verschil(BASIS, [BASIS[0], ('Cursus Gamma', '€ 500 per persoon')])}
    assert soorten == {('nieuw op de pagina', 'Cursus Gamma'), ('niet meer op de pagina', 'Workshop Beta')}


def test_onduidelijk_bedrag_wordt_wel_gemeld():
    (w,) = verschil([('Resultaat', 'Wij haalden € 5.000 op')], [('Resultaat', 'Wij haalden € 6.000 op')])
    assert w['soort'] == 'bedragen gewijzigd, controleren'


def test_sterk_gewijzigde_pagina_verzint_geen_wijzigingen():
    oud = concurrenten.lees_pagina(pagina(BASIS))
    nieuw = concurrenten.lees_pagina('<h1>Heel anders</h1>' + ''.join(f'<p>Nieuw {i}</p>' for i in range(25)))
    assert concurrenten.vergelijk(oud, nieuw) == [{'soort': 'pagina sterk gewijzigd, controleren'}]


class NepOphaler:
    def __init__(self, antwoord):
        self.antwoord, self.aantal = antwoord, 0

    def pagina(self, url):
        self.aantal += 1
        if isinstance(self.antwoord, Exception):
            raise self.antwoord
        return self.antwoord


BUREAU = {'naam': 'Bureau Verzonnen', 'goedgekeurd': True, 'paginas': [URL]}


def draai(data, dag, antwoord, bureau=BUREAU):
    ophaler = NepOphaler(antwoord)
    return concurrenten.ronde([bureau], data, dag, lambda: ophaler), ophaler


def test_ronden_achter_elkaar():
    data = {}
    telling, _ = draai(data, '2030-01-07', pagina(BASIS))
    assert (telling['gelezen'], telling['wijzigingen']) == (1, 0)  # eerste meting is geen wijziging

    _, ophaler = draai(data, '2030-01-09', pagina(BASIS))
    assert ophaler.aantal == 0  # niet vaker dan één keer per week

    telling, _ = draai(data, '2030-01-14', NietOpgehaald('code 500'))
    assert telling['mislukt'] == 1
    stand = data['concurrenten']['paginas'][URL]
    assert stand['gemeten'] == '2030-01-07'  # storing: oude meting blijft, niets 'verdwenen'
    assert stand['status'] == 'code 500'
    assert data['concurrenten']['wijzigingen'] == []

    draai(data, '2030-01-21', pagina([('Training Alfa', '€ 1.095,- excl. btw'), BASIS[1]]))
    (w,) = data['concurrenten']['wijzigingen']
    assert (w['datum'], w['url'], w['label'], w['oud'], w['nieuw']) == ('2030-01-21', URL, 'Gezien', [99500], [109500])


def test_na_blokkade_geen_verzoeken_meer():
    bureau = {**BUREAU, 'paginas': [URL, URL + '/2', URL + '/3']}
    telling, ophaler = draai({}, '2030-01-07', Geblokkeerd('nee'), bureau)
    assert (ophaler.aantal, telling['mislukt']) == (1, 3)


def test_alleen_goedgekeurde_bureaus_en_grenzen():
    assert concurrenten.controleer_lijst([{**BUREAU, 'goedgekeurd': False}]) == []
    for fout in (
        [BUREAU] * 21,
        [{**BUREAU, 'paginas': [URL] * 6}],
        [{**BUREAU, 'paginas': [URL, 'https://ander.example/']}],
    ):
        with pytest.raises(SystemExit):
            concurrenten.controleer_lijst(fout)


def test_logboek_noemt_geen_namen(monkeypatch, capsys):
    opgeslagen = {}
    monkeypatch.setenv('TPI_PW', 'nep')
    monkeypatch.setenv('CONCURRENTEN_JSON', json.dumps({'concurrenten': [BUREAU]}))
    monkeypatch.setattr(concurrenten, 'lees_data', lambda pw: {})
    monkeypatch.setattr(concurrenten, 'schrijf_data', lambda pw, data: opgeslagen.update(data))
    monkeypatch.setattr(concurrenten.ronde, '__defaults__', (lambda: NepOphaler(pagina(BASIS)),))
    assert concurrenten.main() == 0
    uitvoer = ''.join(capsys.readouterr())
    assert opgeslagen
    assert 'Verzonnen' not in uitvoer
    assert 'bureau.example' not in uitvoer
