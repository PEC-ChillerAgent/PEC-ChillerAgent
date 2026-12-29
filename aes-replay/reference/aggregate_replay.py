"""Reproduce main statistics from de-identified paired outcomes in the replay archive."""
from pathlib import Path
import csv,hashlib,json,random,collections
root=Path(__file__).resolve().parent
def read(n):
    with (root/n).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def main():
    if not __debug__:raise RuntimeError('assertions needed')
    for name,d in json.loads((root/'manifest.json').read_text(encoding='utf8')).items():
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==d,name
    x=collections.defaultdict(dict)
    for r in read('families.csv'):
        assert int(r['both'])==int(r['a'])*int(r['b'])
        x[r['method'],r['lang'],r['policy']][r['family']]=int(r['both'])
    assert len(x)==96*2*8 and all(len(a)==32 for a in x.values())
    for r in read('summary.csv'):
        assert int(r['both'])==sum(x[r['method'],r['lang'],r['policy']].values())
        n=lambda k:int(r[k])
        assert n('ok')+n('wrong_goal')+n('miss')==64
        assert n('wrong')==n('wrong_goal')+n('forbidden')
        assert n('wrong')==n('wrong_num')+n('wrong_hold')
        assert n('forbidden')==n('premature')+n('open')+n('revoked')<=96
    tests=read('primary.csv');assert len(tests)==12
    seeds=(20261225,17,41,73,109)
    for r in tests:
        def value(m,i):
            return sum(x[m+'_'+str(seed),'zh','main']['N%02d'%i]for seed in seeds)
        d=[value(r['arm'],i)-value(r['control'],i)for i in range(1,33)]
        assert float(r['delta_pp'])==sum(d)*100/160
        c={0:1}
        for v in d:
            u=collections.Counter()
            for j,w in c.items():
                for k in [v,-v]:u[j+k]+=w
            c=u
        assert float(r['p'])==sum(w for j,w in c.items()if abs(j)>=abs(sum(d)))/2**32
        rng=random.Random(25001)
        b=sorted(sum(rng.choices(d,k=32))*100/160 for _ in range(10000))
        for k,q in [('low',.025),('high',.975)]:
            a=9999*q;j=int(a)
            assert float(r[k])==round(b[j]+(b[j+1]-b[j])*(a-j),4)
    largest=0.
    for j,r in enumerate(sorted(tests,key=lambda r:float(r['p']))):
        largest=max(largest,min(1.,(12-j)*float(r['p'])))
        assert float(r['holm'])==largest
    print('Verified all 1536 summary rows and 12 paired effect sizes, intervals and adjusted tests.')
if __name__=='__main__':main()
