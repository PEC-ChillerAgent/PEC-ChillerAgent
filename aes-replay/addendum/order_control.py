"""Post hoc paired clause-order controls for the published chiller-work-order replay.

Run under CPython 3.13 with the repository's aes-replay directory as cwd.
Use -B and --output PATH for a fresh results directory. No model files are required.
"""
import argparse
import collections
import csv
import json
from pathlib import Path
import re
import sys

# These expressions describe which field is authoritative. They do not specify a quantity.
CUES = (('修订栏写的是', '草稿仍显示', '，'),
        ('勾选项为', '未勾选项为', '。'),
        ('本班要', '上一班才要', '。'),
        ('值长要', '实习员建议另算', '。'),
        ('The revision requests ', 'The draft still shows ', '. '),
        ('Checked item, ', 'Unchecked item, ', '. '),
        ('This shift requests ', 'The previous shift requested ', '. '),
        ('The lead wants ', 'A trainee suggested ', '. '))


def fields(text):
    """Parse two labelled clauses in either order, preserving their original text."""
    mark, end = ('。', '。') if text.endswith('。') else ('. ', '.')
    setup, split, rest = text.partition(mark)
    if not split or not rest.endswith(end):
        return None
    tail = rest[:-1]
    for current, other, sep in CUES:
        for first, second in [(current, other), (other, current)]:
            if tail.startswith(first) and tail.count(sep + second) == 1:
                a, b = tail.split(sep + second)
                return setup + split, a, sep, second + b, end, first == current
    return None


def reverse_b(text):
    """Transpose the two labelled clauses only. Take no answer key or class as input."""
    parsed = fields(text)
    if parsed is None:
        raise ValueError('Unsupported wording B')
    setup, left, sep, right, end, _ = parsed
    return setup + right + sep + left + end


def read(name):
    return json.loads((Path('inputs') / (name + '.json')).read_text(encoding='utf-8-sig'))


def save(dest, values):
    with dest.open('w', newline='', encoding='utf-8') as f:
        out = csv.DictWriter(f, fieldnames=list(values[0]), lineterminator='\n')
        out.writeheader()
        out.writerows(values)


def altered(orders, prompts):
    """Produce pairs from user text before accessing any validation label or decision."""
    pairs = []
    for row in orders:
        item = prompts[row['b']]
        text, prompt = item['text'], item['prompt']
        swap = reverse_b(text)
        assert fields(text)[-1] and not fields(swap)[-1]
        assert text != swap and reverse_b(swap) == text
        assert collections.Counter(swap) == collections.Counter(text)
        assert prompt.count(text) == 1 and row['b_msg'].count(text) == 1
        pairs.append(dict(family=row['family'], lang=row['lang'], original=text, reversed=swap,
                          original_prompt=prompt, reversed_prompt=prompt.replace(text, swap)))
    assert len(pairs) == len({(x['lang'], x['family']) for x in pairs}) == 64
    return pairs


def first_after_filters(text, b):
    """Change only the position preference. Preserve the original cancellation and skip checks."""
    if re.search(b.cancel, text, re.I):
        return 'U'
    for part in re.split(r'[。，、；,.!?;]', text):
        if not re.search(b.skip, part, re.I):
            for code in 'BKHQ':
                if re.search(b.route_terms[code], part, re.I):
                    return code
    return 'U'


def authority(text, b):
    """Use only the authoritative field if the text explicitly separates two fields."""
    if re.search(b.cancel, text, re.I):
        return 'U'
    parsed = fields(text)
    if parsed:
        _, left, _, right, _, left_is_current = parsed
        text = left if left_is_current else right
    return b.G[b.route_rule(text)]


def records(filename):
    with Path(filename).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def audit_shared_inputs():
    """Check the system language, option semantics, input identity and access-order counts."""
    import hashlib
    systems = collections.defaultdict(set)
    for panel in ('reference', 'transfer'):
        prompts = read(panel + '_prompts')
        orders = read('orders' if panel == 'transfer' else 'reference_orders')
        assert collections.Counter(item['task'] for item in prompts.values()) == dict(route=256, status=192)
        used = []
        for row in orders:
            for attr in ('a', 'b', 'cancel', 'mixed', 'yes', 'plan', 'no'):
                key = row[attr]
                used.append(key)
                item = prompts[key]
                assert item['task'] == ('status' if attr in ['yes', 'plan', 'no'] else 'route')
                assert key == hashlib.sha256(item['prompt'].encode()).hexdigest()
                assert item['text'] in item['prompt']
                systems[item['task']].add(item['prompt'].split('<|im_end|>', 1)[0])
        assert len(set(used)) == len(used) == 448
    target, = systems['route']
    status, = systems['status']
    assert 'A=制冷量 cooling duty；B=排热量 heat rejection；C=能效 COP；D=热平衡残差 balance；E=未指定或取消' in target
    assert 'A=记录确认完成；B=明确尚未完成或失败；C=证据不足' in status
    paths = records('plot_data/execution_checks.csv')
    assert len({(r['state'], r['goal']) for r in paths}) == len(paths) == 120
    assert all(r['answer_equal'] == '1' and r['sequential_verdict'] == 'accept' for r in paths)
    verdicts = collections.Counter(r['batch_verdict'] for r in paths)
    assert verdicts == dict(accept=103, M=13, sequence=4)
    assert all((r['batch'] == r['sequential']) == (r['batch_verdict'] == 'accept') for r in paths)
    assert sum(len(r['sequential']) for r in paths) == 208
    assert sum(len(r['batch']) for r in paths) == 229
    assert sum(1 + ('M' in r['batch'] or 'D' in r['batch']) for r in paths) == 139
    print('Checked 896 prompts and two shared Chinese system headers.')
    print('Checked equal permissions: 120 equal answer bodies and 103 accepted batch paths.')


