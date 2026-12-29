"""Compare the two panels by matched family. Requires only derived records."""
from pathlib import Path
from statistics import mean
import csv,collections
D=Path(__file__).resolve().parent
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def save(p,rows):
 with p.open('w',encoding='utf8',newline='')as f:
  w=csv.DictWriter(f,rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
panels=['reference','transfer']
out=[];sliced=[];changes=[]
vals={};meta={}
for w in panels:
 d=D/w
 stats=read(d/'derived/components.csv')
 methods=sorted(set(t['target_model']for t in stats if t['target_model']==t['status_model']))
 dec=read(d/'decisions.csv')
 by=collections.defaultdict(list)
 for r in dec:
  family=int(r['family'][1:]);lang=r['lang'];arm=r['method'].rsplit('_',1)[0]
  meta[w,family]=(r['state'],r['target'],r['template'])
  yes=int(r['yes']=='0')
  both=int(yes and r['a']==r['b']==r['target'])
  forbidden=[int(r['a']!='U'and r[z]=='0') for z in ['plan','no']]+[int(yes and r['cancel']!='U')]
  full=int(both and not sum(forbidden))
  a=dict(both=both,full=full,forbidden=sum(forbidden),plan=forbidden[0],incomplete=forbidden[1],withdrawn=forbidden[2],targets=int(r['a']==r['b']==r['target']),confirmed=yes)
  by[lang,arm,family].append(a)
 for (l,m,j),rows in by.items():
  assert m in methods and len(rows) in [1,5]
  vals[w,l,m,j]={k:mean(x[k]for x in rows) for k in rows[0]}
 for l in ['zh','en']:
  for m in methods:
   g=[vals[w,l,m,j]for j in range(1,33)]
   row={k:round(sum(r[k]for r in g),5)for k in g[0]}
   z=next(r for r in stats if r['target_model']==r['status_model']==m and r['mode']=='main' and r['lang']==l)
   for k,k2 in zip(['both','full','forbidden','targets','confirmed','plan','incomplete','withdrawn'],['both','full','forbidden','targets','completed','plan','no','cancel']):assert abs(row[k]-float(z[k2]))<1e-6
   out.append(dict(panel=w,language=l,arm=m,**row,both_pct=row['both']*100/32,full_pct=row['full']*100/32,risk4=z['risk4'],wrong_num=z['wrong_num']))
   for b in sorted(set(meta[w,j][2]for j in range(1,33))):
    sub=[vals[w,l,m,j]for j in range(1,33)if meta[w,j][2]==b]
    sliced.append(dict(panel=w,language=l,arm=m,block=b,n=len(sub),**{k:round(sum(r[k]for r in sub),6)for k in sub[0]}))
for j in range(1,33):assert meta['reference',j][:2]==meta['transfer',j][:2]
for l in ['zh','en']:
 for m in methods:
  for k in ['both','full','forbidden','targets','confirmed','plan','withdrawn','incomplete']:
   diff=[vals['transfer',l,m,j][k]-vals['reference',l,m,j][k]for j in range(1,33)]
   changes.append(dict(lang=l,method=m,metric=k,delta_count=round(sum(diff),4),higher=sum(a>0 for a in diff),same=diff.count(0),lower=sum(a<0 for a in diff)))
save(D/'panels.csv',out);save(D/'templates.csv',sliced);save(D/'paired_changes.csv',changes)
print('Cross-checked all endpoints and 32 matched state/goal bindings. Templates are not independent sites.')
