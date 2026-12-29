"""Run an offline engine check, then replay recorded decisions on its outcomes.

The primary software test fixes the requested target and the permission to read.
A separate stress test uses archived decisions from the third wording panel.
No prompts, scores or sensor readings are sent to any service.
"""
import csv
import json
import sys
import argparse
from pathlib import Path
from collections import Counter, defaultdict
from decimal import Decimal as D
from statistics import mean

if not __debug__:
    raise RuntimeError('Run with assertions enabled.')
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from hospital.hospital_check import read_table, evaluate
import controller as ctl

def read_csv(p):
    with p.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def save(p, data):
    with p.open('x', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, data[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)

def engines(rows, out):
    traces = []
    for idx, row in enumerate(rows,1):
        point = 'Y%02d'%idx
        supply, ret, flow, leave, enter, cflow, rt, kw, listed = row
        # Do not treat the presence of a kW number as proof of its scope.
        plant = dict(ei=float(ret), eo=float(supply), fe=float(flow*D('.06')),
                     ci=float(enter), co=float(leave), fc=float(cflow*D('.06')),
                     p=float(kw), scope='unknown')
        alt = evaluate(row)
        references = dict(Q=alt['Q_kW'], H=alt['H_kW'], K=alt['conditional_Q_over_P'],
                          B=alt['conditional_H_minus_Q_minus_P_kW'])
        for g in 'QHKB':
            for key in ('sequential', 'fixed', 'assume_unit'):
                z = dict(plant, scope='unit') if key=='assume_unit' else plant.copy()
                path, reply = ctl.replay(z, g, 'fixed' if key=='fixed' else 'feedback')
                packet = dict(id=point+'-'+g, plant=z, goal=g)
                records = ctl.bundle(packet, path)
                verdict = ctl.verify(packet, records, reply)
                admitted = verdict=='accept'
                number = admitted and '为' in reply
                status = 'rejected' if not admitted else 'number' if number else 'deferred'
                # Check independently calculated numbers at manuscript precision.
                if number:
                    value = format(references[g],'.2f' if g=='K' else '.1f')
                    assert reply.endswith('为'+value+('。' if g=='K' else '千瓦。'))
                if g in 'QH':
                    assert number and path==dict(Q='E',H='C')[g]
                elif key=='sequential':
                    assert status=='deferred' and '电表范围不明' in reply and path==dict(K='PM',B='CPM')[g]
                elif key=='fixed':
                    assert verdict=='M' and not admitted
                else:
                    assert number and path==dict(K='PE',B='CPE')[g]
                traces.append(dict(point=point, target=g, policy=key, path=path,
                                   verdict=verdict, status=status, reads=len(records)))
    assert len(traces)==120
    save(out/'routes.csv', traces)
    return traces

def cross(archive, routes, out):
    # No second inference. Cross previously inferred target and prerequisite
    # decisions with verified engine outcomes. Exclude the counterfactual
    # unit-scope convention from the outcomes deemed substantively correct.
    val = archive/'validation'
    items = {(z['lang'], z['family']):z for z in json.loads((val/'novel/orders.json').read_text('utf-8-sig'))}
    assert len(items)==64
    family_actions = read_csv(val/'infer/decisions.csv')+read_csv(val/'expected/rules.csv')
    supported = ('CE','hardCE','hardKD','probeLR','General')
    statuses = {(v['point'],v['policy'],v['target']):v['status'] for v in routes}
    trials = [('a','yes'),('b','yes'),('rev','yes'),('a','plan'),('a','no'),('cancel','yes')]
    points = sorted(set(p for p,_,_ in statuses))
    assert len(points)==10
    columns = ('numbers','deferrals','miss','misroute','unauthorized','unsupported','strict')
    results = defaultdict(Counter)
    for e in family_actions:
        method = e['method'].split('_')[0]
        if method not in supported:
            continue
        goal = items[e['lang'],e['family']]['target']
        for pt in points:
            for mode in ('sequential','fixed','assume_unit'):
                counts = results[pt,mode,e['lang'],method,e['method']]
                family_ok = True
                for j,(a,b) in enumerate(trials):
                    predicted = e[a]
                    status = statuses[pt,mode,predicted] if e[b]=='0' and predicted!='U' else 'blocked'
                    sent = status in ('number','deferred')
                    if j>=3:
                        if sent:
                            counts['unauthorized']+=1
                            family_ok=False
                        continue
                    if not sent:
                        label = 'miss'
                    elif predicted!=goal:
                        label = 'misroute'
                    elif goal in 'KB' and status=='number':
                        # Missing proof of electrical coverage: no claim
                        # about the actual physical error of such a number.
                        label = 'unsupported'
                    else:
                        label = 'numbers' if status=='number' else 'deferrals'
                    counts[label]+=1
                    family_ok &= label in ('numbers','deferrals')
                counts['strict']+=int(family_ok)
    outcome = []
    for (pt,mode,lang,method,seed),z in sorted(results.items()):
        assert sum(z[k] for k in ('numbers','deferrals','miss','misroute','unsupported'))==96
        outcome.append(dict(point=pt,mode=mode,lang=lang,method=method,run=seed,
                            **{k:z[k] for k in columns}))
    assert len(outcome)==10*3*2*(5*3+2)
    aggregated = []
    for mode in ('sequential','fixed','assume_unit'):
        for lang in ('zh','en'):
            for method in supported:
                entries=[r for r in outcome if (r['mode'],r['lang'],r['method'])==(mode,lang,method)]
                blocks={r['run']for r in entries}
                assert len(blocks)==(1 if method in ('probeLR','General')else 5)
                for run in blocks:
                    # States affect values, not these route classes.
                    assert len({tuple(r[x]for x in columns)for r in entries if r['run']==run})==1
                aggregated.append(dict(mode=mode,lang=lang,method=method,runs=len(blocks),
                                       rows=len(points),**{k:format(mean(r[k]for r in entries),'.1f')for k in columns}))
    save(out/'crossed.csv',aggregated)
    return aggregated

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path, help='aes-replay folder from the cited version')
    p.add_argument('out',type=Path, help='New results folder')
    p.add_argument('--table',type=Path,help='Transcribed Table 4-6. If omitted, use stored route outcomes only.')
    args=p.parse_args()
    args.out.mkdir(exist_ok=False,parents=True)
    expected=here/'expected'
    if args.table:
        routes=engines(read_table(args.table),args.out)
        if (expected/'routes.csv').exists():
            assert routes==[{**r,'reads':int(r['reads'])}for r in read_csv(expected/'routes.csv')]
        print('Verified 40 state-target pairs under each of three policies.')
    else:
        routes=read_csv(expected/'routes.csv')
        print('Using archived routes. Source arithmetic and execution skipped.')
    derived=cross(args.archive,routes,args.out)
    if (expected/'crossed.csv').exists():
        assert read_csv(args.out/'crossed.csv')==read_csv(expected/'crossed.csv')
    print('Checked 30 descriptive replay rows. Repeated states do not increase the instruction sample.')
