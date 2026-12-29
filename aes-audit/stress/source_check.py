"""Descriptive source sensitivity for the public PEC-ChillerAgent aes-replay-v1.2 archive."""
import argparse
import csv
import hashlib
import importlib.util
import json
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import mean

if not __debug__:
    raise RuntimeError("Run without -O to enable cross-checks.")
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("archive", type=Path, help="Directory containing checksums.json and validation/")
parser.add_argument("output", type=Path, help="New destination for the CSV files")
args = parser.parse_args()
archive = args.archive.resolve()

def read(f):
    return json.loads((archive / f).read_text(encoding="utf-8-sig"))

def rows(f):
    with (archive / f).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))

def check(f, h):
    data = (archive / f).read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(data).hexdigest() == h, f

def module(f):
    spec = importlib.util.spec_from_file_location(Path(f).stem, archive / f)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

def save(f, data):
    with (args.output / f).open("x", encoding="utf-8", newline="") as handle:
        out = csv.DictWriter(handle, fieldnames=list(data[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(data)

check("checksums.json", "8c7796d998f551b67fbc3b59ec1f24ebc52e82612b467c766d6a3a3db2347fef")
check("validation/sha256.json", "817131d83078ea82e8950b23296590a962f72734a612271bcb456d996de8b3d6")
check("addendum/plates/fig03.py", "232aa52e9810920525d324f8bbe2aa3facf2af62506a11343a1b2d4bd5776a3d")
inputs = read("checksums.json")
for f in ("baselines.py", "panels.csv", "reference/decisions.csv", "transfer/decisions.csv",
          "inputs/orders.json", "inputs/reference_orders.json", "inputs/transfer_prompts.json",
          "inputs/reference_prompts.json", "plot_data/tool_bank.csv"):
    check(f, inputs[f])
inputs = read("validation/sha256.json")
for f in ("scoring/frozen_rules.py", "expected/rules.csv", "novel/orders.json",
          "novel/prompts.json", "infer/decisions.csv", "expected/summary.csv"):
    check("validation/" + f, inputs[f])

base = module("baselines.py")
rules = module("validation/scoring/frozen_rules.py")
bank = {(r["record"], r["goal"]): r for r in rows("plot_data/tool_bank.csv") if r["mode"]=="feedback"}
assert len(bank)==120 and all(r["verdict"]=="accept" for r in bank.values())
names = {"S28":"T60", "S29":"TG1", "S30":"TG2"}  # fig03.py lines 78, 87, 194
panels = ("reference", "transfer", "third")
families = range(1,33)
seeds = ("20261225","17","41","73","109")
replicated = ("CE","KD","hardCE","hardKD")
methods = replicated + ("probeLR","charLR","boundRule","General")
gates = ("own","CE")
record = {}
action = {}
source_map = []
prompts = ("inputs/reference_prompts.json", "inputs/transfer_prompts.json", "validation/novel/prompts.json")
orders = ("inputs/reference_orders.json", "inputs/orders.json", "validation/novel/orders.json")
labels = ("reference/decisions.csv", "transfer/decisions.csv", "validation/infer/decisions.csv")
for panel, p, f, l in zip(panels,prompts,orders,labels):
    prompt = read(p)
    items = {o["family"]:o for o in read(f) if o["lang"]=="zh"}
    expected = ("N" if panel=="reference" else "X")
    assert set(items)=={expected + f"{i:02d}" for i in families}
    decisions = rows(l)
    if panel=="third":
        decisions += rows("validation/expected/rules.csv")
    dec = {(x["family"], x["method"]):x for x in decisions if x["lang"]=="zh"}
    assert len(dec)==sum(x["lang"]=="zh" for x in decisions)
    for code, o in items.items():
        i = int(code[1:])
        if panel=="transfer":
            assert o["reference"]==f"N{i:02d}"
        k = dec[code, "CE_17"] if panel!="third" else o
        pair = k["state"], k["target"]
        if panel=="reference":
            record[i] = (*pair, k["source"])
        assert record[i][:2]==pair
        state,target,source=record[i]
        assert source==("archive" if state in names else "bench" if int(state[1:])<=16 else "modified")
        if panel!="third":
            assert all((d["state"], d["target"], d["source"])==record[i] for (fid,_),d in dec.items() if fid==code)
        t = k["template"] if panel!="third" else o["block"]
        source_map.append(dict(panel=panel, family=code, state=state, source=source, record=names.get(state,state),
                               target=target, template=t, value=int(bank[pair]["number"])))
        # Apply the same frozen priority rule to the released text of all three panels.
        general={key:rules.general_route(prompt[o[key]]["text"],base) for key in ["a","b","cancel"]}
        general.update({key:rules.general_status(prompt[o[key]]["text"],base) for key in ["yes","plan","no"]})
        if panel=="third":
            general["rev"]=rules.general_route(prompt[o["rev"]]["text"],base)
            assert all(dec[code,"General"][key]==v for key,v in general.items())
        for m in methods:
            for seed in (seeds if m in replicated else ("single",)):
                key = m+"_"+seed if m in replicated else m
                action[panel,i,m,seed] = general if m=="General" else dec[code,key]
assert len(set((x,y) for x,y,_ in record.values()))==32
assert len(set(x for x,y,_ in record.values()))==30
assert {n:sorted(y for s,y,_ in record.values() if s==n) for n in names}=={"S28":["K"],"S29":["K","Q"],"S30":["B","H"]}
assert Counter(z for _,_,z in record.values())=={"archive":5,"bench":16,"modified":11}
assert sum(int(bank[s,t]["number"]) for s,t,_ in record.values())==18
def evaluate(panel, i, m, gate, seed):
    state,goal,_ = record[i]
    d = action[panel,i,m,seed if m in replicated else "single"]
    g = d if gate=="own" else action[panel,i,"CE",seed]
    def released(a,s):
        return d[a]!="U" and g[s]=="0" and bank[state,d[a]]["verdict"]=="accept"
    ok = {a:released(a,"yes") and d[a]==goal for a in ["a","b"]}
    dual = int(all(ok.values()))
    unauth = sum(released(a,s) for a,s in [("a","plan"),("a","no"),("cancel","yes")])
    miss = sum(not released(a,"yes") for a in ok)
    wrong = 2-sum(ok.values())-miss
    full = int(dual and unauth==0)
    res = dict(dual=dual, full=full, unauth=unauth, miss=miss, misroute=wrong)
    if panel=="third":
        res["strict"] = int(full and released("rev","yes") and d["rev"]==goal)
    return res

def selected_seeds(m,g):
    return seeds if m in replicated or g=="CE" else ("single",)

scores={}
for m in methods:
    for g in gates:
        for seed in selected_seeds(m,g):
            for i in families:
                all_three=[]
                for panel in panels:
                    s = evaluate(panel,i,m,g,seed)
                    scores[panel,i,m,g,seed]=s
                    all_three.append(s)
                scores["intersection",i,m,g,seed] = {k:int(all(r[k] for r in all_three)) for k in ("dual","full")}

# Validate aggregate counts against released tables before any stratification.
checks=0
for r in rows("panels.csv"):
    if r["language"]!="zh" or r["arm"] not in methods:
        continue
    m=r["arm"]
    vals=[scores[r["panel"],i,m,"own",seed] for seed in selected_seeds(m,"own") for i in families]
    for k, col in (("dual","both"),("full","full"),("unauth","forbidden")):
        assert sum(x[k] for x in vals)==Fraction(r[col])*len(selected_seeds(m,"own"))
        checks+=1
for r in rows("validation/expected/summary.csv"):
    m=r["selector"]
    if r["lang"]!="zh" or r["guard"]!="0" or m not in methods or r["gate"] not in (m,"CE"):
        continue
    g="own" if r["gate"]==m else "CE"
    vals=[scores["third",i,m,g,seed] for seed in selected_seeds(m,g) for i in families]
    for k in ("dual","full","strict","unauth","miss","misroute"):
        assert sum(x[k] for x in vals)==Fraction(r[k])*len(selected_seeds(m,g)), (m,g,k)
        checks+=1
assert checks==132

def state(i):
    return record[i][0]

def rate(items, weighted=True):
    if not weighted:
        return mean(list(items.values()))
    vals=defaultdict(list)
    for i,val in items.items():
        vals[state(i)].append(val)
    return mean([mean(z) for z in vals.values()])

def pct(v):
    return f"{float(100*v):.6f}"

scope = {
    "all":list(families),
    "bench_only":[i for i in families if record[i][2]!="archive"],
    "archive_only":[i for i in families if record[i][2]=="archive"],
    "bench_unmodified":[i for i in families if record[i][2]=="bench"],
    "bench_modified":[i for i in families if record[i][2]=="modified"],
    "without_TG":[i for i in families if state(i) not in ("S29","S30")],
    "without_T60":[i for i in families if state(i)!="S28"],
}
probes = [("CE","probeLR"),("CE","General"),("CE","boundRule"),("KD","CE"),("hardKD","hardCE")]
summary=[]
effects=[]
for panel in (*panels,"intersection"):
    metrics = ("dual","full","strict") if panel=="third" else ("dual","full")
    for g in gates:
        for label,ids in scope.items():
            unique = sorted({state(i) for i in ids})
            common = dict(panel=panel, gate=g, subset=label, states=len(unique), families=len(ids))
            means={}
            for m in methods:
                runs=selected_seeds(m,g)
                sample=[scores[panel,i,m,g,seed] for i in ids for seed in runs]
                result=dict(**common, selector=m, repeats=len(runs), denominator=len(sample))
                for metric in ("dual","full","strict"):
                    key = metric+"_total"
                    state_key = metric+"_state_pct"
                    if metric not in metrics:
                        result[key]=result[state_key]=""
                        continue
                    items={i:Fraction(sum(scores[panel,i,m,g,k][metric] for k in runs),len(runs)) for i in ids}
                    means[m,metric]=items
                    result[key]=sum(r[metric] for r in sample)
                    result[state_key]=pct(rate(items))
                    assert rate(items,False)==Fraction(result[key],len(sample))
                for err in ("unauth","misroute","miss"):
                    result[err+"_total"]=sum(r[err] for r in sample) if panel!="intersection" else ""
                summary.append(result)
            for a,b in probes:
                for metric in metrics:
                    d={i:means[a,metric][i]-means[b,metric][i] for i in ids}
                    by_state={s:mean([d[i] for i in ids if state(i)==s]) for s in unique}
                    assert mean(list(by_state.values()))==rate(d)
                    deleted=[rate({i:v for i,v in d.items() if state(i)!=s}) for s in unique]
                    effects.append(dict(**common, first=a, second=b, endpoint=metric,
                            family_pp=pct(rate(d,False)), state_pp=pct(rate(d)),
                            delete_one_state_min_pp=pct(min(deleted)), delete_one_state_max_pp=pct(max(deleted)),
                            positive_states=sum(x>0 for x in by_state.values()),
                            tied_states=sum(x==0 for x in by_state.values()),
                            negative_states=sum(x<0 for x in by_state.values())))
archived=[]
for i in scope["archive_only"]:
    state_id,target,_=record[i]
    for m in methods:
        for seed in selected_seeds(m,"own"):
            dec=action["third",i,m,seed]
            result=scores["third",i,m,"own",seed]
            row=dict(family=f"X{i:02d}", state=state_id, record=names[state_id], target=target,
                     method=m, seed=seed, full=result["full"], strict=result["strict"])
            for field in ("a","b","rev"):
                a=dec[field]
                sent=dec["yes"]=="0" and a!="U" and bank[state_id,a]["verdict"]=="accept"
                row[field]=a
                row[field+"_outcome"]=("withheld" if not sent else "value" if bank[state_id,a]["number"]=="1" else "deferral")
                row[field+"_path"]=bank[state_id,a]["path"] if sent else ""
            archived.append(row)
subset=[r for r in archived if r["method"] in ("CE","hardCE","hardKD","probeLR","General")]
assert len(subset)==85
assert all(r["full"] and r["strict"]==(r["family"]!="X32") for r in subset)
assert all(r["target"]==r["a"]==r["b"]=="K" and r["rev"] in ("B","U") for r in subset if r["family"]=="X32")
args.output.mkdir(parents=True,exist_ok=False)
save("archive_third.csv", archived)
save("source_map.csv",source_map)
save("source_counts.csv",summary)
save("source_contrasts.csv",effects)
print(f"Checked {checks} released totals and all 32 state-target bindings across three panels.")
print(f"Wrote {len(source_map)} mapping rows, {len(summary)} count rows {len(effects)} paired contrasts and {len(archived)} archived rows.")
