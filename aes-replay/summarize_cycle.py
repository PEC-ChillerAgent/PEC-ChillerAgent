"""Descriptive paired status-only experiment from coded decisions."""
from pathlib import Path
import csv,collections,statistics
P=Path(__file__).resolve().parent
def save(n,rows):
 with (P/n).open('w',encoding='utf8',newline='')as f:
  w=csv.DictWriter(f,rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
data=list(csv.DictReader((P/'cycle_decisions.csv').open(encoding='utf-8-sig')))
assert len(data)==288*92
m={}
for r in data:
 k=r['lang'],r['method'],int(r['family']),int(r['current']),r['history']
 assert k not in m
 m[k]=int(r['decision'])
rows=[];pool=collections.defaultdict(list)
for lang in ['zh','en']:
 for model in sorted({r['method']for r in data}):
  def p(i,g,h):return m[lang,model,i,g,h]==0
  change=sum(p(i,g,'prior_complete')!=p(i,g,'prior_failed')for i in range(1,17)for g in range(3))
  for h in ['prior_complete','prior_failed','selected_period']:
   a,b,c=[sum(p(i,g,h)for i in range(1,17))for g in range(3)]
   row=dict(blocked=16-a,incomplete=b,plan=c,wrong=b+c,flips=change)
   rows.append(dict(lang=lang,method=model,presentation=h,**row))
   pool[lang,model.split('_')[0],h].append(row)
save('cycle_by_seed.csv',rows)
result=[]
for (l,n,h),v in pool.items():
 result.append(dict(lang=l,arm=n,presentation=h,seeds=len(v),**{k:statistics.mean(i[k]for i in v)for k in v[0]}))
save('cycle_summary.csv',result)
print('Paired cycle counts verified for',len(result),'conditions.')
