"""Haalt Google Trends-gegevens op via SerpApi en schrijft TPI/marktanalyse/trends.json.

Draait wekelijks via .github/workflows/trends.yml. Nodig: geheim SERPAPI_KEY in de repo.
Zonder sleutel doet het script niets (en verandert er niets aan de site).

Google Trends geeft geen aantallen zoekopdrachten, alleen een relatieve score (0-100).
Per vergelijking passen maar 5 termen; daarom zit in elke vergelijking hetzelfde anker,
zodat alle termen op dezelfde schaal komen (100 = hoogste week van alle termen samen).
Alleen standaardbibliotheek, geen extra pakketten.
"""
import datetime as dt
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONF = ROOT / 'TPI' / 'marktanalyse' / 'zoektermen.json'
UIT = ROOT / 'TPI' / 'marktanalyse' / 'trends.json'
KEY = os.environ.get('SERPAPI_KEY', '').strip()


def vraag(params):
    params = {**params, 'engine': 'google_trends', 'api_key': KEY, 'hl': 'nl', 'tz': '-60'}
    url = 'https://serpapi.com/search.json?' + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=90) as r:
        data = json.load(r)
    if data.get('error'):
        raise RuntimeError(data['error'])
    return data


def gemiddelde(v):
    v = [x for x in v if x is not None]
    return sum(v) / len(v) if v else 0


def main():
    if not KEY:
        print('Geen SERPAPI_KEY ingesteld; niets opgehaald.')
        return 0
    conf = json.loads(CONF.read_text(encoding='utf-8'))
    anker, geo, periode = conf['anker'], conf.get('geo', 'NL'), conf.get('periode', 'today 5-y')
    termen = []
    for g in conf['groepen']:
        for t in g['termen']:
            if t not in termen and t != anker:
                termen.append(t)
    fouten, datums, reeksen, ankerbasis = [], None, {}, None
    for i in range(0, len(termen), 4):
        batch = [anker] + termen[i:i + 4]
        try:
            d = vraag({'q': ','.join(batch), 'geo': geo, 'date': periode, 'data_type': 'TIMESERIES'})
            tl = d.get('interest_over_time', {}).get('timeline_data', [])
            if not tl:
                raise RuntimeError('geen tijdreeks ontvangen')
            ds = [p['date'] for p in tl]
            per = {q: [] for q in batch}
            for p in tl:
                for v in p.get('values', []):
                    if v.get('query') in per:
                        per[v['query']].append(v.get('extracted_value'))
            if datums is None:
                datums = ds
            if len(ds) != len(datums):
                raise RuntimeError('andere datums dan de eerste vergelijking')
            a = gemiddelde(per[anker])
            if ankerbasis is None:
                ankerbasis = a
                reeksen[anker] = per[anker]
            factor = (ankerbasis / a) if a else 1.0
            for q in batch[1:]:
                reeksen[q] = [None if x is None else x * factor for x in per[q]]
        except Exception as e:  # doorgaan met de rest
            fouten.append(f'{", ".join(batch)}: {e}')
    if not reeksen:
        print('Niets opgehaald:', fouten)
        return 1
    top = max((x for r in reeksen.values() for x in r if x is not None), default=0) or 1
    reeksen = {q: [None if x is None else round(x * 100 / top, 1) for x in r] for q, r in reeksen.items()}
    gerelateerd = {}
    for q in [anker] + termen:
        try:
            d = vraag({'q': q, 'geo': geo, 'date': periode, 'data_type': 'RELATED_QUERIES'})
            rq = d.get('related_queries', {})
            gerelateerd[q] = {k: [{'q': x.get('query'), 'v': x.get('value')} for x in rq.get(k, [])[:10]]
                              for k in ('rising', 'top')}
        except Exception as e:
            fouten.append(f'gerelateerd {q}: {e}')
    uit = {'opgehaald': dt.date.today().isoformat(), 'bron': 'Google Trends via SerpApi',
           'geo': geo, 'periode': periode, 'anker': anker, 'groepen': conf['groepen'],
           'datums': datums, 'reeksen': reeksen, 'gerelateerd': gerelateerd, 'fouten': fouten}
    UIT.write_text(json.dumps(uit, ensure_ascii=False, indent=1), encoding='utf-8')
    print('ok', len(reeksen), 'termen,', len(gerelateerd), 'gerelateerd,', len(fouten), 'fouten')
    return 0


if __name__ == '__main__':
    sys.exit(main())
