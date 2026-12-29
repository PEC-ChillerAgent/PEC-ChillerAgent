"""Check the two TG rows in Table 3 with Python 3.9+ and no external packages.

Without arguments, replay the printed m3/h rates and derived temperature
differences. With --source-html PATH, independently parse a locally saved
copy of the public slide page listed in Source_26.json. No network calls.
The script does not distribute either source document.
"""
import argparse
import html
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
import re


# Inputs are the two converted rates and two temperature differences.
# Expected outputs come from the printed TG1/TG2 entries in Table 3.
TABLE = (
    ("TG1", "466.80", "538.98", "3.25", "3.53", "441.70", "1755.42", "2201.48"),
    ("TG2", "458.40", "559.20", "4.95", "4.77", "455.13", "2625.53", "3086.41"),
)


def extract(source_html):
    """Read the 2008 inspection panel only. The upper panel is rated data."""
    text = html.unescape(source_html)
    text = re.sub(r"\s+", "", re.sub("<[^>]*>", "", text))
    heads = list(re.finditer(r"2008年6月10日[～~]6月11日", text))
    if not heads:
        raise ValueError("No 2008 inspection date. Check the saved source format.")
    fields = (
        r"冰水流量LPM", r"冰水入口溫度[℃°C]+", r"冰水出口溫度[℃°C]+",
        r"冷卻水流量LPM", r"冷卻水入口溫度[℃°C]+", r"冷卻水出口溫度[℃°C]+",
        r"耗電量kW",
    )
    for head in heads:
        piece = text[head.end():head.end()+1300].split("能量平衡比值")[0]
        if "CH-1CH-2" not in piece:
            continue
        values = []
        for j, field in enumerate(fields):
            if j in (0, 3):
                pair = r"(\d,\d{3})(\d,\d{3})"
            elif j == 6:
                pair = r"(\d{3}\.\d{1,2}?)(\d{3}\.\d{2})"
            else:
                pair = r"(\d{2}\.\d{2})(\d{2}\.\d{2})"
            match = re.search(field + pair, piece)
            if not match:
                break
            values.append(tuple(D(x.replace(",", "")) for x in match.groups()))
        if len(values) == len(fields):
            return list(zip(*values))
    raise ValueError("The slide layout changed. Locate handout p. 19, lower panel.")


def calculate(data=None):
    out = []
    for i, (tag, *items) in enumerate(TABLE):
        ve, vc, de, dc, power, expected_q, expected_h = map(D, items)
        if data is not None:
            fe, te1, te2, fc, tc1, tc2, p = data[i]
            record = (fe*D("0.06"), fc*D("0.06"), te1-te2, tc2-tc1, p)
            if record != (ve, vc, de, dc, power):
                raise ValueError(tag + " source mismatch. Check readings, units and signs.")
        ratio = D("995.586") * D("4.184")
        q = ratio*ve*de / D(3600)
        h = ratio*vc*dc / D(3600)
        rounded = tuple(x.quantize(D("0.01"), rounding=ROUND_HALF_UP) for x in (q, h))
        if rounded != (expected_q, expected_h):
            raise ValueError(tag + " calculated rate differs from Table 3.")
        out.append((tag, *rounded, power))
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-html", type=Path)
    args = parser.parse_args()
    measured = extract(args.source_html.read_text(encoding="utf-8")) if args.source_html else None
    print("Input =", "saved public handout" if measured else "derived values only")
    for tag, q, h, p in calculate(measured):
        print(f"{tag} Q={q} kW, H={h} kW, compressor={p} kW")
    print("Table 3 matches. Whole-unit COP and heat balance withheld.")
