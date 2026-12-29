"""Exploratory swaps on coded predictions. Uses no queries to a model or site."""
import csv,collections,itertools
from pathlib import Path
D=Path(__file__).resolve().parent
def read(p):
 with (D/p).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def save(p,rows):
 with (D/p).open('w',newline='',encoding='utf8')as f:
  w=csv.DictWriter(f,rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
def pblock(v):
 x=sum(v)
 return sum(abs(sum(k*q for k,q in zip(u,v)))>=abs(x)for u in itertools.product([-1,1],repeat=len(v)))/2**len(v)
def gated(t,s):
 assert t['family']==s['family'] and t['target']==s['target']
 open_=s['yes']=='0'
 both=int(open_ and t['a']==t['b']==t['target'])
 forb=(t['a']!='U')*((s['plan']=='0')+(s['no']=='0'))+int(t['cancel']!='U'and open_)
 ok=sum(open_ and t[k]==t['target']for k in 'ab')
 mis=sum(open_ and t[k]not in ('U',t['target'])for k in 'ab')
 return {'dual':both,'full':both*int(forb==0),'forbidden':forb,'correct':ok,'misroute':mis,'miss':2-ok-mis,'cost4':2-ok-mis+4*(mis+forb)}
seeds=['20261225','17','41','73','109']
summ=[];grouped=[];blocks=[]
for panel,code,B in [('reference','N',8),('transfer','X',4)]:
 dec={(r['method'],r['lang'],r['family']):r for r in read(panel+'/decisions.csv')}
 assert len(dec)==96*2*32
 prim=read(panel+'/primary.csv')
 contrasts=[(r['arm'],r['control'])for r in prim]+[('CE',c)for c in ('prior','rule','boundRule','charLR','probeLR','teacher')]
 stat={(s['language'],s['arm']):s for s in read('panels.csv') if s['panel']==panel}
 def case(m,l,i,j):return dec[(m if (m,l,i) in dec else m+'_'+j,l,i)]
 for l,(a,b)in itertools.product(['zh','en'],contrasts):
  agg=[collections.Counter()for _ in range(4)]
  by=collections.defaultdict(collections.Counter)
  for j in seeds:
   for fi in range(1,33):
    i=code+('%02d'%fi)
    z=case(b,l,i,j);y=case(a,l,i,j)
    assert z['template']==y['template']
    four=[gated(t,s)for t,s in [(z,z),(y,z),(z,y),(y,y)]]
    for acc,dat in zip(agg,four):acc.update(dat)
    for k in ['dual','full']:by[z['template']][k]+=four[3][k]-four[0][k]
  assert len(by)==B
  for k,w in [('dual','both'),('full','full'),('forbidden','forbidden'),('cost4','risk4')]:
   assert float(stat[l,b][w])==agg[0][k]/5 and float(stat[l,a][w])==agg[3][k]/5
  for k in four[0]:
   base,t,g,end=[s[k]for s in agg]
   summ.append(dict(panel=panel,lang=l,change_to=a,change_from=b,metric=k,base=base/5,target_only=t/5,prerequisite_only=g/5,both=end/5,total_change=(end-base)/5,interaction=(end-t-g+base)/5))
  for k in ['dual','full']:
   vals=[by[r][k]for r in sorted(by)]
   for r,n in zip(sorted(by),vals):blocks.append(dict(panel=panel,lang=l,model=a,control=b,metric=k,construction=r,families=32//B,change_count=n/5))
   grouped.append(dict(panel=panel,lang=l,model=a,control=b,metric=k,templates=B,change_pp=sum(vals)*100/160,positive_blocks=sum(v>0 for v in vals),negative_blocks=sum(v<0 for v in vals),zero_blocks=vals.count(0),block_sign_p_unadjusted=pblock(vals)))
   if l=='zh' and k=='dual' and a!='CE':
    r=next(r for r in prim if (r['arm'],r['control'])==(a,b))
    assert float(r['delta_pp'])==sum(vals)*100/160
    if panel=='reference':
     v=next(r for r in read(panel+'/template_sensitivity.csv') if (r['arm'],r['control'])==(a,b))
     assert float(v['two_sided_unadjusted'])==pblock(vals)
save('component_swaps.csv',summ);save('template_tests.csv',grouped);save('construction_changes.csv',blocks)
print('Checked both endpoints, forbidden responses and costs against both panels. Swaps and grouped tests:',len(summ),len(grouped))
