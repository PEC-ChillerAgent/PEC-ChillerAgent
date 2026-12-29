"""Check v1.4 locally with Python 3.13. Source PDFs are optional and remain local."""
from pathlib import Path
import hashlib,tempfile,subprocess,sys,argparse,csv
root=Path(__file__).resolve().parent
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def run(*args,deps=False):
 subprocess.run([sys.executable,'-B',*([] if deps else ['-E','-s','-S']),'-X','utf8',*map(str,args)],check=True)
def compare(a,b,mask):
 files=sorted(a.glob(mask))
 assert len(files)>0
 for f in files:
  assert sha(f)==sha(b/f.name),f.name
 print('Exact matches:',len(files),a.name,flush=True)
if __name__=='__main__':
 if not __debug__:raise ValueError('Enable assertions')
 p=argparse.ArgumentParser()
 p.add_argument('--archive',type=Path,default=root.parent/'aes-replay')
 p.add_argument('--controller',type=Path,default=root.parent/'aes-audit')
 p.add_argument('--pdf',nargs=2,type=Path,help='2017 and 2018 reports, in that order')
 opts=p.parse_args()
 files=(root/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines()
 for line in files:
  digest,name=line.split('  ',1)
  assert sha(root/name)==digest,name
 print('Files checked:',len(files),flush=True)
 with tempfile.TemporaryDirectory()as s:
  d=Path(s);(d/'inputs').mkdir()
  run(root/'blind/make_inputs.py',opts.archive,d/'inputs')
  compare(root/'blind',d/'inputs','*.json')
  run(root/'paired/paired.py',opts.archive,d/'paired')
  compare(root/'paired/results',d/'paired','*.csv')
  run(root/'fourth.py',opts.archive,d/'output')
  run(root/'diagnostics.py',d/'output')
  compare(root/'expected',d/'output','*.csv')
 if opts.pdf:run(root/'field/release/field_check.py','--controller',opts.controller,'--pdf',*opts.pdf,deps=True)
 else:print('Source reports omitted. Stored field paths only.')
 print('PASS. Frozen evaluation scores only. No training or model calls.')
