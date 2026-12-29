"""Check the engineering supplement using Python 3.13. Offline, no pretrained model."""
from pathlib import Path
import sys, argparse, subprocess, csv, json, hashlib, tempfile

if not __debug__:
    raise RuntimeError("Run with assertions active.")
base = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--archive", type=Path, default=base.parent / "aes-replay")
parser.add_argument("--table", type=Path, help="Local hospital measurements transcribed as described under hospital/.")
options = parser.parse_args()
old = options.archive.resolve()
assert (old/"checksums.json").is_file(), "Point --archive to the extracted aes-replay folder."
def check(*args):
    subprocess.run([sys.executable,'-B','-E','-s','-S','-X','utf8',*map(str,args)], check=True,cwd=base)
def payload(p):
    return p.read_bytes().replace(b"\r\n",b"\n")
def table(p):
    with p.open(encoding="utf-8-sig",newline="")as f:
        return list(csv.DictReader(f))
for k,v in json.loads((base/'manifest.json').read_text(encoding='utf8')).items():
    assert hashlib.sha256(payload(base/k)).hexdigest()==v, k
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    check(base/'ref26/verify_ref26.py')
    check(base/'stress/source_check.py', old, out/'groups')
    for f in (base/'stress/results').glob('*.csv'):
        assert payload(f)==payload(out/'groups'/f.name),f.name
    params=[]
    if options.table:
        raw=options.table.resolve()
        params=['--table',raw]
        check(base/'hospital/hospital_check.py',raw,'--out',out/'arithmetic.json')
        assert json.loads((base/'hospital/hospital_summary.json').read_bytes())==json.loads((out/'arithmetic.json').read_bytes())
    check(base/'site_replay.py', old, out/'run',*params)
    # Compare outcomes to strict family passes computed by the independent
    # v1.2 scoring implementation. This metric is insensitive to site values
    # when the engine returns a compliant value or deferral for every target.
    previous={(r['lang'],r['selector']):r for r in table(old/'validation/expected/summary.csv')
              if r['selector']==r['gate'] and r['guard']=='0'}
    for r in table(out/'run/crossed.csv'):
        if r['mode']!='sequential':
            continue
        s=previous[r['lang'],r['method']]
        assert float(r['strict'])==float(s['strict'])
        assert float(r['unauthorized'])==float(s['unauth'])
    print('PASS: manifest, Table 3, four source tables and ten strict and unauthorized totals.')
    if options.table:
        print('PASS: hospital arithmetic, verification outcomes and all 120 route records.')
    else:
        print('Physical recalculation requires --table. See hospital/README.md.')
