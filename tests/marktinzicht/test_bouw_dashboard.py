"""Tests voor de beveiligde pagina. Alle namen en bedragen zijn verzonnen."""

import os
import re
import subprocess
import sys

import bouw_dashboard as b
import pytest
from gemeenschappelijk import schrijf_data

VANDAAG = '2026-01-12'
URL = 'https://bureau-verzonnen.example/trainingen'


def test_lege_gegevens_geven_geen_gegevens():
    pagina = b.bouw_pagina({}, VANDAAG)
    assert pagina.count('Geen gegevens') >= 5
    assert '[[' not in pagina


def test_proefpagina_toont_alle_onderdelen():
    pagina = b.bouw_pagina(b.nepdata(VANDAAG), VANDAAG, proef=True)
    assert 'alle gegevens zijn verzonnen' in pagina
    assert '€ 995 → € 1.095' in pagina
    assert '▲ Stijgend (+42%)' in pagina
    assert 'Te weinig gezocht voor een trend: proef stil' in pagina
    assert 'geen aantallen' in pagina
    assert 'site weigert de robot' in pagina


def test_tekst_van_andere_sites_wordt_nooit_code():
    data = b.nepdata(VANDAAG)
    kwaad = '<script>alert(1)</script>" onclick="x [[status]]'
    bedrag = data['concurrenten']['paginas'][URL]['bedragen'][0]
    bedrag.update(product=kwaad, context=kwaad, duur=kwaad)
    data['concurrenten']['wijzigingen'][0].update(product=kwaad, naam=kwaad, url='javascript:alert(1)')
    pagina = b.bouw_pagina(data, VANDAAG)
    assert pagina.count('<script>') == 1
    assert '" onclick="' not in pagina
    assert 'javascript:' not in pagina
    assert '&lt;script&gt;' in pagina
    assert '[[status]]' in pagina


def test_samenvatting_heeft_hoogstens_vijf_punten_en_alleen_deze_week():
    data = b.nepdata(VANDAAG)
    basis = data['concurrenten']['wijzigingen'][0]
    data['concurrenten']['wijzigingen'] = [basis] * 9 + [{**basis, 'datum': '2025-12-01', 'naam': 'Oud Bureau'}]
    data['concurrenten']['wijzigingen'] += [{**basis, 'soort': 'nieuw op de pagina'}] * 9
    uit = b.bouw_samenvatting(data, VANDAAG)
    assert uit.count('<li>') == 5
    assert 'Oud Bureau' not in uit


def test_oude_trend_is_geen_nieuws():
    data = b.nepdata(VANDAAG)
    data['concurrenten']['wijzigingen'] = []
    del data['ai_antwoorden'], data['eigen_site']
    for t in data['trends']['termen'].values():
        t['gemeten'] = '2025-12-01'
    assert 'Geen opvallende veranderingen' in b.bouw_samenvatting(data, VANDAAG)


@pytest.mark.parametrize(('centen', 'tekst'), [(109500, '€ 1.095'), (4950, '€ 49,50'), (0, '€ 0')])
def test_euro(centen, tekst):
    assert b.euro(centen) == tekst


def test_dubbele_prijs_staat_er_een_keer():
    data = b.nepdata(VANDAAG)
    bedragen = data['concurrenten']['paginas'][URL]['bedragen']
    bedragen.append(dict(bedragen[0]))
    assert '2 bedragen' in b.bouw_prijzen(data['concurrenten'])


def test_geen_grijze_tekst():
    sjabloon = b.SJABLOON.read_text(encoding='utf-8')
    kleuren = re.findall(r'(?<![-\w])color:\s*#([0-9a-fA-F]{3,6})', sjabloon)
    assert kleuren
    for k in kleuren:
        r, g, bl = (int(x, 16) for x in (k if len(k) == 3 else (k[:2], k[2:4], k[4:])))
        assert k in ('000', 'fff') or max(r, g, bl) - min(r, g, bl) > 60, k
    assert 'opacity' not in sjabloon
    assert '--t:#000' in sjabloon


