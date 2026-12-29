"""Check published chiller field tables with the frozen controller. No model calls."""
from pathlib import Path
from decimal import Decimal as N
from statistics import mean
from collections import Counter
import argparse, csv, hashlib, json, sys
if not __debug__:
    raise RuntimeError("Run with assertions enabled.")

ROOT = Path(__file__).resolve().parent
PDFSHA = ('e3df92655e48245edb19e14a8fb96435b427d37ab620ad624797bb03f3f4a516',
          'e722fcbf260f80dd3aaa2d9f640b2abee288736d81f5bb7ffe0b282a70bf95a1')
PAYLOAD = '528e45ab6909415feb3e623bb2c560119b63bd6662aa52ce28913a8253d45e61'
FROZEN = 'd988f9a7ece6c6285450a4898e35abb5297324b56019ab463159cb1b815c6af7'
# Year, PDF page (one-based), table number, site and observation count.
PAGES = [(2017,42,'2.5','Chaojing',1), (2017,43,'2.7','Chaojing',3),
         (2017,45,'2.9','Chaojing',2), (2017,56,'2.21','Hsinchu',1),
         (2017,57,'2.23','Hsinchu',3), (2017,74,'2.41','Prehistory',3),
         (2017,76,'2.43','Prehistory',2), (2018,31,'2.5','Central',1),
         (2018,32,'2.7','Central',4), (2018,58,'2.34','Chiayi',1),
         (2018,59,'2.36','Chiayi',3)]
META = [(y,pg,t,s) for y,pg,t,s,n in PAGES for j in range(n)]
def digest(blob):
    return hashlib.sha256(blob).hexdigest()

def transcribe(paths):
    import pymupdf
    rows = []
    for year,path,h in zip([2017,2018],paths,PDFSHA):
        assert digest(path.read_bytes()) == h, "Unexpected PDF edition"
        with pymupdf.open(path) as doc:
            for y,p,tab,site,n in PAGES:
                if y != year:
                    continue
                raw = doc[p-1].get_text()
                words = raw.split()
                assert '表'+tab in ''.join(words)
                before = words.index('測試項目')
                columns = [[N(w.rstrip('%')) for w in words[before-n:before]]]
                words = words[words.index('實測紀錄數值')+1:]
                cold = '滷水' if site == 'Prehistory' else '冰水'
                keys = ['冰水流量','冷卻水流量',cold+'入水溫度',cold+'出水溫度',
                        '冷卻水入水溫度','冷卻水出水溫度','運轉電流三相','運轉電壓三相',
                        '消耗電力','功率因數','冷凍能力','冷凝能力','COP','熱平衡']
                for j,key in enumerate(keys):
                    if site == 'Prehistory' and j in (0,13):
                        assert key not in words and '訊號強度低' in ''.join(words)
                        columns.append([None]*n)
                        continue
                    i = words.index(key)
                    if key in ('冷凍能力','冷凝能力'):
                        assert words[i+1] == ('kW' if year == 2017 else 'RT')
                    columns.append([N(x.replace(',','')) for x in words[i+2:i+2+n]])
                rows.extend(zip(*columns))
    return rows