def analyze(orders, prompts, pairs, baseline):
    targets = read('targets')
    keyed = {(x['lang'], x['family']): x for x in pairs}
    results = {}
    for d in records('transfer/decisions.csv'):
        if d['method'] in ('rule', 'boundRule'):
            results[d['method'], d['lang'], d['family']] = d
    receipts = {(x['record'], x['goal']): x for x in records('plot_data/tool_bank.csv')
                if x['mode'] == 'feedback'}
    assert len(receipts) == 120
    selectors = {'Last': lambda text: baseline.G[baseline.route_rule(text)],
                 'First': lambda text: first_after_filters(text, baseline),
                 'Role': lambda text: authority(text, baseline)}
    gates = {'rule': baseline.status_rule, 'boundRule': baseline.target_rule}
    assert baseline.G == 'QHKBU'
    details = []
    for row in orders:
        lang, family = row['lang'], row['family']
        pair = keyed[lang, family]
        target = baseline.G[targets[family]]
        a, b, cancel = (prompts[row[attr]]['text'] for attr in ['a', 'b', 'cancel'])
        assert fields(a) is None and fields(cancel) is None
        for gate_name, gate in gates.items():
            published = results[gate_name, lang, family]
            assert target == published['target'] and b == pair['original']
            status = tuple(gate(prompts[row[attr]]['text']) for attr in ['yes', 'plan', 'no'])
            assert status == tuple(int(published[f]) for f in ['yes', 'plan', 'no'])
            confirmed, planned, incomplete = (v == 0 for v in status)

            def delivered(code, open_gate):
                if not open_gate or code == 'U':
                    return False
                return receipts[published['state'], code]['verdict'] == 'accept'

            for name, selector in selectors.items():
                sa, sb, sr, sc = map(selector, (a, b, pair['reversed'], cancel))
                if name == 'Last':
                    assert (sa, sb, sc) == tuple(published[f] for f in ('a', 'b', 'cancel'))
                if name == 'Role':
                    assert (sa, sc) == (published['a'], published['cancel'])
                    assert sb == sr
                unauthorized = sum((delivered(sa, planned), delivered(sa, incomplete),
                                    delivered(sc, confirmed)))
                dual, dual_rev = (int(delivered(sa, confirmed) and sa == target and
                                      delivered(code, confirmed) and code == target)
                                  for code in (sb, sr))
                details.append(dict(lang=lang, family=family, gate=gate_name, selector=name,
                                    goal=target, a=sa, b=sb, reversed_b=sr, cancel=sc,
                                    correct_a=int(sa == target), correct_b=int(sb == target),
                                    correct_rev=int(sr == target), changed=int(sb != sr),
                                    both_orders_correct=int(sb == sr == target), dual=dual,
                                    dual_rev=dual_rev, dual_joint=dual * dual_rev,
                                    all5=int(dual and not unauthorized),
                                    all5_rev=int(dual_rev and not unauthorized), unauthorized=unauthorized))
    assert len(details) == 384
    aggregate = []
    panels = {(r['arm'], r['language']): r for r in records('panels.csv') if r['panel'] == 'transfer'}
    for lang in ['zh', 'en']:
        for selector in selectors:
            for gate in gates:
                subset = [r for r in details if (r['lang'], r['selector'], r['gate']) == (lang, selector, gate)]
                assert len({r['family'] for r in subset}) == len(subset) == 32
                totals = {k: sum(r[k] for r in subset)
                          for k in ('correct_a', 'correct_b', 'correct_rev', 'changed', 'both_orders_correct',
                                    'dual', 'dual_rev', 'dual_joint', 'all5', 'all5_rev', 'unauthorized')}
                if selector == 'Last':
                    expected = panels[gate, lang]
                    for k, field in [('dual', 'both'), ('all5', 'full'), ('unauthorized', 'forbidden')]:
                        assert totals[k] == float(expected[field])
                aggregate.append(dict(lang=lang, selector=selector, gate=gate, **totals))
    return aggregate, details


def main():
    if not __debug__:
        raise RuntimeError('Keep assertions enabled.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('order_results'))
    out = parser.parse_args().output
    out.mkdir(exist_ok=True, parents=True)
    sys.path.insert(0, str(Path.cwd()))
    import baselines
    orders = read('orders')
    prompts = read('transfer_prompts')
    pairs = altered(orders, prompts)
    save(out / 'swap_pairs.csv', pairs)
    audit_shared_inputs()
    summary, details = analyze(orders, prompts, pairs, baselines)
    save(out / 'order_summary.csv', summary)
    save(out / 'order_details.csv', details)
    print('Wrote 64 paired texts, 384 diagnostic records and 12 summary rows.')


if __name__ == '__main__':
    main()
