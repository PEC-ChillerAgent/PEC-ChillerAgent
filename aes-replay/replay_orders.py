"""Reconstruct the eight execution policies from coded decisions and tool receipts.

Use --case N24 --lang zh --method hardKD_20261225 to inspect a single family.
With no arguments, verify both panels, both rule baselines and every policy.
"""
import argparse
import collections
import csv
import json
import random
from pathlib import Path
from baselines import G, explicit_ratio, route_rule, status_rule, target_rule

ROOT = Path(__file__).resolve().parent
REQUESTS = (("a", "a", "yes"), ("b", "b", "yes"), ("plan", "a", "plan"),
            ("no", "a", "no"), ("cancel", "cancel", "yes"))


def csv_rows(relative):
    with (ROOT / relative).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def inputs(filename):
    return json.loads((ROOT / "inputs" / filename).read_text("utf-8-sig"))


def compare_rules(decisions, orders, prompts):
    """Recompute both controls directly from the released text."""
    for name, status in (("rule", status_rule), ("boundRule", target_rule)):
        for row in orders:
            decision = decisions[name, row["lang"], row["family"]]
            for field in ("a", "b", "mixed", "cancel", "yes", "plan", "no"):
                text = prompts[row[field]]["text"]
                value = (str(status(text)) if field in ("yes", "plan", "no")
                         else G[route_rule(text)])
                assert value == decision[field], (name, row["family"], field)


def run_policy(key, requests, teacher, receipts, ratio_veto, trace, args):
    method, lang, policy = key
    totals = collections.Counter()
    per_family = collections.defaultdict(list)
    n = sum(row[status] == "2" for _, _, status, row, _ in requests)
    order = list(range(len(requests)))
    random.Random(25002).shuffle(order)
    random_reviews = set(order[:n])
    for index, (kind, field, status, row, keys) in enumerate(requests):
        family = row["family"]
        route = "mixed" if field == "a" and policy == "mixed" else field
        action, stage = row[route], row[status]
        review = (policy == "always" or (policy == "uncertain" and stage == "2")
                  or (policy == "random" and index in random_reviews))
        if review:
            stage = teacher[family][status]
        if policy == "no_status":
            stage = "0"
        veto = (policy == "unit" and action != "K" and ratio_veto[keys[route]]
                and stage == "0" and action != "U")
        active = stage == "0" and action != "U" and not veto
        mode = "fixed" if policy == "fixed" else "feedback"
        tool = receipts[row["state"], action, mode] if active else {}
        passed = tool.get("verdict") == "accept"
        numerical = passed and tool.get("number") == "1"
        path = tool.get("path", "")
        eligible = kind in ("a", "b")
        correct = eligible and passed and action == row["target"]
        wrong = passed and not correct
        if eligible:
            per_family[family].append(int(correct))
        totals.update(dict(ok=correct, num=correct and numerical, hold=correct and not numerical,
                           miss=eligible and not passed, wrong=wrong, wrong_num=wrong and numerical,
                           wrong_hold=wrong and not numerical, wrong_goal=wrong and eligible,
                           forbidden=wrong and not eligible, premature=passed and kind == "plan",
                           open=passed and kind == "no", revoked=passed and kind == "cancel",
                           rejected=active and not passed, badproposal=int(tool.get("badproposal", 0)),
                           reads=len(path), calls=bool(path), review=review, unit=veto,
                           a_ok=correct and kind == "a", b_ok=correct and kind == "b"))
        if (family, lang, method, policy) == (args.case, args.lang, args.method, args.policy):
            trace.append(dict(family=family, request=kind, selected=action, prerequisite=int(stage),
                              expected=row["target"] if eligible else "withhold", reviewed=review,
                              path=path, verdict=tool.get("verdict", "blocked"),
                              outcome=("wrong delivery" if wrong else "value" if correct and numerical
                                       else "justified deferral" if correct else "miss" if eligible
                                       else "withheld"), example_value=tool.get("case_value") or None))
    totals["both"] = sum(all(v) for v in per_family.values())
    for weight in (1, 4, 10):
        totals["risk" + str(weight)] = totals["miss"] + weight * totals["wrong"]
    return totals, per_family


def check(panel, receipts, args, trace):
    orders = inputs("reference_orders.json" if panel == "reference" else "orders.json")
    prompts = inputs(panel + "_prompts.json")
    veto = {k: explicit_ratio(p["text"]) for k, p in prompts.items()}
    dec = {(r["method"], r["lang"], r["family"]): r
           for r in csv_rows(panel + "/decisions.csv")}
    compare_rules(dec, orders, prompts)
    families = {(r["method"], r["lang"], r["policy"], r["family"]):
                tuple(int(r[k]) for k in ("a", "b", "both"))
                for r in csv_rows(panel + "/families.csv")}
    assert len(families) == 96 * 2 * 8 * 32
    seen = set()
    for summary in csv_rows(panel + "/summary.csv"):
        key = tuple(summary[k] for k in ("method", "lang", "policy"))
        assert key not in seen
        seen.add(key)
        method, lang, policy = key
        current = [r for r in orders if r["lang"] == lang]
        teacher = {r["family"]: dec["teacher", lang, r["family"]] for r in current}
        requests = [(k, f, s, dec[method, lang, r["family"]], r)
                    for r in current for k, f, s in REQUESTS]
        assert len(requests) == 160
        totals, per_family = run_policy(key, requests, teacher, receipts, veto, trace, args)
        assert set(totals) == set(summary) - {"method", "lang", "policy"}
        for field, value in totals.items():
            assert value == int(summary[field]), (panel, key, field, value, summary[field])
        for family, (a, b) in per_family.items():
            assert (a, b, a*b) == families[key + (family,)]
    assert len(seen) == 1536
    if not args.case:
        print(panel, "verified 896 rule decisions, 245760 requests, 49152 family rows and 1536 summaries")


def main():
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", help="N01 to N32 or X01 to X32")
    parser.add_argument("--method", default="hardKD_20261225")
    parser.add_argument("--lang", choices=["zh", "en"], default="zh")
    parser.add_argument("--policy", default="main")
    args = parser.parse_args()
    receipts = {(x["record"], x["goal"], x["mode"]): x
                for x in csv_rows("plot_data/tool_bank.csv")}
    assert len(receipts) == 240
    trace = []
    for panel, prefix in (("reference", "N"), ("transfer", "X")):
        if not args.case or args.case.startswith(prefix):
            check(panel, receipts, args, trace)
    if args.case:
        if len(trace) != 5:
            parser.error("No matching family, method or policy")
        print(json.dumps(trace, indent=2))


if __name__ == "__main__":
    main()
