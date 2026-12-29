"""Water-side consistency in an anonymized example from the EEWH-GF manual.

Supply the manual PDF separately. No individual observations are written.
    python -B example_water.py /path/to/manual.pdf --out .
Tested with Python 3.13 and PyMuPDF 1.28.2.

Architecture and Building Research Institute, Ministry of the Interior.
Green Building Evaluation Manual for Factory (EEWH-GF). 2015 edition.
New Taipei City, August 2014. Appendix 4, pp. 48, 53-55 (PDF pp. 59, 64-66).
ISBN 978-986-04-2016-6. The 2015 edition date is on the cover.
"""
from datetime import datetime, timedelta
from decimal import Decimal as D, getcontext
from pathlib import Path
from hashlib import sha256
from statistics import mean
import argparse
import json
import re
import pymupdf

URL = 'https://ws.moi.gov.tw/001/Upload/436/relfile/12414/218734/78a7afe1-7851-4118-96bd-3384c0b7e5df.pdf#page=64'
EXPECTED = '5af1e3854cacdd365e1e87d88b194541745b355ae16264a4b06782cd69558815'
getcontext().prec = 40
KW_PER_TON = D('3.51685284')
# Convert L/min to cubic meters per hour, then K times volumetric flow to kW.
FACTOR = D('995.586') * D('4.184') * D('0.06') / 3600


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def calculate(path):
    raw = path.read_bytes()
    digest = sha256(raw).hexdigest()
    require(digest == EXPECTED, f'PDF SHA-256 differs from study file ({digest})')
    with pymupdf.open(stream=raw, filetype='pdf') as pdf:
        # Read direct from PDF in memory. No cached transcription is used.
        example, method, summary, series = [' '.join(pdf[i-1].get_text().split())
                                             for i in (59, 64, 65, 66)]
    require('\u7bc4\u4f8b' in example and 'CHU-2' in method, 'Example label or unit not found')
    require('CHU-2' in summary and 'CH2' in series, 'Expected CHU-2/CH2 notation')
    require('\u5be6\u969b\u6e2c\u8a66\u5e73\u5747\u503c' in summary, 'Expected test averages')
    watts = re.search(r'\(KW\)\s+767\.7\s+(\d+)\s+4\b', summary)
    require(watts and int(watts[1]) == 711, 'Expected 711 kW summary value')
    header = series.split('1 2011/8/3', 1)[0]
    require(header.count('LPM') == 2 and header.count('USRT') == 3, 'Expected paired water data')
    require('KW' not in header.upper() and '\u529f\u7387' not in header, 'Check power column')
    # Each row reports four temperatures, two differences, two flows, two capacities,
    # nominal capacity and percentage load. The test average has no pointwise timestamp.
    matched = re.findall(r'(\d+) 2011/8/3 (.*?)(?= \d+ 2011/8/3|$)', series)
    require(len(matched) == 62, 'Incomplete time series')
    rows = []
    start = datetime.strptime('2011/8/3 14:25:50', '%Y/%m/%d %H:%M:%S')
    for n, (identifier, content) in enumerate(matched):
        tm, *fields = content.split()
        require(int(identifier) == n+1 and len(fields) == 12, 'Invalid row')
        require(tm == (start + timedelta(seconds=10*n)).strftime('%H:%M:%S'), 'Time gap')
        co, ci, dc, fc, h_rt, eo, ei, de, fe, q_rt, rated, load = map(D, fields)
        require(rated == 1300 and min(co-ci, ei-eo, fe, fc, q_rt, h_rt) > 0, 'Invalid data')
        require(max(abs(dc-(co-ci)), abs(de-(ei-eo))) <= D('0.1'), 'Temperature difference')
        # Use differences of the two displayed temperatures for the primary calculation.
        # Repeat with the printed differential to show the effect of published precision.
        q = FACTOR * fe * (ei-eo)
        h = FACTOR * fc * (co-ci)
        q_ref, h_ref = KW_PER_TON * q_rt, KW_PER_TON * h_rt
        rows.append(dict(Q_kW=q, H_kW=h, Q_RT=q_rt, H_RT=h_rt,
                         Q_ape_pct=100*abs(q/q_ref-1), H_ape_pct=100*abs(h/h_ref-1),
                         Q_ape_delta_pct=100*abs(FACTOR*fe*de/q_ref-1),
                         H_ape_delta_pct=100*abs(FACTOR*fc*dc/h_ref-1),
                         E_unequal_delta=int(ei-eo != de), C_unequal_delta=int(co-ci != dc)))
    stats = dict(source=URL, sha256=digest, observations=len(rows), spacing_s=10,
                 reported_test_average_kW=int(watts[1]), observations_with_point_power=0,
                 scope='Anonymized example. No power-dependent quantity at any time point.',
                 power_boundary='No independent whole-unit scope or timestamp-level power data in the table.')
    for k in ('Q_kW', 'H_kW', 'Q_RT', 'H_RT', 'Q_ape_pct', 'H_ape_pct',
              'Q_ape_delta_pct', 'H_ape_delta_pct'):
        for metric in [min, max, mean]:
            stats[k + '_' + metric.__name__] = round(float(metric(r[k] for r in rows)), 6)
    for k in ('E_unequal_delta', 'C_unequal_delta'):
        stats[k] = sum(r[k] for r in rows)
    return stats


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', type=Path)
    parser.add_argument('--out', type=Path, default=Path('.'))
    args = parser.parse_args()
    result = calculate(args.pdf)
    args.out.mkdir(exist_ok=True, parents=True)
    with (args.out / 'example_water.json').open('w', encoding='utf-8', newline='\n') as f:
        json.dump(result, f, indent=2)
        f.write('\n')