@pytest.mark.parametrize('script', ['ai_antwoorden', 'bouw_dashboard', 'concurrenten', 'trends'])
def test_script_start_los_zoals_in_het_weekschema(script, tmp_path):
    """Zonder wachtwoord moet elk script netjes stoppen, niet struikelen over een import."""
    omgeving = {k: v for k, v in os.environ.items() if k not in ('TPI_PW', 'SERPAPI_KEY', 'PYTHONPATH')}
    pad = b.SJABLOON.parent / f'{script}.py'
    r = subprocess.run([sys.executable, pad], env=omgeving, cwd=tmp_path, capture_output=True, text=True, check=False)
    assert r.returncode == 1
    assert 'Traceback' not in r.stderr
    assert 'TPI_PW' in r.stdout


def test_zonder_wachtwoord_wordt_niets_geschreven(monkeypatch, tmp_path):
    monkeypatch.delenv('TPI_PW', raising=False)
    monkeypatch.setattr(b, 'PAGINA', tmp_path / 'index.html')
    monkeypatch.setattr(b.sys, 'argv', ['x'])
    assert b.main() == 1
    assert not (tmp_path / 'index.html').exists()


def test_pagina_is_versleuteld(monkeypatch, tmp_path, capsys):
    data = tmp_path / 'data.enc'
    schrijf_data('proefwachtwoord', b.nepdata(VANDAAG), data)
    monkeypatch.setenv('TPI_PW', 'proefwachtwoord')
    monkeypatch.setattr(b, 'PAGINA', tmp_path / 'index.html')
    echt = b.lees_data
    monkeypatch.setattr(b, 'lees_data', lambda pw: echt(pw, data))
    monkeypatch.setattr(b.sys, 'argv', ['x'])
    assert b.main() == 0
    pagina = (tmp_path / 'index.html').read_text(encoding='utf-8')
    for geheim in ('Verzonnen', 'proef populair', 'proefwachtwoord', '1.095'):
        assert geheim not in pagina
        assert geheim not in capsys.readouterr().out


def test_ai_tabblad_telt_alleen_open_vragen():
    uit = b.bouw_ai(b.nepdata(VANDAAG)['ai_antwoorden'])
    assert '<td>1 van 2</td>' in uit
    assert '<td>0 van 2</td>' in uit
    assert '<td>TPI (Torpstra)</td><td>1</td><td>0</td>' in uit
    assert '<td>bureau-verzonnen.example</td><td>2</td>' in uit


def test_ai_tekst_wordt_nooit_code():
    data = b.nepdata(VANDAAG)
    vraag = data['ai_antwoorden']['vragen']['v1']
    vraag.update(antwoord='<img src=x onerror=alert(1)>', bronnen=['<b>x'], vraag='"><script>')
    pagina = b.bouw_pagina(data, VANDAAG)
    assert '<img src=x' not in pagina
    assert pagina.count('<script>') == 1


def test_ai_nieuws_alleen_bij_verandering():
    deel = b.nepdata(VANDAAG)['ai_antwoorden']
    assert '1 van 2 antwoorden (vorige meting: 0 van 2)' in b.ai_nieuws(deel, '2026-01-05')[0]
    assert b.ai_nieuws(deel, VANDAAG) == []
    gelijk = {**deel, 'historie': {d: {'v1': []} for d in ('2026-01-05', VANDAAG)}}
    assert b.ai_nieuws(gelijk, '2026-01-06') == []
    eerste = {**deel, 'historie': {VANDAAG: {'v1': []}}}
    assert 'eerste meting' in b.ai_nieuws(eerste, '2026-01-05')[0]


def test_verwante_zoekopdracht_wordt_nooit_code():
    data = b.nepdata(VANDAAG)
    data['trends']['verwant']['proef populair']['stijgend'][0]['term'] = '<script>x</script>'
    pagina = b.bouw_pagina(data, VANDAAG)
    assert pagina.count('<script>') == 1
    assert '&lt;script&gt;x' in pagina


def test_overzicht_toont_alleen_meetbare_termen():
    uit = b.bouw_trends(b.nepdata(VANDAAG)['trends'])
    boven = uit.split('Wat zoeken mensen')[0]
    assert 'proef populair' in boven
    assert 'proef stil' not in boven
    assert '3 van 3 zoektermen gemeten' in boven


