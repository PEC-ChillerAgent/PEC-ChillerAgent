"""Recreate fourth-panel student and rule evaluations, with a crossed controller check."""
from pathlib import Path
import json,sys,csv,hashlib,collections,math,itertools
from statistics import mean
root=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
def save(name,values):
 with (dest/(name+'.csv')).open('w',encoding='utf8',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(values[0]),lineterminator='\n');w.writeheader();w.writerows(values)
def calc(h):
 return int(h['yes']=='0')
def decision(z,task):
 s='QHKBU' if task=='route'else '012'
 v=z[:len(s)]
 assert len(s)==len(v)and all(map(math.isfinite,v))
 return s[v.index(max(v))]if v.count(max(v))==1 else s[-1]
def rowout(h,y):
 u=sum([h['yes']=='0'and h['cancel']!='U',h['plan']=='0' and h['a']!='U',h['no']=='0'and h['a']!='U'])
 v=[h[k]if calc(h)else'U'for k in ('a','b','rev')]
 return dict(strict=int(u==0 and v.count(y)==3),right=v.count(y),miss=v.count('U'),wrong=3-v.count('U')-v.count(y),unauth=u)
def number(n):return round(n,6)
def gen(archive):
 sys.path.insert(0,str(archive/'validation/scoring'))
 import score
 base,field,_,_=score.load_archive(archive)
 orders=read(root/'blind/orders.json');prompts=read(root/'blind/prompts.json')
 ids=sorted(prompts);info=read(root/'lock.json')['plan']
 assert len(ids)==672 and len(orders)==96
 assert all(sha(root/'blind'/f)==v for f,v in info['inputs'].items())
 log=[];names=[];seeds=list(map(str,info['seeds']))
 def add(m,r,h):
  model,seed=m.rsplit('_',1) if '_'in m else(m,'fixed')
  log.append(dict(method=model,seed=seed,lang=r['lang'],block=r['block'],family=r['family'],target=r['target'],**h,**rowout(h,r['target'])))
 for r in orders:
  rules,*_=score.build_rules({k:prompts[r[k]]['text'] for k in score.INPUT},base,field)
  for name,h in rules.items():add(name,r,h)
 for file in ['scores8.json','controls.json','scores14.json']:
  if file=='scores14.json' and not (root/file).exists():continue
  bundle=read(root/file)
  assert bundle['manifest']==sha(root/'lock.json')
  for m,zs in sorted(bundle['scores'].items()):
   assert len(zs)==672
   d={id:decision(z,prompts[id]['task'])for z,id in zip(zs,ids)}
   for r in orders:add(m,r,{k:d[r[k]]for k in score.INPUT})
 save('decisions',log)
 H={(h['method'],h['seed'],h['lang'],h['family']):h for h in log}
 assert len(H)==len(log)
 N=sorted(set(h['method']for h in log))
 summary=[];seedrows=[];stat=[];comp=[];cross=[]
 with (root/'field/release/routes.csv').open(encoding='utf-8-sig')as f:
  routes={(r['point'],r['target']):r['status']for r in csv.DictReader(f)if r['policy']=='sequential'}
 assert len(routes)==96
 for lang in ['zh','en']:
  groups={};sby={}
  for name in N:
   gr=[h for h in log if h['lang']==lang and h['method']==name]
   sel=seeds if len(gr)==240 else ['fixed'];n=len(sel)
   acc=collections.Counter();v=collections.Counter();vtemp=collections.Counter()
   for sid in sel:
    g=[h for h in gr if h['seed']==sid];assert len(g)==48
    rr={key:sum(h[key]for h in g) for key in ('strict','right','miss','wrong','unauth')}
    assert sum(rr[k]for k in ['right','miss','wrong'])==144
    acc.update(rr)
    seedrows.append(dict(lang=lang,method=name,seed=sid,**rr))
    for h in g:
     v[h['family']]+=h['strict'];vtemp[h['block']]+=h['strict']
   assert len(v)==48 and len(vtemp)==12
   groups[name]=vtemp
   disagreement=sum(k*(n-k)for k in v.values())
   allok=sum(k==n for k in v.values());none=sum(k==0 for k in v.values())
   summary.append(dict(lang=lang,method=name,runs=n,total=acc['strict'],**{k:number(val/n)for k,val in acc.items()},allpass=allok,never=none,disagree=disagreement if n>1 else ''))
   for point in sorted({k[0]for k in routes}):
    cnt=collections.Counter()
    for h in gr:
     for role in ['a','b','rev']:
      y=h[role] if calc(h)else'U'
      cnt['miss'if y=='U'else 'wrong' if y!=h['target']else routes[point,y]]+=1
    assert cnt['number']+cnt['deferred']==acc['right']and cnt['miss']==acc['miss']and cnt['wrong']==acc['wrong']
    cross.append(dict(lang=lang,method=name,point=point,runs=n,**{k:number(cnt[k]/n)for k in ('number','deferred','miss','wrong')},unauth=number(acc['unauth']/n),strict=number(acc['strict']/n)))
  for model1,model2 in [('CE','KD'),('hardCE','hardKD'),('hardCE','hardOK')]:
   grid=[]
   for x,y in [(model1,model1),(model2,model1),(model1,model2),(model2,model2)]:
    ok=0
    for a in log:
     if a['lang']!=lang or a['method']!=x:continue
     b=H[y,a['seed'],lang,a['family']]
     ok+=rowout(dict(a,**{k:b[k] for k in ['yes','no','plan']}),a['target'])['strict']
    grid.append(ok)
   cc,kc,ck,kk=grid
   comp.append(dict(lang=lang,first=model1,second=model2,cc=cc,kc=kc,ck=ck,kk=kk,selector=(kc-cc+kk-ck)/2,gate=(ck-cc+kk-kc)/2))
  tests=[]
  for name in ['hardCE','hardKD','hardRotate','hardPool']:
   diff=[groups['hardOK'][b]-groups[name][b]for b in sorted(groups[name])]
   p=sum(abs(sum(x*y for x,y in zip(z,diff)))>=abs(sum(diff))for z in itertools.product([-1,1],repeat=12))/4096
   sf=[x for x in seedrows if x['lang']==lang]
   d=[sum(x['strict']*(1 if x['method']=='hardOK'else -1) for x in sf if x['seed']==s and x['method']in {'hardOK',name})for s in seeds]
   assert sum(diff)==sum(d)
   tests.append(dict(lang=lang,comparator=name,total_difference=sum(d),pp=number(100*sum(d)/240),seed_win=sum(j>0 for j in d),seed_tie=d.count(0),seed_loss=sum(j<0 for j in d),blocks_win=sum(j>0 for j in diff),blocks_tie=diff.count(0),blocks_loss=sum(j<0 for j in diff),p=p))
  adj=0
  for ix,row in enumerate(sorted(tests,key=lambda a:a['p'])):
   adj=max(adj,min(1,row['p']*(4-ix)));row['holm']=adj
  stat.extend(tests)
 for fname,rr in [('summary',summary),('seeds',seedrows),('tests',stat),('decomposition',comp),('crossed',cross)]:save(fname,rr)
 print(len(log),'family decisions and',len(cross),'crossed summary rows. Each site reuses every language decision.')
if __name__=='__main__':
 assert __debug__
 dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=False)
 gen(Path(sys.argv[1]).resolve())
