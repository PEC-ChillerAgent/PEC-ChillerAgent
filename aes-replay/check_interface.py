"""Replay fixed single-shift parsing and check the observation labels used for plotting."""
import csv,json,re,hashlib,collections
from pathlib import Path
D=Path(__file__).resolve().parent
def current(message,unit):
    # Single-shift records only. Reject ambiguous or malformed clocks. Never infer a date.
    rows=[]
    for part in message.split('|'):
        hit=list(re.finditer(r'(?<!\d)([01]\d|2[0-3]):([0-5]\d)\s+([A-Za-z0-9_-]+)\s+/\s+(.+)$',part.strip()))
        if len(hit)!=1:return None
        hh,mm,dev,body=hit[0].groups()
        if dev==unit and body.strip():rows.append((int(hh)*60+int(mm),body.strip()))
    if not rows:return None
    candidates={s for n,s in rows if n==max(r[0]for r in rows)}
    return candidates.pop()if len(candidates)==1 else None

def js(k):return json.loads((D/'inputs'/k).read_text('utf-8-sig'))
def load(k):
 with (D/k).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
examples=[('07:55 A / earlier | 07:58 A / revised | 08:10 B / other','A','revised'),('07:58 A / revised | 07:55 A / earlier','A','revised'),('07:58 A / revised | 07:58 A / revised','A','revised'),('07:58 A / first | 07:58 A / second','A',None),('07:58 B / item','A',None),('25:62 A / old','A',None),('09:00 A / accepted | 11:90 A / error','A',None),('09:00 A / action | 09:01 A / withdrawn','A','withdrawn')]
for msg,unit,expected in examples:assert current(msg,unit)==expected
for panel in ['reference','transfer']:
 p=js(panel+'_prompts.json')
 orders=js('reference_orders.json'if panel=='reference'else 'orders.json')
 keys=js('reference_targets.json'if panel=='reference'else 'targets.json')
 assert len(orders)==64 and len(p)==448 and len(keys)==32
 assert {u[k] for u in orders for k in ('a','b','mixed','yes','no','plan','cancel')}==set(p)
 for h,s in p.items():assert hashlib.sha256(s['prompt'].encode('utf8')).hexdigest()==h
 for u in orders:
  for item in ['a','b','cancel']:assert current(u[item+'_msg'],u['unit'])==p[u[item]]['text']
  assert p[u['mixed']]['text']==u['a_msg']
 for z in load(panel+'/decisions.csv'):assert z['target']=='QHKB'[keys[z['family']]]
 assert len(set((r['state'],r['target'])for r in load(panel+'/decisions.csv')))==32
c=load('plot_data/execution_checks.csv')
assert len(c)==120 and sum(int(x['answer_equal'])for x in c)==120
assert collections.Counter(x['batch_verdict']for x in c)==dict(accept=103,M=13,sequence=4)
bank=load('plot_data/tool_bank.csv')
assert len(bank)==240 and len({(r['mode'],r['record'],r['goal'])for r in bank})==240
obs={(r['record'],r['goal'],r['mode']):r for r in bank}
for row in load('reference/tool_audit.csv'):
 for m,key in [('feedback','sequential'),('fixed','fixed')]:
  z=obs[row['state'],row['goal'],m]
  assert z['path']==row[key]
  assert (z['verdict']=='accept')==(m=='feedback'or row['fixed_allowed']=='1')
n24=load('plot_data/N24.csv')
for m,i in [('CE',3),('KD',2),('hardCE',4),('hardKD',3)]:
 t=[z for z in n24 if z['method'].split('_')[0]==m]
 assert len(t)==5 and sum(int(z['ok'])for z in t)==i
 for z in t:assert z['verdict']=='accept'and z['path']==('CPM' if z['action']=='B' else 'C')
v=load('plot_data/training_budget.csv');assert len(v)==90
for j in {u['seed']for u in v}:
 g=[u for u in v if u['seed']==j]
 assert len(g)==18 and len({(u['initial'],u['trace'])for u in g})==1
 assert all(u['params']=='262144'and u['updates']=='240'for u in g)
print('Checked 384 message selections, eight boundary fixtures, prompt hashes, paired decisions and training budgets.')
