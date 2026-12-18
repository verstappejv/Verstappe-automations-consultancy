"""Weigert een commit met klantbestanden of geheimen. De opslagplaats is openbaar.

Wordt gestart door .githooks/pre-commit. Kijkt naar wat er klaarstaat voor de commit
(niet naar de bestanden op schijf), want dat is wat er openbaar zou worden.
Een gevonden geheim wordt nooit getoond: alleen het bestand en het soort geheim.
"""

import re
import subprocess
import sys
from pathlib import PurePosixPath

# Strenger dan gevraagd: in de hele opslagplaats, niet alleen in lokaal/ en de hoofdmap.
VERBODEN_SOORTEN = {'.csv', '.xls', '.xlsx', '.xlsm'}

GEHEIMEN = {
    'privésleutel (bijvoorbeeld van een serviceaccount)': r'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----',
    'sleutel van Anthropic of OpenAI': r'\bsk-[A-Za-z0-9_-]{20,}',
    'sleutel van Google': r'\bAIza[0-9A-Za-z_-]{35}',
    'token van Meta': r'\bEAA[0-9A-Za-z]{60,}',
    'token van GitHub': r'\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})',
    'ingevuld geheim': (
        r'(?:SERPAPI_KEY|BING_API_KEY|GOOGLE_SA_JSON|TPI_PW|META_AD_TOKEN|OPENAI_API_KEY|ANTHROPIC_API_KEY|GEMINI_API_KEY)'
        r'["\']?\s*[=:]\s*["\']?(?!\.\.\.)[A-Za-z0-9!@#%^&*_+-]{8,}'
    ),
}


def git(*args):
    return subprocess.run(['git', *args], check=True, capture_output=True).stdout


def controleer_pad(pad):
    """Geeft de reden waarom dit pad niet mee mag, of None."""
    p = PurePosixPath(pad.lower())
    if p.suffix in VERBODEN_SOORTEN:
        return 'gegevensbestand (csv of Excel)'
    if 'tpi-data' in p.parts:
        return 'map met klantgegevens'
    if p.parent.name == 'marktinzicht' and p.suffix == '.json':
        return 'werklijst met interne opmerkingen'
    if p.name == '.env' or p.name.startswith('.env.'):
        return 'bestand met geheimen'
    return None


def controleer_inhoud(tekst):
    return [soort for soort, patroon in GEHEIMEN.items() if re.search(patroon, tekst)]


def main():
    uit = git('diff', '--cached', '--name-only', '--diff-filter=d', '-z').decode('utf-8')
    problemen = []
    for pad in filter(None, uit.split('\0')):
        if reden := controleer_pad(pad):
            problemen.append(f'{pad}: {reden}')
            continue
        tekst = git('show', f':{pad}').decode('utf-8', errors='replace')
        problemen += [f'{pad}: {soort}' for soort in controleer_inhoud(tekst)]
    if problemen:
        print('Commit geweigerd. Dit mag niet in de openbare opslagplaats:', file=sys.stderr)
        for probleem in problemen:
            print(f'  - {probleem}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
