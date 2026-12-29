"""Recompute the article addendum in a temporary directory."""
import hashlib, subprocess, sys, uuid,json
from pathlib import Path
A=Path(__file__).resolve().parent
R=A.parent
assert __debug__
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check():
 for f,h in json.loads((A/'manifest.json').read_text('utf8')).items():
  assert sha(A/f)==h,f
check()
def regenerate():
 d=R/('checked_'+uuid.uuid4().hex[:10])
 d.mkdir()
 print('Writing verification output to',d.name)
 for name,args in [('single_shift',['--output']),('order_control',['--output']),('position',[]),('paired_robustness',['--out'])]:
  subprocess.run([sys.executable,'-B','-E','-s','-S','-X','utf8',str(A/(name+'.py'))]+args+[str(d)],cwd=R,check=True)
 outputs=sorted(p.name for p in d.iterdir())
 assert len(outputs)==10,outputs
 for f in outputs:assert sha(d/f)==sha(A/f),f
regenerate()
check()
print('PASS. Regenerated ten CSVs. The source-file calculations and graphics have separate instructions.')