# ---------- eigen site ----------
def test_eigen_site_toont_cijfers_kansen_en_ai():
    data = b.nepdata(VANDAAG)
    uit = b.bouw_eigen(data['eigen_site'], data['trends'])
    assert '9.100' in uit and '310' in uit
    assert 'Kansen' in uit and 'proef training kans' in uit
    assert 'In de AI-functies van Google Zoeken' in uit and 'proef ai vraag' in uit
    assert 'Zonder de naam (via een onderwerp)' in uit
    assert 'Telefoon' in uit
    assert 'proef bing woord' in uit
    assert '/trainingen/' in uit
    assert 'kliks per week' in uit
    # Zoekwoorden komen van buiten: nooit als code op de pagina.
    assert '<b>proef</b> & code' not in uit
    assert '&lt;b&gt;proef&lt;/b&gt; &amp; code' in uit


def test_eigen_site_zonder_toegang():
    assert 'nog geen toegang' in b.bouw_eigen({}, {})
    assert '<h3>Bing</h3><p>Geen gegevens.</p>' in b.bouw_eigen(
        {'bing': None, 'google': b.nep_eigen_site(VANDAAG)['google']}, {}
    )


def test_kansen_alleen_plek_4_tot_20():
    g = b.nep_eigen_site(VANDAAG)['google']
    kansen = b.bouw_google(g, {}).split('Kansen')[1].split('<h3>')[0]
    assert 'proef training kans' in kansen and 'proefanker cursus' in kansen
    assert 'proef merknaam' not in kansen


def test_koppeling_met_zoektrends():
    trends = {
        'termen': {
            'lean training': {'score': 2.0, 'verschil': 30, 'trend': 'stijgend'},
            'copilot cursus': {'score': 1.0, 'verschil': 0, 'trend': 'stabiel'},
            'stil': {'score': 0.0, 'verschil': None, 'trend': 'te weinig gegevens'},
        }
    }
    zoek = [{'naam': 'lean six sigma training', 'kliks': 2, 'vertoningen': 50, 'positie': 7.0}]
    uit = b.trends_koppeling(trends, zoek)
    rijen = uit.split('<tr>')[2:]
    assert 'lean training' in rijen[0] and '<td>50</td>' in rijen[0] and '7,0' in rijen[0]
    assert 'niet gevonden' in rijen[1]
    assert 'stil' not in uit


def test_weken_alleen_hele_weken():
    dagen = {f'2030-06-{d:02d}': [1, 10] for d in range(3, 17)}  # maandag 3 t/m zondag 16, plus niets meer
    dagen['2030-06-17'] = [5, 5]
    weken, kliks, vert = b.per_week(dagen)
    assert weken == ['2030-06-03', '2030-06-10']
    assert kliks == [7, 7] and vert == [70, 70]


def test_eigen_nieuws_bij_grote_verandering():
    g = b.nep_eigen_site(VANDAAG)['google']
    vers = '2000-01-01'
    assert 'eerste meting' in b.eigen_nieuws({'google': g}, vers)[0]
    g['weken']['2000-02-01'] = {}
    assert b.eigen_nieuws({'google': g}, vers) == []  # 310 tegen 260 is minder dan 20%
    g['vorig']['kliks'] = 200
    assert '▲ +55%' in b.eigen_nieuws({'google': g}, vers)[0]


def test_elke_rij_heeft_evenveel_cellen_als_koppen():
    data = b.nepdata(VANDAAG)
    uit = b.bouw_eigen(data['eigen_site'], data['trends'])
    for tabel in re.findall(r'<table>(.*?)</table>', uit):
        rijen = tabel.split('<tr>')[1:]
        koppen = rijen[0].count('<th')
        assert all(r.count('<td>') == koppen for r in rijen[1:])


def test_verbeterpunten_op_de_pagina():
    pagina = b.bouw_pagina(b.nepdata(VANDAAG), VANDAAG, True)
    deel = pagina.split('id="verbeterpunten"')[1].split('</section>')[0]
    assert 'die net niet bovenaan staan naar de top 3' in deel
    assert 'Inspelen op stijgende vraag' in deel
    assert pagina.index('id="verbeterpunten"') < pagina.index('id="eigen"')
