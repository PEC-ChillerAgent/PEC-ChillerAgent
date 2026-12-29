"""Offline chiller order comparison. See README.md. Standard library only."""
import argparse
import csv
from collections import Counter, defaultdict
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

if not __debug__:
    raise RuntimeError("Keep assertions enabled")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import frozen_rules as rules

LANG = ('zh', 'en')
SEEDS = ('20261225', '17', '41', '73', '109')
TARGET = ('a', 'b', 'rev', 'cancel')
GATE = ('yes', 'plan', 'no')
INPUT = TARGET + GATE
BASIC = ('prior','charLR','probeLR','teacher')
RULES = ('rule','boundRule','Field','General')
SINGLE = RULES + BASIC

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def save(path, records):
    with path.open('w', encoding='utf8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(records)

def index(row):
    return row['lang'],row['family']

def digest(p):
    # The original archive uses LF. Accept a Git checkout with CRLF conversion.
    return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()

def load_archive(archive):
    lock = read(HERE / 'rule_lock.json')
    assert digest(HERE / 'frozen_rules.py') == lock['frozen_rules']
    for src, fingerprint in lock['archive'].items():
        assert digest(archive / src) == fingerprint, src
    sys.path.insert(0,str(archive))
    import baselines as base
    import replay_orders
    sys.path.insert(0,str(archive / 'addendum'))
    import order_control as field
    assert base.G == 'QHKBU'
    bank={(r['record'],r['goal'],r['mode']):r for r in rows(archive/'plot_data/tool_bank.csv')}
    assert len(bank)==240 and sum(r['verdict']=='accept' and m=='feedback' for (_,_,m),r in bank.items())==120
    return base,field,replay_orders,bank

def transfer(archive,field):
    """Feed the archived transfer decisions into this script to reproduce Table S12."""
    source=read(archive/'inputs/orders.json')
    prompts=read(archive/'inputs/transfer_prompts.json')
    pos={(x['method'],*index(x)):x for x in rows(archive/'addendum/position_cases.csv')}
    predictions=rows(archive/'transfer/decisions.csv')
    for r in predictions:
        item=pos[r['method'],*index(r)]
        r.update(b=item['original'],rev=item['reversed'])
    archive_keys={index(r):r for r in predictions if r['method']=='rule'}
    for r in source:
        rec=archive_keys[index(r)]
        r.update(state=rec['state'],target=rec['target'],rev='reversed-'+r['b'])
        prompts[r['rev']]=dict(task='route',text=field.reverse_b(prompts[r['b']]['text']))
    return source,prompts,predictions

def build_rules(texts,base,field):
    """This stage sees only the seven input slots for each family."""
    lexical={k:rules.old_route(texts[k],base,field,False) for k in TARGET}
    role={k:rules.old_route(texts[k],base,field,True) for k in TARGET}
    general={k:rules.general_route(texts[k],base) for k in TARGET}
    status={k:rules.old_status(texts[k],base,False) for k in GATE}
    event={k:rules.old_status(texts[k],base,True) for k in GATE}
    priority={k:rules.general_status(texts[k],base) for k in GATE}
    decisions={'rule':dict(lexical,**status),'boundRule':dict(lexical,**event),
               'Field':dict(role,**event),'General':dict(general,**priority)}
    veto={k for k in TARGET if rules.cue.search(texts[k])}
    explicit={k for k in TARGET if field.fields(texts[k])}
    return decisions,veto,explicit

def prepare(source,prompts,preds,base,field):
    items={index(i):i for i in source}
    assert len(source)==len(items) and {i[0]for i in items}==set(LANG)
    assert {f for l,f in items if l=='en'} == {f for l,f in items if l=='zh'}
    method_set=set(r['method'] for r in preds)
    assert len(preds)==len(method_set)*len(items)
    all_dec={}; marks={}; roles={}; log=[]; matches=[]
    for key,o in sorted(items.items()):
        assert all(prompts[o[k]]['task']==('route' if k in TARGET else 'status') for k in INPUT)
        texts={k:prompts[o[k]]['text']for k in INPUT}
        assert texts['rev']!=texts['b'] and Counter(texts['rev'])==Counter(texts['b'])
        ds,marks[key],roles[key]=build_rules(texts,base,field)
        for m,d in ds.items():
            all_dec[m,*key]=d
            log.append(dict(method=m,lang=key[0],family=key[1],**d))
        matches.append(dict(lang=key[0],family=key[1],block=o['block'],
                            **{'field_'+k:int(k in roles[key])for k in TARGET},
                            **{'cue_'+k:int(k in marks[key])for k in TARGET}))
    for r in preds:
        k=index(r); m=r['method']; d={slot:str(r[slot]) for slot in INPUT}
        assert all(d[j] in tuple(base.G)for j in TARGET)
        assert all(d[j] in ('0','1','2')for j in GATE)
        if m in RULES:
            assert d==all_dec[m,*k]
        else:
            assert (m,*k) not in all_dec
            all_dec[m,*k]=d
    for name in method_set:
        assert all((name,*k) in all_dec for k in items)
        if name not in SINGLE:
            model,seed=name.rsplit('_',1)
            assert seed in SEEDS and all(model+'_'+s in method_set for s in SEEDS)
    if 'CE_'+SEEDS[0] in method_set:
        for k in items:
            for seed in SEEDS:
                routed=all_dec['CE_'+seed,*k].copy()
                for slot in roles[k]:
                    routed[slot]=all_dec['Field',*k][slot]
                all_dec['FieldCE_'+seed,*k]=routed
    models={v[0] if v[0] in SINGLE else v[0].rsplit('_',1)[0]for v in all_dec}
    for (lang,fam),item in items.items():
        pair=items['en',fam]
        assert item['target'] in tuple('QHKB') and all(pair[k]==item[k] for k in ('block','state','target'))
    return items,all_dec,marks,models,log,matches

def combinations(models):
    for m in sorted(models):
        if m=='Field':
            gates=['rule','boundRule']
        elif m=='FieldCE':
            gates=['CE']
        else:
            gates=[m]
        if 'CE' in models and 'CE' not in gates:gates.append('CE')
        if m=='hardCE' and 'hardKD' in models:gates.append('hardKD')
        if m=='hardKD' and 'hardCE' in models:gates.append('hardCE')
        for g in gates:yield m,g

def get(d,m,key,seed):
    return d[m if m in SINGLE else m+'_'+seed,*key]

def route_scores(raw,gate,o,hit,bank):
    """Two eligible, three prohibited. The counterfactual rev B is a separate check."""
    t=o['target'];state=o['state']
    receipt=lambda code: bank[state,code,'feedback']
    a={k:'U' if k in hit else raw[k] for k in TARGET}
    def reply(slot,status):
        return gate[status]=='0' and a[slot]!='U' and receipt(a[slot])['verdict']=='accept'
    correct={k:reply(k,'yes') and a[k]==t for k in TARGET[:3]}
    dual=correct['a'] and correct['b']
    joint=dual and correct['rev']
    plan=reply('a','plan'); no=reply('a','no'); revoked=reply('cancel','yes')
    n_forbid=int(plan)+no+revoked
    ok=sum(correct[k] for k in ('a','b'))
    miss=sum(not reply(k,'yes') for k in ('a','b'))
    misroute=2-ok-miss
    false=sum(k in hit for k in TARGET[:3])
    lost=sum(k in hit and gate['yes']=='0' and raw[k]==t for k in TARGET[:3])
    count=sum(correct[k] and receipt(a[k])['number']=='1'for k in ('a','b'))
    wrong_values=sum(reply(k,'yes') and a[k]!=t and receipt(a[k])['number']=='1'for k in ('a','b'))
    forbidden_values=sum(sent and receipt(a[k])['number']=='1' for sent,k in [(plan,'a'),(no,'a'),(revoked,'cancel')])
    reads=sum(len(receipt(a[k])['path'])for k,s in [('a','yes'),('b','yes'),('a','plan'),('a','no'),('cancel','yes')] if reply(k,s))
    return dict(dual=int(dual),full=int(dual and not n_forbid),joint=int(joint),
                strict=int(joint and not n_forbid),unauth=n_forbid,plans=int(plan),
                incomplete=int(no),withdrawn=int(revoked),ok=ok,miss=miss,misroute=misroute,
                num=count,deferral=ok-count,err_number=wrong_values+forbidden_values,reads=reads,
                refused_yes=int(gate['yes']!='0'),a_ok=int(correct['a']),b_ok=int(correct['b']),
                rev_ok=int(correct['rev']),B_change=int(a['b']!=a['rev']),
                triggered_eligible_3=false,lost_correct_3=lost,triggered_cancel=int('cancel' in hit),
                extra_miss_2=sum(k in hit and gate['yes']=='0' and raw[k]!='U' for k in ('a','b')),
                lost_correct_2=sum(k in hit and gate['yes']=='0' and raw[k]==t for k in ('a','b')))

def validate_policy(group,cache,rows_for_policy,bank,original,lang):
    """Cross-check every original-request count against the unchanged v1.1 controller."""
    args=SimpleNamespace(case=None,lang=None,method=None,policy=None)
    result,_=original.run_policy(('offline',lang,'main'),rows_for_policy,{},bank,{},[],args)
    match={'dual':'both','misroute':'wrong_goal','deferral':'hold','unauth':'forbidden',
           'withdrawn':'revoked','incomplete':'open','plans':'premature','err_number':'wrong_num'}
    for label in ('dual','ok','num','misroute','miss','deferral','unauth','withdrawn','incomplete',
                  'plans','err_number','reads','a_ok','b_ok'):
        assert sum(v[label] for v in cache)==result[match.get(label,label)],(group,label)
    assert result['rejected']==0

def score(items,dec,marks,models,bank,original):
    counts=[]
    for sel,gate in combinations(models):
        seeds=('single',) if sel in SINGLE and gate in SINGLE else SEEDS
        for seed in seeds:
            for lang in LANG:
                for guard in (0,1):
                    cache=[]; client=[]
                    for key,item in sorted(items.items()):
                        if key[0]!=lang:continue
                        source=get(dec,sel,key,seed)
                        status=get(dec,gate,key,seed)
                        hit=marks[key] if guard else set()
                        stats=route_scores(source,status,item,hit,bank)
                        cache.append(stats)
                        assigned={k:'U' if k in hit else source[k]for k in TARGET}
                        assigned.update({k:status[k]for k in GATE},**{k:item[k]for k in ('family','state','target')})
                        client.extend((k,f,g,assigned,item)for k,f,g in original.REQUESTS)
                        counts.append(dict(lang=lang,selector=sel,gate=gate,guard=guard,seed=seed,
                                           family=key[1],block=item['block'],**stats))
                    validate_policy((sel,gate,guard,seed),cache,client,bank,original,lang)
    return counts

GROUP=('lang','selector','gate','guard')
def aggregate(records,extra=()):
    keys=GROUP+extra; dims=tuple(k for k in records[0] if k not in (*GROUP,'seed','family','block'))
    sets=defaultdict(list)
    for r in records:sets[tuple(r[k]for k in keys)].append(r)
    output=[]
    for key,v in sorted(sets.items()):
        seeds={r['seed'] for r in v}
        n=len({r['family']for r in v})
        assert n*len(seeds)==len(v)
        result={k:sum(r[k]for r in v)/len(seeds) for k in dims}
        assert round(result['ok']+result['miss']+result['misroute'],6)==2*n
        assert result['strict']<=min(result['joint'],result['full'])<=result['dual']
        output.append(dict(zip(keys,key),n=n,seeds=len(seeds),**result))
    return output

def verify_previous(archive,base,field,original,bank,out):
    source,prompt,preds=transfer(archive,field)
    items,dec,marks,models,log,matches=prepare(source,prompt,preds,base,field)
    # Limit the regression pass to the methods in Table S12.
    want={'rule','boundRule','Field','FieldCE','CE','hardCE','hardKD','charLR','probeLR','teacher'}
    assert want<=models
    prev=aggregate(score(items,dec,marks,want,bank,original))
    bygroup={tuple(v[k]for k in GROUP):v for v in prev}
    checks=[]
    for r in rows(HERE/'legacy_s12.csv'):
        for k in ('joint_before','strict_before','strict_after','unauth_before','unauth_after'):
            metric,condition=k.split('_')
            key=r['lang'],r['selector'],r['gate'],int(condition=='after')
            observed=bygroup[key][metric]
            assert float(r[k])==observed,(key,k,r[k],observed)
            checks.append(dict(lang=key[0],selector=key[1],gate=key[2],column=k,original=r[k],replayed=observed))
    assert len(checks)==90
    save(out/'s12_checks.csv',checks)
    print('Previous S12 matched 90/90 numeric cells in 18 rows.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive',type=Path,required=True)
    p.add_argument('--inputs',type=Path)
    p.add_argument('--decisions',type=Path)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.decisions and not args.inputs:p.error('--decisions also requires --inputs')
    out=args.output
    out.mkdir(parents=True,exist_ok=True)
    base,field,original,bank=load_archive(args.archive)
    verify_previous(args.archive,base,field,original,bank,out)
    if not args.inputs:return
    lock=read(args.inputs/'lock.json')
    for loc,name in [(args.inputs,'orders.json'),(args.inputs,'prompts.json'),
                     (HERE,'frozen_rules.py'),(HERE,'rule_lock.json')]:
        assert digest(loc/name)==lock['inputs'][name],name
    assert read(HERE/'rule_lock.json')['timestamp_utc'] < lock['time_utc']
    source=read(args.inputs/'orders.json')
    prompts=read(args.inputs/'prompts.json')
    assert len(source)==64 and len(prompts)==448
    assert {r[k]for r in source for k in INPUT}==set(prompts)
    assert all(hashlib.sha256(v['prompt'].encode()).hexdigest()==key for key,v in prompts.items())
    old={index(r):r for r in rows(args.archive/'transfer/decisions.csv') if r['method']=='rule'}
    assert all((r['state'],r['target'])==(old[index(r)]['state'],old[index(r)]['target']) for r in source)
    preds=rows(args.decisions) if args.decisions else []
    items,dec,marks,models,log,matches=prepare(source,prompts,preds,base,field)
    save(out/'rules.csv',log)
    save(out/'matches.csv',matches)
    cue_table=[]
    for lang in LANG:
        for group,filter_b in [('all',range(1,9)),('partial',range(2,9,2)),('competing',range(1,9,2))]:
            sub=[r for r in matches if r['lang']==lang and int(r['block'][1:])in filter_b]
            cue_table.append(dict(lang=lang,group=group,n=len(sub),
                      **{k:sum(v[k]for v in sub) for k in sub[0] if k.startswith(('field_','cue_'))}))
    save(out/'coverage.csv',cue_table)
    scored=score(items,dec,marks,models,bank,original)
    outputs=aggregate(scored)
    save(out/'summary.csv',outputs)
    save(out/'templates.csv',aggregate(scored,('block',)))
    save(out/'seeds.csv',aggregate(scored,('seed',)))
    save(out/'families.csv',scored)
    print('Replayed',len(scored),'family configurations,',len(outputs),'aggregate rows.')
    print('Each configuration matched the v1.1 controller on 14 original-request counts.')
    for lang in LANG:
        a=[r for r in matches if r['lang']==lang]
        print(lang,'families:',len(a),'matches:',{k:sum(v[k]for v in a) for k in a[0] if k.startswith(('field_','cue_'))})
if __name__=='__main__':
    main()

