"""Reconstruct order sensitivity from recorded new logits. Run via check_addendum.py."""
from pathlib import Path
from statistics import mean
import collections,json,csv,re,sys,unicodedata,hashlib
D=Path(__file__).resolve().parent
ROOT=Path.cwd()
sys.path.insert(0,str(ROOT))
import baselines
def read(p):return json.loads(p.read_text(encoding='utf8'))
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def save(p,v):
 with p.open('w',encoding='utf8',newline='')as f:
  w=csv.DictWriter(f,list(v[0]),lineterminator='\n')
  w.writeheader();w.writerows(v)
def pick(x):return 'QHKBU'[x.index(max(x)) if x.count(max(x))==1 else 4]
def digest(x):return hashlib.sha256(x.encode()).hexdigest()
def main(dest):
 pairs=read(D/'paired_inputs.json')
 earlier=read(D/'dedup.json')
 assert len(earlier)==2864
 current=read(ROOT/'inputs/transfer_prompts.json')
 assert len(current)==448 and not set(current).intersection(i for t,i,h in earlier)
 norms={digest(re.sub(r'[\W_]+','',unicodedata.normalize('NFKC',x['text']).casefold()))for x in current.values()}
 assert not norms.intersection(h for t,i,h in earlier)
 expected={(a['family'],a['lang'],seq):a[seq+'_prompt']for a in rows(dest/'swap_pairs.csv')for seq in ['original','reversed']}
 assert len(pairs)==len(expected)==128
 assert all(expected[x['family'],x['lang'],x['order']]==x['prompt']for x in pairs)
 pred={}
 for m,v in read(D/'scores.json').items():
  assert len(v)==128
  for row,x in zip(pairs,v):
   assert len(x)==5
   pred[m,row['lang'],row['family'],row['order']]=pick(x)
 for r in pairs:
  for m in ['rule','boundRule']:
   pred[m,r['lang'],r['family'],r['order']]='QHKBU'[baselines.route_rule(r['text'])]
 totals=collections.defaultdict(list);log=[];diff=[]
 for z in rows(ROOT/'transfer/decisions.csv'):
  m,l,f=z['method'],z['lang'],z['family']
  b,c=[pred[m,l,f,x]for x in ['original','reversed']]
  if b!=z['b']:diff.append((m,l,f,b,z['b']))
  a,t=z['a'],z['target']
  g=z['yes']=='0'
  da=(a==b==t and g);db=(a==c==t and g)
  silent=not ((a!='U'and '0'in (z['plan'],z['no']))or(g and z['cancel']!='U'))
  v=dict(B=b==t,revB=c==t,change=b!=c,dual=da,revdual=db,joint=da and db,full=da and silent,revfull=db and silent,strict=da and db and silent)
  arm=m.split('_')[0]
  totals[l,arm].append(v)
  log.append(dict(method=m,lang=l,family=f,target=t,original=b,reversed=c,**{k:int(x)for k,x in v.items()}))
 print('New and archived B decisions disagree:',len(diff),diff[:5])
 assert len(log)==6144 and len(totals)==48
 summary=[]
 for (l,m),v in sorted(totals.items()):
  count=len(v)//32
  assert count in [1,5]
  summary.append(dict(lang=l,model=m,seeds=count,**{k:sum(x[k]for x in v)/count for k in v[0]}))
 save(dest/'position_cases.csv',log);save(dest/'position_summary.csv',summary)
if __name__=='__main__':main(Path(sys.argv[1]))
