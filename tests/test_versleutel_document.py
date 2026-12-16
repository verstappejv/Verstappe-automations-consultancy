"""Een losse pagina komt alleen versleuteld, onder TPI en met het goede wachtwoord online."""
import sys
from pathlib import Path

import pytest
from cryptography.exceptions import InvalidTag

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / '_tools'))
import versleutel_document as vd  # noqa: E402


def test_heen_en_terug_en_niets_leesbaar():
    pagina = vd.versleutel_pagina('proef-wachtwoord', '<h1>Verzonnen inhoud</h1>')
    assert 'Verzonnen inhoud' not in pagina and 'noindex,nofollow' in pagina
    assert vd.ontsleutel_pagina('proef-wachtwoord', pagina) == '<h1>Verzonnen inhoud</h1>'
    with pytest.raises(InvalidTag):
        vd.ontsleutel_pagina('ander-wachtwoord', pagina)


def test_doel_moet_onder_tpi_liggen():
    assert vd.doelpad('privacylaag/stappenplan') == vd.TPI / 'privacylaag' / 'stappenplan' / 'index.html'
    with pytest.raises(ValueError):
        vd.doelpad('../index.html')


def test_verkeerd_wachtwoord_schrijft_niets(tmp_path, monkeypatch, capsys):
    bron = tmp_path / 'bron.html'
    bron.write_text('<p>Verzonnen</p>', encoding='utf-8')
    monkeypatch.setenv('TPI_PW', 'zeker-niet-het-echte-wachtwoord')
    assert vd.main([str(bron), 'proef-test-map']) == 1
    assert not (vd.TPI / 'proef-test-map').exists()


def test_eigen_wachtwoord_krijgt_eigen_naam_in_de_browser():
    pagina = vd.versleutel_pagina('een-lang-eigen-wachtwoord', '<p>Verzonnen</p>', 'tpi-pw-proef')
    assert '"tpi-pw-proef"' in pagina and '"tpi-pw"' not in pagina
    assert vd.ontsleutel_pagina('een-lang-eigen-wachtwoord', pagina) == '<p>Verzonnen</p>'
    # De gewone pagina's blijven de gedeelde naam gebruiken.
    assert '"tpi-pw"' in vd.versleutel_pagina('proef-wachtwoord', '<p>Verzonnen</p>')


def test_eigen_wachtwoord_moet_lang_genoeg_en_twee_keer_gelijk_zijn():
    assert vd.vraag_eigen_wachtwoord(lambda _: 'kort') is None
    antwoorden = iter(['een-lang-eigen-wachtwoord', 'iets-anders-getypt-hier'])
    assert vd.vraag_eigen_wachtwoord(lambda _: next(antwoorden)) is None
    assert vd.vraag_eigen_wachtwoord(lambda _: 'een-lang-eigen-wachtwoord') == 'een-lang-eigen-wachtwoord'
