"""Dagelijkse AI-test voor TPI: wordt TPI genoemd als je een AI om een trainingsbureau vraagt?

Draait elke dag via .github/workflows/ai-zichtbaarheid.yml.
- Leest de vaste vragen en de te herkennen namen uit _tools/ai_zichtbaarheid.json.
- Stelt elke vraag aan elke AI waarvoor een sleutel is ingesteld (OPENAI_API_KEY,
  ANTHROPIC_API_KEY, GEMINI_API_KEY), steeds met zoeken op internet aan.
- Kijkt in het antwoord en in de bronnen welke bureaus genoemd worden.
- Bewaart alle metingen versleuteld in TPI/ai-zichtbaarheid/data.enc
  (de repo is openbaar, dus niets onversleuteld).
- Bouwt de pagina TPI/ai-zichtbaarheid/index.html, versleuteld met hetzelfde
  wachtwoord als de andere TPI-pagina's (geheim TPI_PW).

Zonder TPI_PW doet het script niets. Zonder sleutels bouwt het alleen de pagina.
Testen zonder internet: python _tools/ai_zichtbaarheid.py --proef (nepantwoorden).
"""
import base64
import datetime as dt
import gzip
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

ROOT = Path(__file__).resolve().parent.parent
CONF = ROOT / '_tools' / 'ai_zichtbaarheid.json'
MAP = ROOT / 'TPI' / 'ai-zichtbaarheid'
DATA = MAP / 'data.enc'
PAGINA = MAP / 'index.html'
ITER = 600000
ANTWOORD_DAGEN = 14  # volledige antwoorden zo lang bewaren; daarna alleen de uitkomst
PROEF = '--proef' in sys.argv


# ---------- versleuteling (zelfde methode als stappenplan-site/encrypt.py) ----------
def _sleutel(pw, salt):
    return PBKDF2HMAC(hashes.SHA256(), 32, salt, ITER).derive(pw.encode())


def versleutel(pw, data: bytes):
    salt, iv = os.urandom(16), os.urandom(12)
    return salt, iv, AESGCM(_sleutel(pw, salt)).encrypt(iv, data, None)


def ontsleutel(pw, salt, iv, ct):
    return AESGCM(_sleutel(pw, salt)).decrypt(iv, ct, None)


def b64(x):
    return base64.b64encode(x).decode()


def lees_data(pw):
    if not DATA.exists():
        return {'metingen': []}
    d = json.loads(DATA.read_text(encoding='utf-8'))
    raw = ontsleutel(pw, *(base64.b64decode(d[k]) for k in ('salt', 'iv', 'ct')))
    return json.loads(gzip.decompress(raw))


def schrijf_data(pw, data):
    raw = gzip.compress(json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode())
    salt, iv, ct = versleutel(pw, raw)
    DATA.write_text(json.dumps({'salt': b64(salt), 'iv': b64(iv), 'ct': b64(ct)}), encoding='utf-8')


