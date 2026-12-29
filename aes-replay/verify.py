"""Rebuild the reported statistics from fixed decision records, offline."""
from pathlib import Path
import hashlib,json,csv,sys,subprocess
D=Path(__file__).resolve().parent
if not __debug__:raise RuntimeError('Run Python without -O')
def read(f):return json.loads((D/f).read_text('utf-8-sig'))
def digest(n):return hashlib.sha256((D/n).read_bytes()).hexdigest()
files=read('checksums.json')
def check():
 for n,v in files.items():assert digest(n)==v,n
check()
print('Checked',len(files),'files.',flush=True)
def rows(n):
 with (D/n).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
for panel in ['reference','transfer']:
 tests=rows(panel+'/primary.csv')
 assert len(tests)==12 and all(int(x['passes'])==0 for x in tests)
 assert len(rows(panel+'/decisions.csv'))==2*32*96
assert len(rows('cycle_decisions.csv'))==92*288
families=read('inputs/orders.json')
assert len(families)==64
assert {r[k] for r in families for k in ['a','b','mixed','cancel','plan','no','yes']}==set(read('inputs/transfer_prompts.json'))
assert len(read('inputs/transfer_prompts.json'))==448
cycle=read('inputs/cycle_keys.json')
assert len(cycle)==288 and {r['id']for r in cycle}==set(read('inputs/cycle_prompts.json'))
assert len({(r['lang'],r['family'],r['current'],r['history'])for r in cycle})==288
scripts=['reference/aggregate_replay.py','reference/analysis.py','transfer/aggregate_replay.py','transfer/analysis.py','panel.py','summarize_cycle.py','split_effects.py','check_interface.py','replay_orders.py']
for f in scripts:
 p=D/f
 print('Running',f,flush=True)
 subprocess.run([sys.executable,'-B','-E','-s','-S','-X','utf8',p.name],cwd=p.parent,check=True)
check()
print('PASS. All nine checks passed. All tracked files match the recorded hashes after replay.')
