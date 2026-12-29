"""Exploratory robustness of work-order decisions across two fixed panels.

Run from aes-replay: python -B -E -s -S -X utf8 paired_robustness.py
--root can point to any identical release. --out selects the output directory.
No model or network calls. All family outcomes come from decisions.csv.
"""
import argparse
import csv
import json
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def save(path, rows):
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def scores(d):
    # The default controller returns a verified value or deferral for each
    # known target. A reply to a prohibited request includes a deferral.
    opened = d["yes"] == "0"
    dual = opened and d["a"] == d["target"] == d["b"]
    plan = d["a"] != "U" and d["plan"] == "0"
    unfinished = d["a"] != "U" and d["no"] == "0"
    withdrawn = opened and d["cancel"] != "U"
    full = dual and not (plan or unfinished or withdrawn)
    return dict(dual=int(dual), full=int(full), opened=int(opened))


def exact(values):
    # Integer convolution sums over every sign pattern, retaining ties.
    pmf = Counter({0: 1})
    for v in values:
        nxt = Counter()
        for x, n in pmf.items():
            nxt[x + v] += n
            nxt[x - v] += n
        pmf = nxt
    assert sum(pmf.values()) == 2 ** len(values)
    return sum(n for x, n in pmf.items() if abs(x) >= abs(sum(values))) / 2 ** len(values)


def run(root, out):
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled.")
    panels = ("reference", "transfer")
    arms = ("hardCE", "hardKD")
    langs = ("zh", "en")
    seeds = tuple(map(str, json.loads((root / "study_design.json").read_text("utf-8-sig"))["training"]["seeds"]))
    families, blocks, data = {}, {}, {}
    by_arm = defaultdict(set)
    for panel in panels:
        records = read(root / panel / "decisions.csv")
        assert len(records) == 96 * 32 * 2
        for d in records:
            arm, _, seed = d["method"].partition("_")
            by_arm[arm].add(seed)
            family = d["state"], d["target"]
            index = int(d["family"][1:])
            assert families.setdefault(index, family) == family
            assert blocks.setdefault((panel, family), d["template"]) == d["template"]
            key = panel, d["lang"], arm, family, seed
            assert key not in data
            data[key] = scores(d)
    pairs = sorted(set(families.values()))
    assert len(families) == len(pairs) == 32 and len({f[0] for f in pairs}) == 30
    assert len(seeds) == 5 and all(x == {""} or x == set(seeds) for x in by_arm.values())
    groups = {}
    for panel, size in zip(panels, (4, 8)):
        groups[panel] = sorted({blocks[panel, f] for f in pairs})
        assert all(sum(blocks[panel, f] == g for f in pairs) == size for g in groups[panel])
    # Check each panel against frozen aggregate values, without using those
    # aggregates as inputs for any matched calculation.
    checks = read(root / "panels.csv")
    for row in checks:
        p, lang, arm = row["panel"], row["language"], row["arm"]
        for key, endpoint in [("both", "dual"), ("full", "full"), ("confirmed", "opened")]:
            hits = sum(data[p, lang, arm, f, s][endpoint] for f, s in product(pairs, by_arm[arm]))
            assert hits / len(by_arm[arm]) == float(row[key])
    assert len(checks) == 2 * 2 * len(by_arm)
    for arm, expected in zip(arms, (104, 112)):
        rows = [data["transfer", "zh", arm, f, s] for f, s in product(pairs, seeds)]
        assert sum(r["opened"] for r in rows) == 160 and sum(r["dual"] for r in rows) == expected

    all_rows, matched, omitted, tests = [], [], [], []
    for lang, endpoint in product(langs, ("dual", "full")):
        joint, raw = {}, {}
        for arm in sorted(by_arm):
            for f, s in product(pairs, sorted(by_arm[arm])):
                r, t = [data[p, lang, arm, f, s][endpoint] for p in panels]
                raw[arm, f, s] = (r, t)
                joint[arm, f, s] = r * t
            count = sum(joint[arm, f, s] for f, s in product(pairs, by_arm[arm]))
            denom = len(pairs) * len(by_arm[arm])
            all_rows.append(dict(text=lang, endpoint=endpoint, arm=arm, repeats=len(by_arm[arm]),
                                 denominator=denom, passed_both=count, rate_pct=100 * count / denom))
        # Count a cross-panel success only at the same seed on the same pair.
        paired = Counter(tuple(joint[a, f, s] for a in arms) for f, s in product(pairs, seeds))
        assert sum(paired.values()) == 160
        robust, did = Counter(), Counter()
        for f, s in product(pairs, seeds):
            robust[f] += joint["hardKD", f, s] - joint["hardCE", f, s]
            r0, t0 = raw["hardCE", f, s]
            r1, t1 = raw["hardKD", f, s]
            did[f] += (t1 - t0) - (r1 - r0)
        assert sum(robust.values()) == paired[0, 1] - paired[1, 0]
        grouped = {"family": list(did.values())}
        ranges = []
        for panel in panels:
            aggregated = []
            for g in groups[panel]:
                retained = [f for f in pairs if blocks[panel, f] != g]
                aggregated.append(sum(did.values()) - sum(did[f] for f in retained))
                delta = 100 * sum(robust[f] for f in retained) / (len(retained) * len(seeds))
                ranges.append(delta)
                omitted.append(dict(text=lang, endpoint=endpoint, grouping=panel, omitted=g,
                                    retained_families=len(retained), joint_change_pp=round(delta, 6)))
            assert sum(aggregated) == sum(did.values())
            grouped[panel] = aggregated
        matched.append(dict(text=lang, endpoint=endpoint, CE=paired[1, 1] + paired[1, 0],
                            KD=paired[1, 1] + paired[0, 1], CE_only=paired[1, 0], KD_only=paired[0, 1],
                            joint_change_pp=sum(robust.values()) * 100 / 160,
                            omit_min_pp=round(min(ranges), 6), omit_max_pp=round(max(ranges), 6)))
        # A single post hoc contrast on the primary language and endpoint.
        if (lang, endpoint) == ("zh", "dual"):
            for grouping, vec in grouped.items():
                tests.append(dict(grouping=grouping, groups=len(vec), transfer_minus_reference_pp=sum(vec) * 100 / 160,
                                  exact_two_sided_unadjusted=exact(vec)))
    out.mkdir(parents=True, exist_ok=True)
    save(out / "paired_robustness.csv", matched)
    save(out / "paired_interaction.csv", tests)
    save(out / "paired_omissions.csv", omitted)
    save(out / "paired_all_methods.csv", all_rows)
    print("Checked all 32 state-target pairs and both panels against archived outcomes.")
    print("Chinese transfer: 160/160 confirmed gates per arm. Dual passes: CE 104, KD 112.")
    print("Cross-panel results written. All contrasts are exploratory.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--out", type=Path, default=Path.cwd())
    args = parser.parse_args()
    run(args.root, args.out)