# ---------- AI's bevragen ----------
def post(url, body, headers, timeout=180):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method='POST',
                                 headers={'content-type': 'application/json', **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def vraag_chatgpt(model, sleutel, vraag, land):
    d = post('https://api.openai.com/v1/responses',
             {'model': model, 'input': vraag,
              'tools': [{'type': 'web_search', 'user_location': {'type': 'approximate', 'country': land}}]},
             {'authorization': f'Bearer {sleutel}'})
    tekst, bronnen = [], []
    for item in d.get('output', []):
        if item.get('type') != 'message':
            continue
        for c in item.get('content', []):
            if c.get('type') == 'output_text':
                tekst.append(c.get('text', ''))
                for a in c.get('annotations', []):
                    if a.get('type') == 'url_citation' and a.get('url'):
                        bronnen.append({'url': a['url'], 'titel': a.get('title', '')})
    return '\n'.join(tekst), bronnen


def vraag_claude(model, sleutel, vraag, land):
    d = post('https://api.anthropic.com/v1/messages',
             {'model': model, 'max_tokens': 2500,
              'messages': [{'role': 'user', 'content': vraag}],
              'tools': [{'type': 'web_search_20250305', 'name': 'web_search', 'max_uses': 3,
                         'user_location': {'type': 'approximate', 'country': land}}]},
             {'x-api-key': sleutel, 'anthropic-version': '2023-06-01'})
    tekst, bronnen = [], []
    for c in d.get('content', []):
        if c.get('type') == 'text':
            tekst.append(c.get('text', ''))
            for a in c.get('citations') or []:
                if a.get('url'):
                    bronnen.append({'url': a['url'], 'titel': a.get('title', '')})
    return ''.join(tekst), bronnen


def vraag_gemini(model, sleutel, vraag, land):
    d = post(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',
             {'contents': [{'role': 'user', 'parts': [{'text': vraag}]}],
              'tools': [{'google_search': {}}]},
             {'x-goog-api-key': sleutel})
    cand = (d.get('candidates') or [{}])[0]
    tekst = ''.join(p.get('text', '') for p in cand.get('content', {}).get('parts', []))
    bronnen = []
    for ch in cand.get('groundingMetadata', {}).get('groundingChunks', []):
        w = ch.get('web') or {}
        # Gemini geeft een doorverwijs-link; de titel is meestal het domein van de bron.
        if w.get('uri') or w.get('title'):
            bronnen.append({'url': w.get('uri', ''), 'titel': w.get('title', '')})
    return tekst, bronnen


def vraag_proef(model, sleutel, vraag, land):
    import random
    namen = ['Bureau Tromp', 'Kantoor AI', 'ICM', 'Torpstra Performance Improvement', 'Springest', 'Xomnia']
    gekozen = random.sample(namen, 3)
    return ('Proefantwoord. Bekende aanbieders zijn ' + ', '.join(gekozen) + '.',
            [{'url': 'https://www.springest.nl/ai', 'titel': 'springest.nl'}])


VRAAG = {'chatgpt': vraag_chatgpt, 'claude': vraag_claude, 'gemini': vraag_gemini}


def domein(bron):
    host = urllib.parse.urlparse(bron.get('url', '')).hostname or ''
    if not host or 'vertexaisearch' in host or 'grounding-api' in host:
        host = (bron.get('titel') or '').strip().lower()
    host = host.lower()
    return host.removeprefix('www.')


def herken(tekst, bronnen, namen):
    """Geeft (genoemde namen in volgorde van eerste vermelding, namen alleen als bron)."""
    posities = {}
    for n in namen:
        for p in n['patronen']:
            m = re.search(p, tekst, flags=re.IGNORECASE)
            if m and (n['naam'] not in posities or m.start() < posities[n['naam']]):
                posities[n['naam']] = m.start()
    genoemd = sorted(posities, key=posities.get)
    doms = {domein(b) for b in bronnen}
    alleen_bron = [n['naam'] for n in namen if n['naam'] not in posities
                   and any(d == x or d.endswith('.' + x) for x in n.get('domeinen', []) for d in doms)]
    return genoemd, alleen_bron


def meet(conf, data, vandaag):
    namen = conf['namen']
    al = {(m['datum'], m['motor'], m['vraag']) for m in data['metingen'] if m.get('ok')}
    nieuw = 0
    for motor, mc in conf['motoren'].items():
        sleutel = os.environ.get(mc['sleutel'], '').strip()
        if not sleutel and not PROEF:
            print(f'{motor}: geen sleutel ({mc["sleutel"]}), overgeslagen')
            continue
        fn = vraag_proef if PROEF else VRAAG[motor]
        for v in conf['vragen']:
            if (vandaag, motor, v['id']) in al:
                continue
            rec = {'datum': vandaag, 'motor': motor, 'model': mc['model'], 'vraag': v['id'], 'ok': False}
            for poging in range(3):
                try:
                    tekst, bronnen = fn(mc['model'], sleutel, v['tekst'], conf.get('land', 'NL'))
                    genoemd, alleen_bron = herken(tekst + '\n' + ' '.join(b.get('titel', '') for b in bronnen),
                                                  bronnen, namen)
                    rec.update(ok=True, genoemd=genoemd, alleen_bron=alleen_bron,
                               domeinen=sorted({domein(b) for b in bronnen} - {''}),
                               antwoord=tekst[:6000],
                               bronnen=[b for b in bronnen if b.get('url')][:15])
                    break
                except urllib.error.HTTPError as e:
                    rec['fout'] = f'HTTP {e.code}: {e.read()[:300].decode(errors="replace")}'
                    if e.code in (400, 401, 403, 404):
                        break
                except Exception as e:  # noqa: BLE001  netwerkfout, time-out
                    rec['fout'] = f'{type(e).__name__}: {e}'[:300]
                time.sleep(5 * (poging + 1))
            data['metingen'] = [m for m in data['metingen']
                                if (m['datum'], m['motor'], m['vraag']) != (vandaag, motor, v['id'])]
            data['metingen'].append(rec)
            nieuw += 1
            print(f'{motor} {v["id"]}: {"ok" if rec["ok"] else "FOUT " + rec.get("fout", "")[:120]}')
    # oude antwoordteksten weggooien, uitkomst blijft
    grens = (dt.date.fromisoformat(vandaag) - dt.timedelta(days=ANTWOORD_DAGEN)).isoformat()
    for m in data['metingen']:
        if m['datum'] < grens:
            m.pop('antwoord', None)
            m.pop('bronnen', None)
    return nieuw


# ---------- pagina ----------
E = html.escape


def pct(a, b):
    return f'{round(100 * a / b)}%' if b else '–'


def bouw_pagina(conf, data, vandaag):
    motoren = conf['motoren']
    vragen = {v['id']: v for v in conf['vragen']}
    open_ids = {v['id'] for v in conf['vragen'] if v['soort'] == 'open'}
    eigen = next(n['naam'] for n in conf['namen'] if n.get('eigen'))
    hoofd = 'Bureau Tromp'
    ok = [m for m in data['metingen'] if m.get('ok')]
    actief = [k for k, mc in motoren.items() if any(m['motor'] == k for m in ok)]

    patronen = {n['naam']: n['patronen'] for n in conf['namen']}

    def in_vraag(vid, naam):
        # een naam die al in de vraag staat, telt voor die vraag niet mee (de AI herhaalt hem vaak)
        return any(re.search(p, vragen[vid]['tekst'], flags=re.IGNORECASE) for p in patronen.get(naam, []))

    def score(ms, naam):
        ms = [m for m in ms if m['vraag'] in open_ids and not in_vraag(m['vraag'], naam)]
        return sum(naam in m['genoemd'] for m in ms), len(ms)

    def periode(dagen):
        grens = (dt.date.fromisoformat(vandaag) - dt.timedelta(days=dagen - 1)).isoformat()
        return [m for m in ok if m['datum'] >= grens]

    laatste_dag = {k: max((m['datum'] for m in ok if m['motor'] == k), default=None) for k in motoren}

    # -- kaarten per AI
    kaarten = []
    for k, mc in motoren.items():
        if k not in actief:
            sleutel = mc['sleutel']
            kaarten.append(f'<div class="kaart leeg"><h3>{E(mc["naam"])}</h3><p>Nog geen metingen. '
                           f'Wacht op de sleutel <code>{sleutel}</code>.</p></div>')
            continue
        ld = laatste_dag[k]
        vandaag_ms = [m for m in ok if m['motor'] == k and m['datum'] == ld]
        rij = []
        for label, ms in (('Laatste meting (' + ld + ')', vandaag_ms),
                          ('Afgelopen 7 dagen', [m for m in periode(7) if m['motor'] == k]),
                          ('Afgelopen 30 dagen', [m for m in periode(30) if m['motor'] == k])):
            a, n = score(ms, eigen)
            b, nb = score(ms, hoofd)
            rij.append(f'<tr><td>{label}</td><td class="num"><b>{pct(a, n)}</b> <span class="klein">({a} van {n})</span></td>'
                       f'<td class="num">{pct(b, nb)} <span class="klein">({b} van {nb})</span></td></tr>')
        kaarten.append(f'<div class="kaart"><h3>{E(mc["naam"])}</h3><p class="klein">Model: {E(mc["model"])}</p>'
                       f'<table><tr><th></th><th>TPI genoemd</th><th>Bureau Tromp genoemd</th></tr>{"".join(rij)}</table></div>')

    # -- per vraag, laatste meting
    kop = ''.join(f'<th>{E(motoren[k]["naam"])}</th>' for k in actief)
    rijen = []
    for vid, v in vragen.items():
        cellen = []
        for k in actief:
            m = next((m for m in ok if m['motor'] == k and m['vraag'] == vid and m['datum'] == laatste_dag[k]), None)
            if not m:
                cellen.append('<td>–</td>')
                continue
            tpi = '<span class="ja">TPI ✓</span>' if eigen in m['genoemd'] else '<span class="nee">TPI ✗</span>'
            if eigen not in m['genoemd'] and eigen in m.get('alleen_bron', []):
                tpi = '<span class="half">TPI alleen als bron</span>'
            anderen = [n for n in m['genoemd'] if n != eigen]
            cellen.append(f'<td>{tpi}<br>{E(", ".join(anderen)) or "geen bekende bureaus"}</td>')
        soort = 'klantvraag' if v['soort'] == 'open' else 'vraag over TPI (telt niet mee)'
        rijen.append(f'<tr><td><b>{E(v["tekst"])}</b><br><span class="klein">{soort}</span></td>{"".join(cellen)}</tr>')
    per_vraag = (f'<table class="breed"><tr><th>Vraag</th>{kop}</tr>{"".join(rijen)}</table>' if actief else
                 '<p>Nog geen metingen.</p>')

    # -- verloop per dag
    dagen = sorted({m['datum'] for m in ok}, reverse=True)[:30]
    vk = ''.join(f'<th>{E(motoren[k]["naam"])}<br>TPI / Tromp</th>' for k in actief)
    vr = []
    for d in dagen:
        c = []
        for k in actief:
            ms = [m for m in ok if m['motor'] == k and m['datum'] == d]
            a, n = score(ms, eigen)
            b, nb = score(ms, hoofd)
            c.append(f'<td class="num">{pct(a, n)} / {pct(b, nb)}</td>' if n else '<td>–</td>')
        vr.append(f'<tr><td>{d}</td>{"".join(c)}</tr>')
    verloop = f'<table><tr><th>Datum</th>{vk}</tr>{"".join(vr)}</table>' if dagen else '<p>Nog geen metingen.</p>'

    # -- wie wordt het vaakst genoemd (30 dagen, klantvragen)
    p30 = [m for m in periode(30) if m['vraag'] in open_ids]
    teller = Counter(n for m in p30 for n in m['genoemd'] if not in_vraag(m['vraag'], n))
    dteller = Counter(d for m in p30 for d in m.get('domeinen', []))
    top = ''.join(f'<tr><td>{E(n)}</td><td class="num">{c}</td><td class="num">{pct(c, len(p30))}</td></tr>'
                  for n, c in teller.most_common(15))
    topd = ''.join(f'<tr><td>{E(d)}</td><td class="num">{c}</td></tr>' for d, c in dteller.most_common(15))
    wie = (f'<div class="twee"><div><h3>Genoemde bureaus</h3><table><tr><th>Bureau</th><th>Keer</th><th>Van alle antwoorden</th></tr>{top}</table>'
           f'<p class="klein">Alleen bureaus uit onze lijst worden herkend. Een onbekend bureau zie je bij de bronnen of in de antwoorden.</p></div>'
           f'<div><h3>Meest gebruikte bronnen (websites)</h3><table><tr><th>Website</th><th>Keer</th></tr>{topd}</table></div></div>'
           if p30 else '<p>Nog geen metingen.</p>')

    # -- laatste antwoorden
    ant = []
    for vid, v in vragen.items():
        blokken = []
        for k in actief:
            m = next((m for m in ok if m['motor'] == k and m['vraag'] == vid and m['datum'] == laatste_dag[k]), None)
            if not m or 'antwoord' not in m:
                continue
            br = ''.join(f'<li><a href="{E(b["url"])}" rel="noopener noreferrer" target="_blank">{E(b.get("titel") or domein(b))}</a></li>'
                         for b in m.get('bronnen', []))
            blokken.append(f'<h4>{E(motoren[k]["naam"])} ({m["datum"]})</h4><div class="antwoord">{E(m["antwoord"])}</div>'
                           + (f'<p><b>Bronnen</b></p><ul>{br}</ul>' if br else ''))
        if blokken:
            ant.append(f'<details><summary>{E(v["tekst"])}</summary>{"".join(blokken)}</details>')
    antwoorden = ''.join(ant) or '<p>Nog geen antwoorden.</p>'

    fouten = [m for m in data['metingen'] if not m.get('ok') and m['datum'] == vandaag]
    foutblok = (f'<div class="let"><b>Let op:</b> {len(fouten)} vragen gaven vandaag een fout '
                f'(bijvoorbeeld: {E(fouten[0].get("fout", "")[:160])}).</div>') if fouten else ''

    return vul(SJABLOON,
        vandaag=vandaag, kaarten=''.join(kaarten), per_vraag=per_vraag, verloop=verloop, wie=wie,
        antwoorden=antwoorden, foutblok=foutblok, aantal_open=len(open_ids),
        status=('Actief voor: ' + ', '.join(motoren[k]['naam'] for k in actief)) if actief
        else 'Nog niet gestart: de robot wacht op de sleutels van de AI-diensten (zie tabblad "Zo werkt de test").')


def vul(sjabloon, **waarden):
    for k, v in waarden.items():
        sjabloon = sjabloon.replace('[[' + k + ']]', str(v))
    return sjabloon


def versleutel_pagina(pw, inhoud):
    salt, iv, ct = versleutel(pw, inhoud.encode())
    return SLOT.replace('%S%', b64(salt)).replace('%I%', b64(iv)).replace('%C%', b64(ct)).replace('%N%', str(ITER))


def main():
    pw = os.environ.get('TPI_PW', '')
    if not pw:
        print('Geen TPI_PW ingesteld; niets gedaan (nooit onversleuteld publiceren).')
        return 0
    conf = json.loads(CONF.read_text(encoding='utf-8'))
    MAP.mkdir(parents=True, exist_ok=True)
    vandaag = os.environ.get('MEETDATUM') or dt.datetime.now(dt.timezone.utc).date().isoformat()
    data = lees_data(pw)
    nieuw = 0 if '--alleen-pagina' in sys.argv else meet(conf, data, vandaag)
    if nieuw or not DATA.exists():
        schrijf_data(pw, data)
    PAGINA.write_text(versleutel_pagina(pw, bouw_pagina(conf, data, vandaag)), encoding='utf-8')
    if '--open' in sys.argv:  # alleen lokaal: onversleutelde versie om te bekijken
        Path(sys.argv[sys.argv.index('--open') + 1]).write_text(bouw_pagina(conf, data, vandaag), encoding='utf-8')
    print(f'{nieuw} nieuwe metingen; pagina bijgewerkt.')
    return 0


SLOT = (Path(__file__).resolve().parent / 'ai_zichtbaarheid_slot.html').read_text(encoding='utf-8')
SJABLOON = (Path(__file__).resolve().parent / 'ai_zichtbaarheid_pagina.html').read_text(encoding='utf-8')

if __name__ == '__main__':
    sys.exit(main())
