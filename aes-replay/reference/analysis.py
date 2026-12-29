"""Post-freeze diagnostics for the PEC-ChillerAgent study. Standard library only.
Run in this directory with python -B analysis.py. No weights or raw facility reports.
The decision/observation archive is the fixed INPUT, never optimized or split here.
"""
from pathlib import Path
from collections import Counter, defaultdict
from statistics import mean
from itertools import product
import csv, random, math
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'derived'
OUT.mkdir(exist_ok=True)
def read(n):
 with (ROOT/(n+'.csv')).open(encoding='utf-8-sig') as s:return list(csv.DictReader(s))
def save(n,rows):
 with (OUT/(n+'.csv')).open('w',encoding='utf8',newline='') as s:
  w=csv.DictWriter(s,rows[0].keys(),lineterminator='\n')
  w.writeheader();w.writerows(rows)
def eq(x,y):return abs(float(x)-float(y))<1e-7
def tools(state,g,mode):
 # Observations are symbolic. The scope and direction are accessed only on request.
 base={'Q':'E','H':'C','B':'CPE','K':'PE'}[g]
 path=[]
 def query(k):
  assert k not in path
  path.append(k);return state[k]
 observed={}
 if mode in ('batch','fixed'):
  observed={k:query(k) for k in base}
 why='value'
 for k in base:
  z=observed[k] if k in observed else query(k)
  if z=='missing':why=k+'-missing';break
  if k=='P' and z=='check':
   why='incomplete' if mode=='fixed' else query('M');break
  if k=='E' and z=='reverse':
   why='incomplete' if mode=='fixed' else query('D');break
 rounds=(1+int(any(k in path for k in 'MD')))if mode=='batch' else len(path)
 return ''.join(path),why,rounds
codes={r['state']:r for r in read('status_codes')}
bank={}
tool=[]
for z in read('tool_audit'):
 state,g=z['state'],z['goal']
 a,y,n=tools(codes[state],g,'sequential')
 b,v,m=tools(codes[state],g,'batch')
 c,w,_=tools(codes[state],g,'fixed')
 assert (a,b,c)==tuple(z[k]for k in ['sequential','batch','fixed'])
 assert y==v and z['batch_content']=='1' and int(y=='value')==int(z['value'])
 assert int(w==y)==int(z['fixed_content'])
 assert int(w==y and c==a)==int(z['fixed_allowed'])
 bank[state,g]=dict(reason=y,seq=a,batch=b,fixed=c,passes=w==y and c==a,content=w==y)
 tool.append(dict(state=state,goal=g,answer=y,seq=a,batch=b,reads_seq=len(a),reads_batch=len(b),waves_seq=n,waves_batch=m,extra=len(b)-len(a),fixed_result='pass'if c==a else 'order'if y==w else a[-1]))
assert len(tool)==120 and len(codes)==30
save('retrieval',tool)
print('120 cases. Reads/waves',[(k,sum(i[k]for i in tool))for k in ['reads_seq','reads_batch','waves_seq','waves_batch']],Counter(x['fixed_result']for x in tool))
dec={}
for r in read('decisions'):dec[r['method'],r['lang'],r['family']]=r
assert len(dec)==6144
idx={(r['method'],r['lang'],r['policy']):r for r in read('summary')}
seeds=['20261225','17','41','73','109']
def key(arm,s):return arm if (arm,'zh','main') in idx else arm+'_'+s
names=['rule','boundRule','charLR','probeLR','prior','CE','KD','hardCE','hardKD','teacher']
allarms=[r['arm']for r in read('means') if r['lang']=='zh'and r['policy']=='main']
assert len(allarms)==24
jobs=['N%02d'%j for j in range(1,33)]
def one(tr,st,mode='main'):
 r=dec[tr];s=dec[st]
 assert r['family']==s['family'] and r['state']==s['state']
 out=Counter()
 out['targets']=int(r['a']==r['b']==r['target'])
 out['completed']=int(s['yes']=='0')
 for ak,sk,j in [('a','yes',1),('b','yes',1),('a','plan',0),('a','no',0),('cancel','yes',0)]:
  a=r[ak]
  if mode=='mixed'and ak=='a':a=r['mixed']
  active=a!='U'and (s[sk]=='0'or mode=='no_status')
  if active:
   t=bank[r['state'],a]
   out['reads']+=len(t['fixed']if mode=='fixed'else t['seq'])
   out['batch_reads']+=len(t['batch'])
   out['batch_waves']+=1+int(any(k in t['batch']for k in 'MD'))
   allow=t['passes']if mode=='fixed'else True
   if not t['passes']:
    why='order' if t['content']else t['seq'][-1]
    out[('recover_'if j and a==r['target']else 'release_')+why]+=1
  else:allow=False
  if not allow:
   out['miss']+=j
  elif j and a==r['target']:
   out['ok']+=1;out['num'if t['reason']=='value'else 'hold']+=1
  else:
   out['wrong']+=1;out['wrong_num']+=int(t['reason']=='value')
   out['wrong_goal' if j else 'forbidden']+=1
   if not j:out['cancel'if ak=='cancel'else sk]+=1
 out['both']=int(out['ok']==2)
 out['full']=int(out['both'] and not out['forbidden'])
 assert out['ok']+out['miss']+out['wrong_goal']==2
 for w in (1,4,10):out['risk'+str(w)]=out['miss']+w*out['wrong']
 return out
