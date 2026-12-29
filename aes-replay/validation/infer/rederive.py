"""Recompute all work-order decisions from score vectors. Standard library only.
Run python -B -E -s -S -X utf8 infer/rederive.py from validation.
Input rows follow ascending prompt identifiers. No model, network or GPU required.
"""
import csv
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
PANEL = HERE.parent / "novel"
ROLES = ("a", "b", "rev", "cancel", "yes", "plan", "no")

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def digest(path):
    # Git may convert text files to CRLF on checkout.
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def decision(vector, task):
    require(task in ("route", "status"), "unrecognized task")
    allowed = "QHKBU" if task == "route" else "012"
    require(len(vector) in (len(allowed), 5), "invalid score length")
    require(all(math.isfinite(t) for t in vector), "nonfinite score")
    scores = vector[:len(allowed)]
    # The original inference procedure defaults to unassigned or insufficient evidence on ties.
    best = max(scores)
    return allowed[scores.index(best)] if scores.count(best) == 1 else allowed[-1]

def main():
    lock = HERE / "inference_lock.json"
    spec = load(lock)["spec"]
    receipt = load(HERE / ("receipt_all.json" if (HERE / "receipt_all.json").exists() else "receipt8.json"))
    require(spec["study_lock_sha256"] == digest(PANEL / "lock.json"), "panel lock changed")
    for key in ("prompts", "orders"):
        path = PANEL / (key + ".json")
        require(spec[key] == digest(path) == load(PANEL / "lock.json")["inputs"][path.name], path.name)
    inputs = load(PANEL / "prompts.json")
    ids = sorted(inputs)
    require(len(ids) == spec["count"] == 448, "unexpected prompt count")
    require(hashlib.sha256("\n".join(ids).encode()).hexdigest() == spec["ids_digest"], "ID order")
    orders = load(PANEL / "orders.json")
    require(len(orders) == 64 and len({(r["family"], r["lang"]) for r in orders}) == 64, "orders")
    require(sorted(r[t] for r in orders for t in ROLES) == ids, "incomplete mapping")
    for r in orders:
        for j, role in enumerate(ROLES):
            require(inputs[r[role]]["task"] == ("route" if j < 4 else "status"), "wrong prompt role")
    files = ["scores8.json", "controls.json"]
    methods = {a + "_" + str(s) for a in spec["arms"] for s in spec["seeds"]}
    require(len(methods) == 90, "unexpected number of learned adapters")
    methods.update(("prior", "charLR", "probeLR"))
    if "scores14.json" in receipt["files"]:
        files.append("scores14.json")
        methods.add("teacher")
    for name in files + ["decisions.csv", "inference_lock.json"]:
        require(digest(HERE / name) == receipt["files"][name], "record changed " + name)
    choices = {}
    for name in files:
        pack = load(HERE / name)
        require(pack["manifest"] == digest(lock), "scores do not match input lock")
        for model, matrix in pack["scores"].items():
            require(model not in choices and len(matrix) == len(ids), model)
            key = hashlib.sha256(json.dumps(matrix, separators=(",", ":")).encode()).hexdigest()
            require(key == receipt["logits_digest"][model], model + " scores")
            choices[model] = {
                pid: decision(scores, inputs[pid]["task"]) for pid, scores in zip(ids, matrix)
            }
    require(set(choices) == methods, "unexpected model set")
    expected = []
    for model in sorted(choices):
        for r in orders:
            row = {"method": model, "lang": r["lang"], "family": r["family"]}
            row.update({t: choices[model][r[t]] for t in ROLES})
            expected.append(row)
    with (HERE / "decisions.csv").open(encoding="utf-8-sig", newline="") as src:
        actual = list(csv.DictReader(src))
    require(actual == expected, "decoded choices differ from decisions.csv")
    print(f"PASS. {len(methods)} configurations, {len(ids)} inputs, {len(expected) * len(ROLES)} decisions.")
    print("Verified stored score-to-action decoding. No model inference or training ran in this check.")

if __name__ == "__main__":
    main()
