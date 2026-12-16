"""De bestaande versleuteling is herbruikbaar: heen en terug klopt, verkeerd wachtwoord faalt."""

import ai_zichtbaarheid
import pytest
from cryptography.exceptions import InvalidTag


def test_heen_en_terug():
    salt, iv, ct = ai_zichtbaarheid.versleutel('nep-a', b'meting')
    assert b'meting' not in ct
    assert ai_zichtbaarheid.ontsleutel('nep-a', salt, iv, ct) == b'meting'
    with pytest.raises(InvalidTag):
        ai_zichtbaarheid.ontsleutel('nep-b', salt, iv, ct)


def test_aantal_rondes():
    assert ai_zichtbaarheid.ITER == 600000
