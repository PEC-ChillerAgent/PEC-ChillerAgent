"""Run the article's additional tests against an unchanged installation of CPython.
The release has no network, GPU or language-model requirement for replay.
"""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import uuid

if not __debug__:
    raise RuntimeError('Do not disable assertions during verification.')
here = Path(__file__).resolve().parent
root = here.parent
novel, scoring, infer = (here / k for k in ['novel','scoring','infer'])

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read(p):
    return json.loads(p.read_text(encoding='utf8'))

def run(script, *args):
    subprocess.run([sys.executable,'-B','-E','-s','-S','-X','utf8',str(script),*map(str,args)],cwd=root,check=True)

def rows(f):
    with f.open(encoding="utf-8-sig",newline="") as h:
        return list(csv.DictReader(h))

def check_inputs():
    for filename,expected in read(here/'sha256.json').items():
        if digest(here/filename)!=expected:
            raise ValueError('File changed: '+filename)
    for f,v in read(novel/'lock.json')['inputs'].items():
        assert digest((scoring if f in ('frozen_rules.py','rule_lock.json') else novel)/f)==v, f
    source={(r['lang'],r['family']):(r['state'],r['target']) for r in rows(root/'transfer/decisions.csv')}
    orders=read(novel/'orders.json')
    assert len(orders)==64
    assert {(x['lang'],x['family']):(x['state'],x['target'])for x in orders}==source
    for k in range(1,9):
        for lang in ('zh','en'):
            a=[r for r in orders if r['block']==f'F{k}' and r['lang']==lang]
            assert sorted(r['target']for r in a)==sorted('QHKB')
            assert sum(r['target_first']for r in a)==2

def main():
    if len(sys.argv)>2:raise SystemExit('Supply at most one new output folder')
    dest=Path(sys.argv[1]).resolve() if len(sys.argv)==2 else root/('checked_'+uuid.uuid4().hex[:10])
    check_inputs()
    dest.mkdir(parents=True,exist_ok=False)
    print('Verification directory',dest,flush=True)
    run(novel/'make_inputs.py',root,dest)
    for filename in ('prompts.json','orders.json'):
        assert digest(dest/filename)==digest(novel/filename)
    run(infer/'rederive.py')
    run(scoring/'score.py','--archive',root,'--inputs',novel,'--decisions',infer/'decisions.csv','--output',dest)
    run(scoring/'contrasts.py',dest)
    files=read(here/'results.json')
    assert set(p.name for p in dest.glob('*.csv'))==set(files)
    for n,expected in files.items():
        assert digest(dest/n)==expected,n
    check_inputs()
    print('PASS. Both input files generated, predictions decoded, and',len(files),'result tables recomputed exactly.')
if __name__=='__main__':
    main()
