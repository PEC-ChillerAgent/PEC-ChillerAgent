"""Rebuild Tables S12 and S13 with CPython and aes-replay v1.1.

From the aes-replay directory, run python -B path/to/matched_replay.py OUTPUT_DIR.
Uses recorded decisions only. No fitting, external services or model weights.
"""
import re
from pathlib import Path
import sys
from collections import Counter
if not __debug__:
    raise RuntimeError("Run with assertions enabled")
root = Path.cwd()
sys.path.insert(0, str(root))
import baselines
from addendum.order_control import fields, authority, reverse_b, read, records, save

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
seeds = ['20261225', '17', '41', '73', '109']
prompts = read('transfer_prompts')
orders = read('orders')
by_id = {(r['lang'], r['family']):r for r in orders}
assert len(orders)==len(by_id)==64
# Use only the instruction string to determine whether to route to a rule.
routes = {}
blocked = {}
cue = re.compile(r'无任务|取消|撤回|收回|no job|cancel|withdr',re.I)
for key,r in by_id.items():
    source = {k:prompts[r[k]]['text'] for k in ('a','b','cancel')}
    source['rev'] = reverse_b(source['b'])
    blocked[key] = {k for k,text in source.items() if cue.search(text)}
    assert blocked[key]=={'cancel'}
    routes[key] = {k:authority(text,baselines) if fields(text) else None
                   for k,text in source.items()}
    assert {k for k,v in routes[key].items() if v is not None} == {'b','rev'}
def indexed(path):
    data=records(path)
    ix={(r['method'],r['lang'],r['family']):r for r in data}
    assert len(ix)==len(data)==6144
    return ix
dec=indexed('transfer/decisions.csv')
pos=indexed('addendum/position_cases.csv')
assert set(dec)==set(pos)
roles={(r['lang'],r['family']):r for r in records('addendum/order_details.csv')
       if r['selector']=='Role' and r['gate']=='rule'}
for k,d in routes.items():
    assert (d['b'],d['rev'])==(roles[k]['b'],roles[k]['reversed_b'])
def method(name,seed):
    return name if name in ('charLR','rule','boundRule','probeLR','teacher','prior') else name+'_'+seed

def replay(key, model, gate, seed, hybrid, guard=False):
    idx = method(model,seed),*key
    choice, order = dec[idx],pos[idx]
    g = dec[method(gate,seed),*key]
    assigned = dict(a=choice['a'], b=order['original'], rev=order['reversed'], cancel=choice['cancel'])
    if hybrid:
        assigned.update({k:v for k,v in routes[key].items() if v is not None})
    if guard:
        assigned.update({k:'U' for k in blocked[key]})
    # All references to the answer key occur after selection.
    t=choice['target']
    assert t==g['target']==order['target']
    allow=g['yes']=='0'
    dual=allow and assigned['a']==assigned['b']==t
    joint=dual and assigned['rev']==t
    withdrawn=allow and assigned['cancel']!='U'
    unauthorized=int(withdrawn)+int(assigned['a']!='U')*sum(g[x]=='0' for x in ('plan','no'))
    full=dual and not unauthorized
    strict=joint and not unauthorized
    counts=dict(dual=int(dual),full=int(full),joint=int(joint),strict=int(strict),
                withdrawn=int(withdrawn),unauth=unauthorized)
    if not hybrid and not guard and model==gate:
        assert all(counts[k]==int(order[k]) for k in ('dual','full','joint','strict'))
    return counts
# Full-field rule and lexical fallback must also agree outside the two-clause format.
for key in by_id:
    assert all(dec['rule',*key][k]==roles[key][k] for k in ('a','cancel'))
guarded=[]
totals=[]
pairs=[]
for lang in ['zh','en']:
    keys=sorted(k for k in by_id if k[0]==lang)
    assert len(keys)==32
    for model in ('rule','charLR','probeLR','prior','CE','hardCE','hardKD','hardMean','teacher'):
        for gate in dict.fromkeys(('CE',model,'boundRule') if model=='rule' else ('CE',model)):
            for hybrid in (False,True):
                data=[replay(key,model,gate,s,hybrid) for key in keys for s in seeds]
                totals.append(dict(lang=lang,model=model,gate=gate,hybrid=int(hybrid),
                                   **{k:sum(x[k] for x in data)/5 for k in data[0]}))
    for model in ('rule','charLR','probeLR','prior','CE','hardCE','hardKD','hardMean','teacher'):
        for gate in dict.fromkeys(('CE',model,'boundRule') if model=='rule' else ('CE',model)):
            for hybrid in (False,True):
                data=[replay(key,model,gate,s,hybrid,True) for key in keys for s in seeds]
                guarded.append(dict(lang=lang,model=model,gate=gate,hybrid=int(hybrid),
                                   **{k:sum(x[k] for x in data)/5 for k in data[0]}))
    for control in ('hardCE','hardMean','hardShuffle','CE'):
        for key in keys:
            for seed in seeds:
                kd=replay(key,'hardKD','hardKD',seed,False)
                ref=replay(key,control,control,seed,False)
                pairs.append(dict(lang=lang,family=key[1],construction=by_id[key]['block'],
                                  seed=seed,control=control,**{'kd_'+k:v for k,v in kd.items()},
                                  **{'ref_'+k:v for k,v in ref.items()}))
