"""Zet een losse pagina versleuteld in de TPI-map, met hetzelfde wachtwoord als de rest.

    python _tools/versleutel_document.py <bron.html> <doelmap onder TPI, bv. privacylaag/stappenplan>

Het wachtwoord typ je zelf in (het komt niet in beeld) of het komt uit TPI_PW. Het script
controleert eerst of het wachtwoord de bestaande TPI-pagina opent; zo komt er nooit een pagina
met een verkeerd getypt wachtwoord online. De bron blijft onversleuteld op je eigen computer;
alleen de versleutelde pagina komt in deze (openbare) map. Publiceren doet het script niet.
"""
import base64
import getpass
import os
import re
import sys
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

ROOT = Path(__file__).resolve().parent.parent
TPI = ROOT / 'TPI'
SLOT = (ROOT / '_tools' / 'ai_zichtbaarheid_slot.html').read_text(encoding='utf-8')
ITER = 600000
DELEN = re.compile(r'var S="([^"]+)",I="([^"]+)",C="([^"]+)",N=(\d+);')


def _sleutel(pw, salt, n):
    return PBKDF2HMAC(hashes.SHA256(), 32, salt, n).derive(pw.encode())


def versleutel_pagina(pw, inhoud):
    salt, iv = os.urandom(16), os.urandom(12)
    ct = AESGCM(_sleutel(pw, salt, ITER)).encrypt(iv, inhoud.encode(), None)
    b64 = lambda x: base64.b64encode(x).decode()  # noqa: E731
    return SLOT.replace('%S%', b64(salt)).replace('%I%', b64(iv)).replace('%C%', b64(ct)).replace('%N%', str(ITER))


def ontsleutel_pagina(pw, pagina):
    """De inhoud van een versleutelde pagina; InvalidTag bij een verkeerd wachtwoord."""
    s, i, c, n = DELEN.search(pagina).groups()
    salt, iv, ct = (base64.b64decode(x) for x in (s, i, c))
    return AESGCM(_sleutel(pw, salt, int(n))).decrypt(iv, ct, None).decode()


def doelpad(doelmap):
    doel = (TPI / doelmap).resolve()
    if TPI.resolve() not in doel.parents:
        raise ValueError('De doelmap moet onder TPI liggen.')
    return doel / 'index.html'


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    bron, doel = Path(argv[0]), doelpad(argv[1])
    inhoud = bron.read_text(encoding='utf-8')
    pw = os.environ.get('TPI_PW') or getpass.getpass('Wachtwoord van de TPI-pagina\'s (komt niet in beeld): ')
    try:
        ontsleutel_pagina(pw, (TPI / 'index.html').read_text(encoding='utf-8'))
    except InvalidTag:
        print('Dit wachtwoord opent de bestaande TPI-pagina niet; er is niets geschreven.')
        return 1
    doel.parent.mkdir(parents=True, exist_ok=True)
    doel.write_text(versleutel_pagina(pw, inhoud), encoding='utf-8', newline='\n')
    print(f'Versleuteld geschreven: {doel.relative_to(ROOT)}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
