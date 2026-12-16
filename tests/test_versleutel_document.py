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
