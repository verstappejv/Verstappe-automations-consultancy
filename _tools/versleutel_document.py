"""Zet een losse pagina versleuteld in de TPI-map, met hetzelfde wachtwoord als de rest.

    python _tools/versleutel_document.py <bron.html> <doelmap onder TPI, bv. privacylaag/stappenplan>
    python _tools/versleutel_document.py --eigen-wachtwoord <bron.html> <doelmap>

Met --eigen-wachtwoord krijgt de pagina een eigen, nieuw wachtwoord (bijvoorbeeld voor klanten),
los van de interne TPI-pagina's. Je typt het twee keer; minstens 12 tekens, want een versleutelde
pagina in een openbare map kan door iedereen eindeloos geprobeerd worden.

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


def versleutel_pagina(pw, inhoud, onthoud_als='tpi-pw'):
    """onthoud_als: de naam waaronder de browser het wachtwoord onthoudt. Een pagina met een
    eigen wachtwoord krijgt een eigen naam, anders wist ze het onthouden TPI-wachtwoord."""
    salt, iv = os.urandom(16), os.urandom(12)
    ct = AESGCM(_sleutel(pw, salt, ITER)).encrypt(iv, inhoud.encode(), None)
    b64 = lambda x: base64.b64encode(x).decode()  # noqa: E731
    slot = SLOT.replace('"tpi-pw"', f'"{onthoud_als}"')
    return slot.replace('%S%', b64(salt)).replace('%I%', b64(iv)).replace('%C%', b64(ct)).replace('%N%', str(ITER))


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


MIN_EIGEN = 12


def vraag_eigen_wachtwoord(vraag=getpass.getpass):
    """Een nieuw wachtwoord, twee keer getypt; None als het te kort is of niet gelijk."""
    pw = vraag('Nieuw wachtwoord voor deze pagina (komt niet in beeld): ')
    if len(pw) < MIN_EIGEN:
        print(f'Te kort: neem minstens {MIN_EIGEN} tekens. Er is niets geschreven.')
        return None
    if vraag('Nog een keer, ter controle: ') != pw:
        print('De twee keer waren niet gelijk. Er is niets geschreven.')
        return None
    return pw


def main(argv):
    eigen = '--eigen-wachtwoord' in argv
    argv = [a for a in argv if a != '--eigen-wachtwoord']
    if len(argv) != 2:
        print(__doc__)
        return 2
    bron, doel = Path(argv[0]), doelpad(argv[1])
    inhoud = bron.read_text(encoding='utf-8')
    if eigen:
        pw = vraag_eigen_wachtwoord()
        if pw is None:
            return 1
        onthoud_als = 'tpi-pw-' + re.sub(r'[^a-z0-9]+', '-', argv[1].lower()).strip('-')
    else:
        pw = os.environ.get('TPI_PW') or getpass.getpass('Wachtwoord van de TPI-pagina\'s (komt niet in beeld): ')
        onthoud_als = 'tpi-pw'
        try:
            ontsleutel_pagina(pw, (TPI / 'index.html').read_text(encoding='utf-8'))
        except InvalidTag:
            print('Dit wachtwoord opent de bestaande TPI-pagina niet; er is niets geschreven.')
            return 1
    doel.parent.mkdir(parents=True, exist_ok=True)
    doel.write_text(versleutel_pagina(pw, inhoud, onthoud_als), encoding='utf-8', newline='\n')
    print(f'Versleuteld geschreven: {doel.relative_to(ROOT)}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