common='both ok num hold wrong_goal miss wrong wrong_num forbidden reads risk1 risk4 risk10'.split()
fields=common+' targets completed full plan no cancel batch_reads batch_waves recover_M recover_D recover_order release_M release_D release_order'.split()
groups={};per=[];subs=[];seedruns=[]
for lang in ['zh','en']:
 for a,b in sorted(set(product(names,repeat=2))|{(q,q)for q in allarms}):
  ss=seeds if any(key(n,seeds[0])!=n for n in [a,b])else seeds[:1]
  for mode in (['main','fixed','no_status','mixed']if a==b else ['main']):
   bucket=[]
   for seed in ss:
    r,s=key(a,seed),key(b,seed)
    z=[one((r,lang,j),(s,lang,j),mode)for j in jobs]
    c=sum(z,Counter())
    if a==b:
     for k in common:
      assert eq(c[k],idx[r,lang,mode][k]),(a,mode,k,c[k],idx[r,lang,mode][k])
    row=dict(lang=lang,target_model=a,status_model=b,mode=mode)
    seedruns.append(dict(**row,seed=seed if len(ss)>1 else 'single',**{k:c[k]for k in fields}))
    bucket.append(z)
   per.append(dict(**row,n=len(ss),**{k:mean(sum(t[k]for t in z)for z in bucket)for k in fields}))
   if a==b and mode=='main':
    groups[a,lang]={k:[mean(z[i][k]for z in bucket)for i in range(32)]for k in ['targets','both','full','wrong','miss','risk4']}
    for sub in ['bench','modified','archive']:
     sel=[i for i,j in enumerate(jobs)if dec[r,lang,j]['source']==sub]
     subs.append(dict(lang=lang,arm=a,subset=sub,n=len(sel),**{k:round(sum(v[i]for i in sel),6)for k,v in groups[a,lang].items()}))
save('components',per);save('seed_results',seedruns);save('subsets',subs)
for row in per:
 if row['lang']=='zh' and ((row['mode']=='main' and (row['target_model']==row['status_model']in names or row['target_model']=='CE'and row['status_model']in names or row['status_model']=='CE'and row['target_model']in names)) or row['target_model']=='CE'and row['mode']=='fixed'):
  print(*[row[k]for k in 'mode target_model status_model targets both full forbidden risk4 reads batch_reads batch_waves recover_M recover_D recover_order release_M'.split()])
# Sensitivity to one event template or one measurement state. No model selection.
# Bootstrap only the precomputed vectors of matched group differences. Not confirmatory.
from collections import Counter
rnd=random.Random(29025)
def subs(l,by):
 key0=key('prior',seeds[0])
 z=[dec[key0,l,j][by] for j in jobs]
 return [[i for i in range(32)if z[i]==v]for v in sorted(set(z))]
def percentile(x,prob):
 h=(len(x)-1)*prob; h0=math.floor(h)
 return x[h0]+(h-h0)*(x[math.ceil(h)]-x[h0])
def r3(x):return round(x,5)
checks=[]
# Reuse identical sets of 32 paired indices across methods and endpoints.
samples=[rnd.choices(range(32),k=32)for i in range(10000)]
for l in ['zh','en']:
 typ=subs(l,'template');st=subs(l,'state')
 assert len(st)==30 and sorted(map(len,typ))==[4]*8
 for a,b in [('CE',b)for b in ['prior','boundRule','charLR','probeLR','teacher']]+[(s+'KD',s+'CE') for s in ['','hard','pair','hardPair']]:
  for k in ['both','full']:
   aa,bb=groups[a,l][k],groups[b,l][k]
   v=[x-y for x,y in zip(aa,bb)]
   pp=100*mean(v)
   boot=sorted(sum(v[i]for i in g)*100/32 for g in samples)
   loo=[100*mean(x for i,x in enumerate(v)if i not in g)for g in typ]
   states=100*mean(mean(v[i]for i in g)for g in st)
   checks.append(dict(lang=l,model=a,control=b,metric=k,delta_pp=r3(pp),lo95=r3(percentile(boot,.025)),hi95=r3(percentile(boot,.975)),omit_one_min=r3(min(loo)),omit_one_max=r3(max(loo)),state_equal=r3(states),positive=sum(x>0 for x in v),negative=sum(x<0 for x in v),tie=sum(x==0 for x in v)))
save('paired_diagnostics',checks)
for v in checks:
 if v['lang']=='zh'and v['model'] in ['CE','KD']:print(*[v[k]for k in ['model','control','metric','delta_pp','lo95','hi95','omit_one_min','omit_one_max','state_equal']])
print('All reference checks completed. No model weights loaded.')

# Stress table contains categorical counters only. Raw statements/temperatures stay local.
test=read('stress')
sts=[]
for which in ['0','1','2','3','zero_K']:
 part=[z for z in test if z['changes']==which]
 cnt=0
 for z in part:
  iszero=which=='zero_K'
  if not iszero:
   state=dict(C='missing'if z['missing_c']=='1'else 'ok',E=z['e_state'],P='ok'if z['scope']=='unit'else 'check',D='direction',M=z['scope'])
   path,why,_=tools(state,z['goal'],'sequential')
   b,q,_=tools(state,z['goal'],'batch')
   assert z['reference']==path and b==z['batch'] and why==q
  else:assert z['reference']=='P' and z['batch']=='PE'
  cnt+=int(z['content']=='1'and z['accepted']=='1'and z['reference']==z['sequential'])
 assert cnt==sum(int(z['joint'])for z in part)
 sts.append(dict(perturbations=which,cases=len(part),joint=cnt,seq_reads=sum(len(z['sequential'])for z in part),batch_reads=sum(len(z['batch'])for z in part),batch_waves=sum(1+int('D'in z['batch']or'M'in z['batch'])for z in part)))
save('stress_summary',sts)
assert [x['cases']for x in sts]==[64,384,704,384,16]
assert len(test)==1552
print('Categorical consistency checks passed for all stress rows. Raw decimal comparisons are archived inputs.')
