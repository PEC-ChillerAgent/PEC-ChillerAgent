"""Independent timing sensitivity on the ASHRAE RP-1043 normal-operation workbook.

Run with Python 3.13 and xlrd 2.0.2, e.g.
    python -B timing_sensitivity.py /path/to/normal.xls --out .
The original workbook is required separately. Only aggregate data are written.
The workbook kW column is used as a chiller input by convention. This does
not verify the meter boundary or synchronization of the physical sensors.
"""
import argparse
import csv
from decimal import Decimal as D, getcontext, ROUND_HALF_UP
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean, median
import xlrd

getcontext().prec = 40
EXPECTED = '9fe558b759f1cff1419b786cbde49ae3507240d05f17bf7ba153e2c27ae06c54'
KW_PER_TON = D('3.51685284')
# Fahrenheit temperature differences and US gal/min to kW
FACTOR = D('995.586') * D('4.184') * D('0.22712470704') * 5 / (9 * 3600)
KEYS = ('TEI', 'TEO', 'TCI', 'TCO', 'FWE', 'FWC', 'kW')
FIELDS = KEYS + ('Evap Tons', 'Cond Tons', 'COP', 'Heat Balance (kW)', 'Unit Status', 'Active Fault')


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def rounding(x, decimals):
    return x.quantize(D(1).scaleb(-decimals), rounding=ROUND_HALF_UP)


def read_workbook(path):
    filebytes = path.read_bytes()
    digest = sha256(filebytes).hexdigest()
    require(digest == EXPECTED, f'Workbook SHA-256 differs from study file ({digest})')
    book = xlrd.open_workbook(file_contents=filebytes, on_demand=True)
    reduced = book.sheet_by_name('Reduced Data Set')
    steady = book.sheet_by_name('Steady States')
    full = book.sheet_by_name('Complete Data Set')
    require((reduced.nrows, steady.nrows, full.nrows) == (434, 28, 5192), 'Unexpected dimensions')
    header = reduced.row_values(0)
    require(header[1:] == steady.row_values(0)[1:] == full.row_values(0)[1:], 'Column mismatch')
    idx = {name: header.index(name) for name in FIELDS}
    require(header[0] == 'Time (minutes)', 'Expected minutes on reduced sheet')
    def row(sheet, i):
        return {name: D(str(sheet.cell_value(i, c))) for name, c in idx.items()}
    times = {i: D(str(reduced.cell_value(i, 0))) for i in range(1, reduced.nrows)}
    records = {i: row(reduced, i) for i in times}
    for i, record in records.items():
        k = 1 + 12 * (i - 1)
        require(abs(D(str(full.cell_value(k, 0))) / 60 - times[i]) < D('1e-8'), 'Time mismatch')
        require(record == row(full, k), 'Full and reduced input or output mismatch')
    # Locate each steady-state test by its unique five-row mean in all seven inputs.
    # Confirm the remaining 58 non-index workbook columns as a separate check.
    removed = set()
    for test in range(1, steady.nrows):
        target = row(steady, test)
        matches = [i for i in range(1, reduced.nrows - 4)
                   if all(abs(sum(records[j][k] for j in range(i, i+5)) / 5 - target[k])
                          < D('1e-6') for k in KEYS)]
        require(len(matches) == 1, 'Nonunique source window')
        window = set(range(matches[0], matches[0] + 5))
        require(removed.isdisjoint(window), 'Steady source windows overlap')
        for col in range(1, reduced.ncols):
            value = sum(D(str(reduced.cell_value(i, col))) for i in window) / 5
            require(abs(value - D(str(steady.cell_value(test, col)))) < D('1e-6'), 'Mean mismatch')
        removed.update(window)
    book.release_resources()
    candidates = sorted(records.keys() - removed)
    eligible = [i for i in candidates if records[i]['Unit Status'] == 20 and records[i]['Active Fault'] == 0]
    require((len(removed), len(candidates), len(eligible)) == (135, 298, 290), 'Count mismatch')
    return records, times, eligible, removed


def calculate(record):
    q = FACTOR * record['FWE'] * (record['TEI'] - record['TEO'])
    h = FACTOR * record['FWC'] * (record['TCO'] - record['TCI'])
    p = record['kW']
    require(min(record['FWE'], record['FWC'], p, q, h) > 0, 'Nonpositive value')
    return q, h, p, q/p, h-q-p


