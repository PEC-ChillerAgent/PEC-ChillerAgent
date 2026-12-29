"""Run in the aes-replay v1.2 root. Argument is a writable output directory."""
from pathlib import Path
import sys,subprocess,csv,os,hashlib
if len(sys.argv)!=2:
    raise SystemExit("Usage: python -B path/to/update_figures.py OUTPUT_DIRECTORY")
here=Path(__file__).resolve().parent
data=Path.cwd().resolve()
if not (data/'plot_data'/'history.csv').is_file():
    raise SystemExit("Run from within the aes-replay v1.2 directory")
out=Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
env=dict(os.environ,PEC_REPLAY_DATA=str(data))
env.pop("PEC_ALIGNMENT",None)
with (here/'figure_manifest.csv').open(encoding='utf-8-sig') as h:
    digests=list(csv.DictReader(h))
for number in ['02','04','05']:
    subprocess.run([sys.executable,'-B','-X','utf8',str(here/('fig'+number+'.py'))],env=env,cwd=out,check=True)
    for ext in ['pdf','svg','png']:
        p=out/('Fig'+number+'.'+ext)
        exact=hashlib.sha256(p.read_bytes()).hexdigest()==digests[int(number)-1][ext+'_sha256']
        print(p.name,'exact match' if exact else 'different bytes (inspect fonts, library versions and rendering platform)')
