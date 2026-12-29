"""Descriptive paired comparisons of locked endpoints.
Usage: python -B contrasts.py RESULTS_DIRECTORY (after score.py).
A deterministic comparator is broadcast only to align the same families.
Family and template summaries always account for seed reuse.
"""
import csv
import sys
from itertools import product
from pathlib import Path
from collections import defaultdict
from statistics import mean

if not __debug__:
    raise RuntimeError('Use assertions')

# Positive delta means A passes more families. These are descriptive contrasts.
def pairings(available):
    out=[]
    def pair(design,sel,gate,other,othergate):
        if {(sel,gate),(other,othergate)} <= available:
            out.append((design,sel,gate,other,othergate))
    for comparator in ('rule','Field','FieldCE','General','charLR','probeLR','prior','teacher'):
        pair('fixedCE','CE','CE',comparator,'CE')
        pair('fixedCE','hardCE','CE',comparator,'CE')
        pair('fixedCE','hardKD','CE',comparator,'CE')
    for a,b in [('KD','CE'),('hardKD','hardCE'),('hardKD','hardMean'),('hardKD','hardShuffle'),
                ('hardKD','CE'),('hardCE','CE'),('hardKD','KD'),('General','Field')]:
        pair('fixedCE',a,'CE',b,'CE')
    for a,b in [('KD','CE'),('hardKD','hardCE'),('hardKD','hardMean'),('hardKD','hardShuffle'),
                ('hardCE','CE'),('hardKD','KD'),('hardKD','CE')]:
        pair('own',a,a,b,b)
    for comparator,g in [('Field','boundRule'),('Field','rule'),('General','General'),
                         ('boundRule','boundRule'),('charLR','charLR'),('probeLR','probeLR')]:
        for arm in ('CE','hardCE','hardKD'):
            pair('own',arm,arm,comparator,g)
        pair('gateChange',comparator,'CE',comparator,g)
    pair('swapTarget','hardKD','hardCE','hardCE','hardCE')
    pair('swapGate','hardCE','hardKD','hardCE','hardCE')
    return out

def collect(out):
    records=defaultdict(dict)
    blocks={}
    with (out/'families.csv').open(encoding='utf-8-sig',newline='') as fh:
        for r in csv.DictReader(fh):
            key=(r['lang'],r['selector'],r['gate'],r['guard'])
            i=(r['family'],r['seed'])
            assert i not in records[key]
            records[key][i]=r
            assert blocks.setdefault(r['family'],r['block'])==r['block']
    perms=sorted(set(blocks.values()))
    assert len(perms)==8
    signs=list(product((-1,1),repeat=len(perms)))
    assert len(signs)==256
    result=[]
    todo=pairings({(a,b) for _,a,b,_ in records})
    for lang in ('zh','en'):
        for typ,a,gate_a,b,gate_b in todo:
            for guard in ('0','1'):
                left=records[(lang,a,gate_a,guard)]
                right=records[(lang,b,gate_b,guard)]
                levels=sorted({s for f,s in set(left)|set(right)}-{'single'}) or ['single']
                def get(src,f,s,k):
                    return int((src[f,s] if (f,s)in src else src[f,'single'])[k])
                for key in ('strict','dual','full','joint'):
                    diff={(f,s):get(left,f,s,key)-get(right,f,s,key) for f in blocks for s in levels}
                    by_family={f:sum(diff[f,s] for s in levels) for f in blocks}
                    # No normal approximation or independent-seed p values.
                    leave=[100*mean(d for (f,s),d in diff.items() if blocks[f]!=group) for group in perms]
                    by_seed=[100*mean(diff[f,s] for f in blocks)for s in levels]
                    by_group=[sum(d for (f,s),d in diff.items() if blocks[f]==group) for group in perms]
                    observed=abs(sum(by_group))
                    hits=sum(abs(sum(d*w for d,w in zip(by_group,perm)))>=observed for perm in signs)
                    result.append(dict(lang=lang,design=typ,A=a,A_gate=gate_a,B=b,B_gate=gate_b,guard=guard,metric=key,
                        n_family=len(blocks),n_blocks=len(perms),n_seed_pairs=len(levels),
                        A_only=sum(v==1 for v in diff.values()),B_only=sum(v==-1 for v in diff.values()),
                        up_family=sum(v>0 for v in by_family.values()),down_family=sum(v<0 for v in by_family.values()),
                        tie_family=sum(v==0 for v in by_family.values()),
                        up_block=sum(v>0 for v in by_group),down_block=sum(v<0 for v in by_group),
                        tie_block=sum(v==0 for v in by_group),delta_pp=round(100*mean(diff.values()),6),
                        seed_min_pp=round(min(by_seed),6),seed_max_pp=round(max(by_seed),6),
                        omit_min_pp=round(min(leave),6),omit_max_pp=round(max(leave),6),
                        extreme_patterns=hits,template_p=hits/len(signs)))
    if not result:
        raise ValueError("No paired student comparisons. Pass score.py the recorded decisions.")
    with (out/'contrasts.csv').open('w',encoding='utf8',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(result[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(result)
    print('Wrote',len(result),'descriptive contrasts. No additional model calls.')

if __name__=='__main__':
    collect(Path(sys.argv[1]))