def metrics(water, power):
    q, h, _, _, _ = water
    p = power[2]
    return q / p, h - q - p


def summarize(pairs, physical, times, offset, earlier):
    deltas, cop_deltas, separations = [], [], []
    closer, tie, changed_b, changed_k, closer_and_changed = 0, 0, 0, 0, 0
    for a, b in pairs:
        require(b == a + 1 and times[b] > times[a], 'Invalid pair')
        separations.append(times[b] - times[a])
        # For earlier power keep the later water readings, and conversely for later power.
        i, j = (b, a) if earlier else (a, b)
        k0, b0 = metrics(physical[i], physical[i])
        k1, b1 = metrics(physical[i], physical[j])
        require(abs((b1-b0) - (physical[i][2]-physical[j][2])) < D('1e-30'), 'Shift sign')
        down = abs(b1) < abs(b0)
        changed = rounding(b1, 1) != rounding(b0, 1)
        closer += down
        tie += abs(b1) == abs(b0)
        changed_b += changed
        changed_k += rounding(k1, 2) != rounding(k0, 2)
        closer_and_changed += changed and down
        deltas.append(abs(b1 - b0))
        cop_deltas.append(abs(k1 - k0))
    return dict(start_in_run=offset + 1,
                power_relative_to_water='Earlier' if earlier else 'Later',
                n_pairs=len(pairs), residual_closer_to_zero=closer, tied_abs_residual=tie,
                residual_farther_from_zero=len(pairs)-closer-tie,
                changed_B_at_0p1_kW=changed_b, changed_COP_at_0p01=changed_k,
                changed_B_and_closer=closer_and_changed,
                median_abs_delta_B_kW=rounding(median(deltas), 3),
                max_abs_delta_B_kW=rounding(max(deltas), 3),
                median_abs_delta_COP=rounding(median(cop_deltas), 4),
                max_abs_delta_COP=rounding(max(cop_deltas), 4),
                min_interval_minutes=rounding(min(separations), 3),
                max_interval_minutes=rounding(max(separations), 3))


def main(path, out):
    records, times, keep, removed = read_workbook(path)
    physical = {i: calculate(records[i]) for i in keep}
    runs = []
    for i in keep:
        if not runs or i != runs[-1][-1]+1:
            runs.append([])
        runs[-1].append(i)
    require(len(runs) == 28, 'Run count')
    comparisons = []
    for offset in [0, 1]:
        # Windows cannot bridge a discarded row or share readings within a given offset.
        pairs = [(a, b) for run in runs for a, b in zip(run[offset::2], run[offset+1::2])]
        require(len({x for pair in pairs for x in pair}) == 2*len(pairs), 'Row reuse')
        require(len(pairs) == (144 if offset == 0 else 118), 'Pair count')
        for earlier in [True, False]:
            comparisons.append(summarize(pairs, physical, times, offset, earlier))
    stats = dict(workbook_sha256=EXPECTED, sheet='Reduced Data Set',
                 total=len(records), steady_source_excluded=len(removed),
                 status_or_fault_excluded=len(records)-len(removed)-len(keep),
                 eligible=len(keep), contiguous_runs=len(runs))
    for name, idx, field, factor in [('Q', 0, 'Evap Tons', KW_PER_TON),
                                     ('H', 1, 'Cond Tons', KW_PER_TON),
                                     ('COP', 3, 'COP', D(1)),
                                     ('B', 4, 'Heat Balance (kW)', D(-1))]:
        values = [physical[i][idx] for i in keep]
        reference = [factor * records[i][field] for i in keep]
        err = [abs(x - y) for x, y in zip(values, reference)]
        stats[name + '_min'] = float(rounding(min(values), 4))
        stats[name + '_max'] = float(rounding(max(values), 4))
        if name == 'B':
            stats['B_MAD_kW'] = float(rounding(mean(err), 6))
        else:
            stats[name + '_MAPD_pct'] = float(rounding(mean([100*d/y for d, y in zip(err, reference)]), 6))
    out.mkdir(exist_ok=True, parents=True)
    with (out / 'timing_pairs.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=comparisons[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(comparisons)
    with (out / 'timing_workbook.json').open('w', encoding='utf-8', newline='\n') as f:
        json.dump(stats, f, indent=2)
        f.write('\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workbook', type=Path)
    parser.add_argument('--out', type=Path, default=Path('.'))
    args = parser.parse_args()
    main(args.workbook, args.out)