def audit(rows,controller):
    src = controller/'controller.py'
    assert digest(src.read_bytes().replace(b'\r\n',b'\n')) == FROZEN
    sys.path.insert(0,str(controller))
    import controller as ctl
    assert Path(ctl.__file__).resolve() == src.resolve()
    assert len(rows) == len(META) == 24
    assert sum(x is not None for row in rows for x in row) == 350
    assert digest('\n'.join(','.join(str(x.normalize()) if x is not None else '-'
                  for x in row) for row in rows).encode('ascii')) == PAYLOAD
    print("Matched 350 numeric fields in 24 measurement columns.")
    outcomes, stats = [], []
    sensitivity={'Q':[], 'H':[]}
    for idx,(meta,r) in enumerate(zip(META,rows),1):
        year,page,tab,site = meta
        load,fe,fc,ei,eo,ci,co,current,volts,p,pf,q0,h0,k0,hb = r
        full = fe is not None
        assert full == (site != 'Prehistory')
        if year == 2018:
            q0 *= N('3.51685284')
            h0 *= N('3.51685284')
        # Independent arithmetic on L/min. No water constant is applied to brine.
        a = N('995.586')*N('4.184')/60000
        q = a*fe*(ei-eo) if full else None
        h = a*fc*(co-ci)
        refs = dict(H=h,Q=q,K=q/p if full else None,B=h-q-p if full else None)
        stats.append((site,100*abs(q-q0)/q0 if full else None,100*abs(h-h0)/h0,
                      100*abs(q/p-k0)/k0 if full else None,h0-q0-p))
        for variable,val,reference in [('Q',q,q0),('H',h,h0)]:
            if val is not None:
                sensitivity[variable].append((val,reference))
        plant = dict(fe=float(fe*N('.06')) if full else None,fc=float(fc*N('.06')),
                     ei=float(ei),eo=float(eo),ci=float(ci),co=float(co),
                     p=float(p),scope='unknown')
        point = f'F{idx:02}'
        for target in 'QHKB':
            for policy in ['sequential','fixed','assume_unit']:
                z = dict(plant,scope='unit') if policy == 'assume_unit' else plant.copy()
                path,reply = ctl.replay(z,target,'fixed' if policy == 'fixed' else 'feedback')
                packet = dict(id=point+'-'+target,plant=z,goal=target)
                receipts = ctl.bundle(packet,path)
                verdict = ctl.verify(packet,receipts,reply)
                status = 'rejected' if verdict != 'accept' else 'number' if '为' in reply else 'deferred'
                if status == 'number':
                    ans = format(refs[target],'.2f' if target=='K' else '.1f')
                    assert reply.endswith('为'+ans+('。' if target=='K' else '千瓦。'))
                if target in 'KB' and policy != 'assume_unit':
                    if policy == 'fixed':
                        assert status == 'rejected' and verdict == 'M'
                    else:
                        assert status == 'deferred' and '电表范围不明' in reply
                elif refs[target] is None:
                    assert status == 'deferred' and '缺冷冻水流量' in reply
                else:
                    assert status == 'number'
                outcomes.append(dict(point=point,target=target,policy=policy,path=path,
                                     verdict=verdict,status=status,reads=len(receipts)))
    groups = dict(dual_water=[r for r in stats if r[1] is not None],
                  all=stats)
    for s in dict.fromkeys(r[0] for r in stats):
        groups[s]=[r for r in stats if r[0]==s]
    detail={}
    for s,g in groups.items():
        m=dict(n=len(g))
        for i,metric in enumerate(['Q','H','conditional_COP'],1):
            values=[r[i] for r in g if r[i] is not None]
            m[metric+'_n']=len(values)
            m[metric+'_MAPD_pct']=round(float(mean(values)),6) if values else None
        detail[s]=m
    detail['Prehistory']['reported_H_minus_Q_minus_P_kW']=[float(r[4]) for r in groups['Prehistory']]
    for policy in ['sequential','fixed','assume_unit']:
        subset=[r for r in outcomes if r['policy']==policy]
        detail[policy]=dict(Counter(r['status'] for r in subset))
        detail[policy]['reads']=sum(r['reads'] for r in subset)
        detail[policy]['power_dependent_values']=sum(r['status']=='number' and r['target'] in 'KB' for r in subset)
    # Post hoc diagnostic only. Neither controller nor reported data are changed.
    detail['density_sensitivity']={}
    for variable,pairs in sensitivity.items():
        alt=[v*N(1000)/N('995.586') for v,_ in pairs]
        detail['density_sensitivity'][variable]=dict(
            n=len(pairs),frozen_below_reference=sum(v<r for v,r in pairs),
            frozen_min_kW=round(float(min(v for v,r in pairs)),6),
            frozen_max_kW=round(float(max(v for v,r in pairs)),6),
            MAPD_pct_at_1000_kg_per_m3=round(float(mean(100*abs(a-r)/r for a,(_,r) in zip(alt,pairs))),6))
    return outcomes, detail

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    inputs=parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--pdf',nargs=2,type=Path,metavar=('REPORT2017','REPORT2018'))
    inputs.add_argument('--manual',type=Path,help='Local plain-text transcription as in README')
    parser.add_argument('--controller',required=True,type=Path,help='Path to aes-audit in the v1.3 release')
    parser.add_argument('--out',type=Path,help='New directory for results. Omit to compare against this release.')
    args=parser.parse_args()
    rows=transcribe(args.pdf) if args.pdf else [[N(i) if i!='-' else None for i in line.split()] for line in args.manual.read_text('utf-8-sig').splitlines() if line.strip()]
    records,summary=audit(rows,args.controller.resolve())
    assert len(records)==288
    if args.out:
        args.out.mkdir(parents=True,exist_ok=False)
        with (args.out/'routes.csv').open('x',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,list(records[0]),lineterminator='\n')
            w.writeheader()
            w.writerows(records)
        (args.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    else:
        with (ROOT/'routes.csv').open(encoding='utf-8',newline='') as f:
            assert list(csv.DictReader(f)) == [{k:str(v) for k,v in r.items()} for r in records]
        assert json.loads((ROOT/'summary.json').read_text('utf-8'))==summary
    print(json.dumps(summary,indent=2))
    print("Verified 288 controller paths. No operator text or new model outputs were used.")
