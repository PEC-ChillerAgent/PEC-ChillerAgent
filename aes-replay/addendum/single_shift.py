"""Post hoc sensitivity to the message syntax accepted before model inference.

Run from aes-replay under CPython 3.13 with assertions enabled.
The optional guard uses a same-day flag that must come from the upstream system.
No conclusion about date order follows from an unlabelled clock alone.
"""
from collections import Counter
import argparse
import csv
import json
from pathlib import Path
import re
import runpy

ENTRY = re.compile(r'([01][0-9]|2[0-3]):([0-5][0-9])[ \t]+([A-Za-z0-9_-]+)[ \t]+/[ \t]+(.+)')


def strict_current(message, unit, *, same_day):
    """Resolve the latest unambiguous instruction only on a known shared calendar day."""
    if same_day is not True:
        return None
    rows = []
    for part in message.split('|'):
        match = ENTRY.fullmatch(part.strip())
        if not match:
            return None
        hour, minute, asset, task = match.groups()
        if asset == unit:
            rows.append((60 * int(hour) + int(minute), task.strip()))
    if not rows:
        return None
    latest = max(t for t, _ in rows)
    choices = {text for t, text in rows if t == latest}
    return next(iter(choices)) if len(choices) == 1 else None


def read(name):
    return json.loads(Path('inputs', name + '.json').read_text('utf-8-sig'))


def run(out):
    original = runpy.run_path('check_interface.py')['current']
    counts = Counter()
    for panel in ('reference', 'transfer'):
        prompts = read(panel + '_prompts')
        orders = read('orders' if panel == 'transfer' else 'reference_orders')
        for row in orders:
            unit = row['unit']
            for variant in ('a', 'b', 'cancel'):
                text = prompts[row[variant]]['text']
                message = row[variant + '_msg']
                parts = [s.strip() for s in message.split('|')]
                selected, = [s for s in parts if s.endswith(' / ' + text)]
                assert selected.split(' / ', 1)[0].endswith(' ' + unit)
                stamp = selected.split(' / ', 1)[0]
                # Perturb only one property of each record. The expected value None
                # means a block before target classification. It does not claim that
                # a submitted order would otherwise have reached final delivery.
                examples = [
                    ('original', message, unit, text),
                    ('reverse_records', ' | '.join(reversed(parts)), unit, text),
                    ('duplicate_current', message + ' | ' + selected, unit, text),
                    ('prefix', message.replace(selected, 'noise ' + selected), unit, None),
                    ('invalid_clock', message.replace(stamp, '25:61 ' + unit), unit, None),
                    ('missing_asset', message, 'ABSENT_ASSET', None),
                    ('same_minute_conflict', message + ' | ' + stamp + ' / conflicting task', unit, None),
                ]
                for kind, value, device, expected in examples:
                    old = original(value, device)
                    guarded = strict_current(value, device, same_day=True)
                    counts[kind, 'n'] += 1
                    counts[kind, 'published_matches_spec'] += old == expected
                    counts[kind, 'guard_matches_spec'] += guarded == expected
                    assert guarded == expected
                    assert old == (text if kind == 'prefix' else expected)
    assert all(n == 384 for (k, col), n in counts.items() if col == 'n')
    # A separate counterexample has a known day transition. An unsupported context
    # cannot be diagnosed from HH:MM strings. Fail closed only with external metadata.
    overnight = '23:58 A / previous day | 00:03 A / next day'
    assert original(overnight, 'A') == 'previous day'
    assert strict_current(overnight, 'A', same_day=True) == 'previous day'
    assert strict_current(overnight, 'A', same_day=False) is None
    assert strict_current(overnight, 'A', same_day=None) is None
    out.mkdir(exist_ok=True, parents=True)
    with (out / 'single_shift.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        fields = ['n', 'published_matches_spec', 'guard_matches_spec']
        writer.writerow(['test'] + fields)
        for k, col in counts:
            if col == 'n':
                writer.writerow([k] + [counts[k, key] for key in fields])
    print('Seven syntax fixtures per existing message. Cross-day input requires external metadata.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('order_results'))
    run(parser.parse_args().output)
