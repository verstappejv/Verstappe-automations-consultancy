"""De controle moet klantbestanden en geheimen tegenhouden, en gewone code doorlaten."""

import shutil
import subprocess
from pathlib import Path

import pytest
from controle_commit import controleer_inhoud, controleer_pad

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    'pad',
    [
        'klanten.csv',
        'lokaal/Klanten.XLSX',
        'TPI/diep/x.xls',
        'TPI-data/a.txt',
        '.env',
        '_tools/marktinzicht/concurrenten.json',
        'lokaal/.env.local',
    ],
)
def test_verboden_paden(pad):
    assert controleer_pad(pad)


@pytest.mark.parametrize('pad', ['TPI/index.html', '_tools/ai_zichtbaarheid.json', 'lokaal/linkedin.py'])
def test_gewone_paden(pad):
    assert controleer_pad(pad) is None


# In stukken geschreven, zodat dit testbestand zelf niet op een geheim lijkt.
@pytest.mark.parametrize(
    'tekst',
    [
        '-----BEGIN ' + 'PRIVATE KEY-----',
        'sk-' + 'ant-api03-' + 'x' * 30,
        'AI' + 'za' + 'x' * 35,
        'EA' + 'A' + 'x' * 70,
        'SERPAPI_' + 'KEY=' + 'a1' * 20,
        '$env:TPI_' + 'PW="' + 'nepwachtwoord1"',
    ],
)
def test_geheimen_herkend(tekst):
    assert controleer_inhoud(tekst)


@pytest.mark.parametrize(
    'tekst',
    [
        'TPI_PW: ${{ secrets.TPI_PW }}',
        "KEY = os.environ.get('SERPAPI_KEY', '').strip()",
        '$env:TPI_PW="..."',
        '"sleutel": "OPENAI_API_KEY"',
    ],
)
def test_gewone_code_mag(tekst):
    assert controleer_inhoud(tekst) == []


def test_echte_commit_geweigerd(tmp_path):
    """Van begin tot eind: een echte commit in een wegwerp-opslagplaats."""

    def git(*args):
        return subprocess.run(['git', *args], cwd=tmp_path, capture_output=True, text=True, encoding='utf-8')

    shutil.copytree(ROOT / '.githooks', tmp_path / '.githooks')
    (tmp_path / '.githooks' / 'pre-commit').chmod(0o755)
    (tmp_path / '_tools' / 'marktinzicht').mkdir(parents=True)
    shutil.copy(ROOT / '_tools' / 'marktinzicht' / 'controle_commit.py', tmp_path / '_tools' / 'marktinzicht')
    git('init')
    for naam, waarde in (
        ('user.name', 'test'),
        ('user.email', 'test@example.invalid'),
        ('core.hooksPath', '.githooks'),
    ):
        git('config', naam, waarde)

    (tmp_path / 'goed.txt').write_text('gewone tekst', encoding='utf-8')
    git('add', 'goed.txt')
    assert git('commit', '-m', 'goed').returncode == 0

    geheim = 'nepwachtwoord123'
    (tmp_path / 'klanten.csv').write_text('a;b', encoding='utf-8')
    (tmp_path / 'fout.py').write_text('TPI_' + f'PW = "{geheim}"', encoding='utf-8')
    git('add', '-f', 'klanten.csv', 'fout.py')
    uitkomst = git('commit', '-m', 'fout')
    assert uitkomst.returncode != 0
    assert 'klanten.csv' in uitkomst.stderr
    assert 'fout.py' in uitkomst.stderr
    assert geheim not in uitkomst.stdout + uitkomst.stderr