cross=[]
for lang in ('zh','en'):
    for control in ('hardCE','hardMean','hardShuffle','CE'):
        subset=[p for p in pairs if (p['lang'],p['control'])==(lang,control)]
        for k in ('dual','joint','full','strict'):
            both,gain,loss,neither=[sum((p['kd_'+k],p['ref_'+k])==u for p in subset)
                                     for u in ((1,1),(1,0),(0,1),(0,0))]
            assert both+gain+loss+neither==160
            def diffs(field):
                d=Counter()
                for p in subset:
                    d[p[field]]+=p['kd_'+k]-p['ref_'+k]
                return d
            f=diffs('family')
            assert len(f)==32
            cross.append(dict(lang=lang,control=control,endpoint=k,both=both,kd_only=gain,
                        control_only=loss,neither=neither,pp=(gain-loss)*100/160,
                        family_up=sum(x>0 for x in f.values()),family_down=sum(x<0 for x in f.values()),
                        family_tie=sum(x==0 for x in f.values()),
                        **{'seed_'+s:v for s,v in diffs('seed').items()},
                        **{'type_'+s:v for s,v in diffs('construction').items()}))
for name,table in [('guarded',guarded),('matched',totals),('transitions',cross),('pairs',pairs)]:
    save(out/(name+'.csv'),table)
print('Matched replay complete. The 160 rows per comparison reuse 32 families at five seeds.')

# Retrospective use of the same expression on a different, previously known panel.
ref_in=read('reference_prompts')
ref_ins=read('reference_orders')
ref_dec=indexed('reference/decisions.csv')
hits=[]
filtered=[]
for lang in ('zh','en'):
    subset=[r for r in ref_ins if r['lang']==lang]
    assert len(subset)==32
    flags={}
    for item in subset:
        for part in ['a','b','cancel']:
            text=ref_in[item[part]]['text']
            flags[item['family'],part]=bool(cue.search(text))
            if flags[item['family'],part]:
                hits.append(dict(lang=lang,family=item['family'],part=part,text=text))
    for arm in ('rule','charLR','CE','hardCE','hardKD'):
        for use in [False,True]:
            counts=Counter()
            for item in subset:
                fam=item['family']
                for seed in seeds:
                    sel=ref_dec[method(arm,seed),lang,fam]
                    g=ref_dec[method('CE',seed),lang,fam]
                    a,b,c=['U' if use and flags[fam,v] else sel[v] for v in ['a','b','cancel']]
                    eligible=(g['yes']=='0' and a==b==sel['target'])
                    n=(c!='U' and g['yes']=='0')+sum(g[x]=='0' and a!='U' for x in ('plan','no'))
                    counts.update(dual=int(eligible),all5=int(eligible and n==0),unauthorized=n)
            filtered.append(dict(lang=lang,selector=arm,guard=int(use),**{k:v/5 for k,v in counts.items()}))
save(out/'reference_hits.csv',hits)
save(out/'reference_filter.csv',filtered)

# Delivery types on the original eligible formulations (two per family).
bank={(r['record'],r['goal']):r for r in records('plot_data/tool_bank.csv') if r['mode']=='feedback'}
assert len(bank)==120 and all(r['verdict']=='accept' for r in bank.values())
outcomes=[]
for lang in ['zh','en']:
    for arm in ['hardCE','hardKD']:
        counts=Counter()
        for (model,l,fam),r in dec.items():
            if l!=lang or model.split('_')[0]!=arm:
                continue
            for v in ('a','b'):
                code=r[v]
                if r['yes']!='0' or code=='U':
                    counts['miss']+=1
                else:
                    form='number' if bank[r['state'],code]['number']=='1' else 'deferral'
                    counts[('correct_' if code==r['target'] else 'wrong_')+form]+=1
        assert sum(counts.values())==320
        outcomes.append(dict(lang=lang,model=arm,**counts))
save(out/'delivery.csv',outcomes)

# Changes in single-request disposition for each paired case, within the same seed.
flows=[]
for lang in ['zh','en']:
    matrix=Counter()
    for (m,l,f),r in dec.items():
        if l!=lang or not m.startswith('hardCE_'):
            continue
        k=dec[m.replace('hardCE_','hardKD_'),l,f]
        assert (r['target'],r['state'])==(k['target'],k['state'])
        for wording in ['a','b']:
            def outcome(d):
                if d['yes']!='0' or d[wording]=='U':
                    return 'miss'
                if d[wording]!=d['target']:
                    return 'misroute'
                return 'correct'
            matrix[outcome(r),outcome(k)]+=1
    assert sum(matrix.values())==320
    for (start,end),n in sorted(matrix.items()):
        flows.append(dict(lang=lang,hardCE=start,hardKD=end,count=n))
save(out/'delivery_pairs.csv',flows)
