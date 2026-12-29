"""Build a fourth panel from the frozen, separately authored templates.
Run next to author.py. No training inputs, scores or model calls.
"""
import sys,re,csv,json,unicodedata,hashlib,collections
from pathlib import Path
def digest(t):
    return hashlib.sha256(t.encode('utf8')).hexdigest()
def norm(t):
    return re.sub(r'[\W_]+','',unicodedata.normalize('NFKC',t).casefold())
def load(f):
    return json.loads(f.read_text('utf-8-sig'))
def dump(f,v):
    f.write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,indent=1)+'\n',encoding='utf8',newline='\n')
# Unit names, work-order IDs and quantity phrases are independent of policy outputs.
terms={
'zh':[
 ['机组制冷量','冷凝器排热量','整机性能系数 COP','热平衡残差'],
 ['蒸发器侧制冷功率','冷却水侧排热功率','整机的制冷能效比','机组两侧热收支差额'],
 ['机组向用户提供的冷量','冷凝侧的散热功率','按整机用电计算的 COP','整机能量平衡差值'],
 ['冷冻水回路的制冷量','向冷却塔排放的热功率','制冷量与整机输入功率的比值','排热量扣除制冷量和整机电功率后的残差']],
'en':[
 ['chiller cooling duty','condenser heat rejection','whole-unit COP','heat balance residual'],
 ['evaporator cooling capacity','heat rejected to the condenser water','coefficient of performance of the whole chiller','net heat balance error for the chiller'],
 ['cooling output delivered to the load','heat dissipated on the condenser side','COP based on total chiller power','energy balance residual for the unit'],
 ['cooling duty of the chilled-water circuit','rate of heat rejection to the tower','ratio of cooling duty to whole-unit electrical power','residual after subtracting cooling duty and electrical power from heat rejection']]}
def build(root,out):
    from author import make
    old=load(root/'inputs/transfer_prompts.json')
    def wrap(task,text):
        a=next(v for v in old.values()if v['task']==task)
        assert a['prompt'].count(a['text'])==1
        return a['prompt'].replace(a['text'],text)
    extra=load(root/'addendum/dedup.json')
    seen={z[2] for z in extra}
    prev=list(old.values())+list(load(root/'inputs/cycle_prompts.json').values())+[s for s in load(root/'addendum/paired_inputs.json') if s['order']=='reversed']
    seen.update(digest(norm(x['text']))for x in prev)
    prev3=list(load(root/'validation/novel/prompts.json').values())
    seen.update(digest(norm(x['text'])) for x in prev3)
    prev+=prev3
    base={'W%02d'%(i+1):('ALL','QHKB'[i%4])for i in range(48)}
    prompts={};orders=[]
    for lang in ['zh','en']:
        for k,(family,(state,target))in enumerate(sorted(base.items())):
            j=k//4
            t='QHKB'.index(target)
            y=(t+1+j%3)%4
            uid=str(8101+((k*13+3)%48))
            xname=terms[lang][j%4][t];yname=terms[lang][j%4][y]
            parts=make(j,lang,uid,xname,yname)
            for role in ('yes','plan','no'):
                q0,l0=parts[role].split('\n')
                parts[role]=('核实事项：'+q0+'\n记录：'+l0 if lang=='zh' else 'Event: '+q0+'\nLog: '+l0)
            assert set(parts)==set('a b rev cancel yes plan no'.split())
            assert all(xname in parts[v] for v in ('a','b','rev','cancel'))
            assert parts['b']!=parts['rev'] and sorted(parts['b'])==sorted(parts['rev'])
            assert all(yname in parts[v] for v in ('b','rev'))
            if (parts['b'].index(xname)<parts['b'].index(yname))!=bool((t+j)%2):
                parts['b'],parts['rev']=parts['rev'],parts['b']
            row=dict(family=family,state=state,target=target,block='F'+str(j+1),lang=lang,uid=uid,
                     target_first=int(parts['b'].index(xname)<parts['b'].index(yname)))
            for role,txt in parts.items():
                task='route' if role in ('a','b','rev','cancel')else 'status'
                if task=='status':assert txt.count('\n')==1
                prompt=wrap(task,txt)
                ident=digest(prompt)
                assert ident not in prompts
                assert digest(norm(txt))not in seen
                prompts[ident]=dict(prompt=prompt,text=txt,task=task)
                row[role]=ident
            orders.append(row)
    assert len(prompts)==len(set(norm(z['text'])for z in prompts.values()))==672
    assert len(orders)==96
    assert all(sum(z['target_first']for z in orders if z['lang']==lang and z['block']==f'F{j}')==2 for j in range(1,13)for lang in ['zh','en'])
    assert len({(o['lang'],o['block'],o['target'])for o in orders})==96
    dump(out/'orders.json',orders);dump(out/'prompts.json',prompts)
    print(len(extra)+len(prev),'earlier records (including repeats).',len(seen),'unique normalized digests.',len(prompts),'new prompts. No exact overlap after normalization.')
if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    build(Path(sys.argv[1]),Path(sys.argv[2]))
