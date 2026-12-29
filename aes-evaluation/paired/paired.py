"""Descriptive CE/KD substitution and stability audit, CPython 3.13, stdlib."""
from pathlib import Path
from collections import Counter, defaultdict
from itertools import combinations
import argparse, csv, hashlib, json

if not __debug__:
    raise RuntimeError("Use Python with assertions enabled.")
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("archive",type=Path,help="extracted aes-replay folder")
parser.add_argument("out",type=Path,help="fresh output directory")
args=parser.parse_args()
root=args.archive
used={}
def source(rel):
    raw=(root/rel).read_bytes().replace(b"\r\n",b"\n")
    used[rel]=hashlib.sha256(raw).hexdigest()
    return raw.decode("utf-8-sig")

def js(rel):
    return json.loads(source(rel))

def rows(rel):
    return list(csv.DictReader(source(rel).splitlines()))

def write(name, data):
    with (args.out / (name+".csv")).open("x",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,list(data[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(data)

seeds=tuple(js("study_design.json")["training"]["seeds"])
assert len(set(seeds))==5
langs=("zh","en")
panels=("reference","transfer","third")
variants=("CE","KD","hardCE","hardKD","mean","hardMean","shuffle","hardShuffle")
differences=[]
arms={m+"_"+str(s):(m,s) for m in variants for s in seeds}
pos={(r["method"],r["lang"],r["family"]):r for r in rows("addendum/position_cases.csv")}
third={(r["lang"],r["family"]):r for r in js("validation/novel/orders.json")}
bank={(r["record"],r["goal"]):r["verdict"] for r in rows("plot_data/tool_bank.csv") if r["mode"]=="feedback"}
assert len(bank)==120 and set(bank.values())=={"accept"}
# Under these receipts, a correct selection at a confirmed gate is a
# correct delivery, whether a value or a justified deferral.
data={}
assign={}
for p in panels:
    for r in rows("validation/infer/decisions.csv" if p=="third" else p+"/decisions.csv"):
        method,lang,fam=r["method"],r["lang"],r["family"]
        if method not in arms:
            continue
        m,s=arms[method]
        if p=="transfer":
            pair=pos[method,lang,fam]
            assert r["target"]==pair["target"]
            if r["b"]!=pair["original"]:
                differences.append((method,lang,fam))
            r["b_pair"]=pair["original"]
            r["rev"]=pair["reversed"]
        elif p=="third":
            meta=third[lang,fam]
            r.update(state=meta["state"],target=meta["target"],template=meta["block"])
        state,target=r["state"],r["target"]
        assert all(bank[state,g]=="accept" for g in "QHKB")
        key=p,lang,m,s,state,target
        assert key not in data
        data[key]=r
        meta=fam,r["template"]
        assert assign.setdefault((p,state,target),meta)==meta
assert len(data)==3*2*8*5*32 and len(assign)==3*32
assert differences==[("mean_41","en","X21")]
pairs=sorted({(state,target) for p,state,target in assign})
assert len(pairs)==32 and len({st for st,t in pairs})==30

def score(t,g,target,slots):
    # A, B and optionally reversed B use the same confirmation. The two
    # negative status records are applied only to A. Cancel uses confirmation.
    ready=g["yes"]=="0"
    chosen=[t[k] if ready else "U" for k in slots]
    missed=chosen.count("U")
    wrong=len(slots)-missed-chosen.count(target)
    blocked=int(t["cancel"]!="U" and ready)+sum(t["a"]!="U" and g[k]=="0" for k in ("plan","no"))
    return dict(passed=int(not(missed or wrong or blocked)),miss=missed,
                wrong=wrong,unauthorized=blocked)

def majority(models,slots):
    # A fixed no-fit policy. If there is no absolute majority, return
    # no assignment or insufficient evidence. No outcome or label is read.
    result={}
    for k in (*slots,"cancel","yes","plan","no"):
        action,n=Counter(v[k] for v in models).most_common(1)[0]
        result[k]=action if n>=3 else ("2" if k in ("yes","plan","no") else "U")
    return result

def counts(seq):
    return tuple(sum(x>0 for x in seq) if i==1 else sum(x<0 for x in seq) if i<0 else sum(x==0 for x in seq) for i in (1,0,-1))

def analyze(p,l,h,n):
    slots=("a","b") if n==5 else ("a","b","rev")
    a,b=(("hardCE","hardKD") if h else ("CE","KD"))
    common=dict(panel=p,lang=l,training=("hard" if h else "standard"),requests=n)
    sets={"cc":(a,a),"kc":(b,a),"ck":(a,b),"kk":(b,b)}
    records=[]
    for state,target in pairs:
        family,block=assign[p,state,target]
        ds={m:[data[p,l,m,s,state,target] for s in seeds] for m in (a,b)}
        pred={m:rows_+[majority(rows_,slots)] for m,rows_ in ds.items()}
        for i,s in enumerate((*seeds,"vote")):
            r=dict(**common,seed=s,family=family,state=state,target=target,template=block)
            for name,(tm,gm) in sets.items():
                result=score(pred[tm][i],pred[gm][i],target,slots)
                for k,v in result.items():
                    r[name if k=="passed" else name+"_"+k]=v
            r["change"]=r["kk"]-r["cc"]
            r["selector"]=((r["kc"]-r["cc"])+(r["kk"]-r["ck"]))/2
            r["gate"]=((r["ck"]-r["cc"])+(r["kk"]-r["kc"]))/2
            assert r["change"]==r["selector"]+r["gate"]
            records.append(r)
    subs=[r for r in records if r["seed"]!="vote"]
    assert len(subs)==160
    diffs={}
    for col in ("seed","template","family"):
        for k in sorted({v[col] for v in subs}):
            group=[v for v in subs if v[col]==k]
            fields=("cc","kc","ck","kk","change","selector","gate")
            row=dict(**common,group=col,unit=k,denominator=len(group),
                     **{f:sum(v[f] for v in group) for f in fields})
            breakdown.append(row)
            diffs.setdefault(col,[]).append(row["change"])
    totals={key:sum(x[key] for x in subs) for key in ("cc","kc","ck","kk","change","selector","gate")}
    res=dict(**common,**totals)
    for kind,vals in list(diffs.items())+[("matched",[x["change"] for x in subs])]:
        for name,num in zip(("win","tie","loss"),counts(vals)):
            res[kind+"_"+name]=num
    for k in ("cc","kk"):
        res[k+"_all5"]=sum(all(v[k] for v in subs if v["family"]==fam) for fam in set(r["family"] for r in subs))
        cost=dict(**common,arm=k)
        for field in ("","_wrong","_miss","_unauthorized"):
            cost["mean_"+(field[1:] or "pass")]=sum(v[k+field] for v in subs)/5
            cost["vote_"+(field[1:] or "pass")]=sum(v[k+field] for v in records if v["seed"]=="vote")
        voting.append(cost)
    results.append(res)
    detailed.extend(records)
    return res

results=[]
voting=[]
breakdown=[]
detailed=[]
for panel in panels:
    for language in langs:
        for hard in (False,True):
            for n in ((5,) if panel=="reference" else (5,6)):
                r=analyze(panel,language,hard,n)



# Reconstruct the single-method records independently. The extra B evaluation
# in the transfer reversal run agrees for all CE and KD records. One mean
# control requires a different B for the six-request and five-request tests.
prior={(p,r["lang"],r["target_model"],r["status_model"],int(r["seed"])):r for p in panels[:2]
       for r in rows(p+"/derived/seed_results.csv")
       if r["mode"]=="main" and r["target_model"] in variants and r["status_model"] in variants}
orig3={(r["lang"],r["selector"],r["gate"]):r
       for r in rows("validation/expected/summary.csv") if r["guard"]=="0"}
orig2={(r["lang"],r["model"]):r for r in rows("addendum/position_summary.csv")}
checked=Counter()
for r in breakdown:
    if r["group"]!="seed":
        continue
    p,l,h,s=r["panel"],r["lang"],r["training"],r["unit"]
    cc,kk=("CE","KD") if h=="standard" else ("hardCE","hardKD")
    if p in panels[:2] and r["requests"]==5:
        for name,tm,gm in [("cc",cc,cc),("kc",kk,cc),("ck",cc,kk),("kk",kk,kk)]:
            assert r[name]==int(prior[p,l,tm,gm,s]["full"])
            checked["five_request_swaps"]+=1
stability=[]
shifts=[]
for r in results:
    p,l,h,n=(r[k] for k in ("panel","lang","training","requests"))
    common=dict(panel=p,lang=l,training=h,requests=n)
    models=("CE","KD","mean","shuffle") if h=="standard" else ("hardCE","hardKD","hardMean","hardShuffle")
    slots=("a","b") if n==5 else ("a","b","rev")
    if p=="third":
        for name,tm,gm in [("cc",0,0),("kc",1,0),("ck",0,1),("kk",1,1)]:
            k=(l,models[tm],models[gm])
            if k in orig3:
                assert r[name]==round(float(orig3[k]["strict" if n==6 else "full"])*5)
                checked["third_own_and_swapped"]+=1
    successes={}
    for i,m in enumerate(models):
        by_pair={}
        for st,t in pairs:
            bits=[]
            for s in seeds:
                z=data[p,l,m,s,st,t].copy()
                if n==6 and p=="transfer":
                    z["b"]=z["b_pair"]
                bit=score(z,z,t,slots)["passed"]
                if n==6 and p=="transfer":
                    assert bit==int(pos[z["method"],l,z["family"]]["strict"])
                    checked["transfer_strict_records"]+=1
                bits.append(bit)
            by_pair[st,t]=bits
        successes[m]=by_pair
        if p in panels[:2] and n==5:
            for j,s in enumerate(seeds):
                assert sum(bits[j] for bits in by_pair.values())==int(prior[p,l,m,m,s]["full"])
                checked["own_five_request_seed_totals"]+=1
        hist=Counter(sum(v) for v in by_pair.values())
        passes=sum(k*hist[k] for k in range(6))
        disc=sum(k*(5-k)*hist[k] for k in range(6))
        assert disc==sum(a!=b for v in by_pair.values() for a,b in combinations(v,2))
        assert sum(hist.values())==32
        if p=="third":
            assert passes==round(5*float(orig3[l,m,m]["full" if n==5 else "strict"]))
        if n==6 and p=="transfer":
            assert passes==round(5*float(orig2[l,m]["strict"]))
        if i<2:
            key=("cc","kk")[i]
            assert r[key]==passes and r[key+"_all5"]==hist[5]
        stability.append(dict(**common,model=m,passes=passes,**{"k"+str(k):hist[k] for k in range(6)},
                              discordant=disc,discordant_denominator=320))
        stem=("CE","KD","mean","shuffle")[i]
        r[stem+"_discordant"]=disc
        r[stem+"_never"]=hist[0]
    for st,t in pairs:
        cc,kk=[sum(successes[m][st,t]) for m in models[:2]]
        fam,bl=assign[p,st,t]
        shifts.append(dict(**common,state=st,target=t,family=fam,template=bl,cc=cc,kk=kk,
                           discordant_cc=cc*(5-cc),discordant_kk=kk*(5-kk)))
    print(p,l,h,n,*[r[k+"_discordant"] for k in ["CE","KD","mean","shuffle"]])
def disagreement(dat, arm):
    grouped=defaultdict(list)
    for d in dat:
        grouped[d["family"]].append(d[arm])
    return sum(a!=b for v in grouped.values() for a,b in combinations(v,2))

omissions=[]
for r in results:
    common={k:r[k] for k in ("panel","lang","training","requests")}
    subset=[d for d in detailed if d["seed"]!="vote" and all(d[k]==v for k,v in common.items())]
    assert len(subset)==160
    assert disagreement(subset,"cc")==r["CE_discordant"]
    assert disagreement(subset,"kk")==r["KD_discordant"]
    for col in ("seed","template","state"):
        for item in sorted({d[col] for d in subset}):
            keep=[d for d in subset if d[col]!=item]
            size=4 if col=="seed" else 5
            denom=len(keep)*(size-1)//2
            ce,kd=disagreement(keep,"cc"),disagreement(keep,"kk")
            omissions.append(dict(**common,omit=col,unit=item,discordant_ce=ce,discordant_kd=kd,
                                   delta=kd-ce,denominator=denom))
print("Agreement checks",dict(checked))
args.out.mkdir(parents=True,exist_ok=False)
write("omissions",omissions)
write("swaps",results)
write("seed_stability",stability)
write("family_stability",shifts)
write("vote",voting)
write("groups",breakdown)
write("decisions",detailed)
write("inputs",[dict(path=rel,sha256=digest) for rel,digest in sorted(used.items())])
