"""Recompute a conditional water-side check from a locally transcribed Table 4-6.

See README.md for source, column mapping and limitations. Standard library only.
No network requests. The output contains pooled and flow-group statistics only.
"""
from decimal import Decimal as D
import argparse
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean, median

COLUMNS = "chw_supply_C,chw_return_C,chw_Lmin,cw_leave_C,cw_enter_C,cw_Lmin,source_Q_RT,source_input_kW,source_COP"
EXPECTED = "d5228184374b88d77a841c5a39593cf9cb327a375765c6eb5278b253d437750c"
K = D('995.586') * D('4.184') / D('60000')  # kg/m3, kJ/(kg K), L/min
RT_KW = D('3.51685284')


def read_table(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        return validate_stream(f)


def validate_stream(f):
    reader = csv.reader(f)
    if next(reader, []) != COLUMNS.split(","):
        raise ValueError("The CSV header must be " + COLUMNS)
    rows = [[D(x.strip()) for x in row] for row in reader if row]
    if len(rows) != 10 or any(len(row) != 9 for row in rows):
        raise ValueError("Expected 10 observations with 9 fields each.")
    if any(not x.is_finite() or x <= 0 for row in rows for x in row):
        raise ValueError("Check all fields against the printed observations.")
    payload = "\n".join(",".join(format(x.normalize(), "f") for x in r) for r in rows)
    if hashlib.sha256(payload.encode("ascii")).hexdigest() != EXPECTED:
        raise ValueError("The values or order differ from our transcription. Recheck Table 4-6.")
    return rows


def evaluate(row):
    supply, ret, evap, out, inlet, cond, rt, power, listed_cop = row
    q = K * evap * (ret - supply)
    h = K * cond * (out - inlet)
    if min(q, h) <= 0:
        raise ValueError("Nonpositive duty. Check temperature directions.")
    # Conditional diagnostic only. The source omits per-observation times
    # and the circuit-level electrical boundary.
    cop = q / power
    b = h - q - power
    # Optional sensitivity: vary EACH temperature by at most 0.05 C,
    # flow by 0.5 L/min and input by 0.05 kW in the direction reducing B.
    # This is an analyst-defined stress test, not calibration uncertainty.
    b_min = K * ((cond - D('0.5')) * (out - inlet - D('0.10'))
                 - (evap + D('0.5')) * (ret - supply + D('0.10'))) - power - D('0.05')
    return {
        "Q_kW": q,
        "H_kW": h,
        "conditional_Q_over_P": cop,
        "conditional_H_minus_Q_minus_P_kW": b,
        "conditional_residual_over_H_percent": 100 * b / h,
        "Q_absolute_pct_difference": 100 * abs(q / (rt * RT_KW) - 1),
        "conditional_COP_absolute_pct_difference": 100 * abs(cop / listed_cop - 1),
        "source_arithmetic_COP_absolute_pct_difference": 100 * abs(rt * RT_KW / power / listed_cop - 1),
        "conditional_residual_min_stress_kW": b_min,
    }


def summarize(values):
    out = {"n": len(values)}
    for key in values[0]:
        vals = [v[key] for v in values]
        out[key] = {f.__name__: float(round(f(vals), 6)) for f in (mean, median, min, max)}
    out["positive_conditional_residuals"] = sum(v["conditional_H_minus_Q_minus_P_kW"] > 0 for v in values)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", type=Path, help="Local CSV transcription of Table 4-6")
    parser.add_argument("--out", type=Path, help="Optional JSON destination")
    args = parser.parse_args()
    if args.out and args.table.resolve() == args.out.resolve():
        parser.error("Choose a separate output file.")
    values = [evaluate(r) for r in read_table(args.table)]
    out = {"all": summarize(values), "before_flow_adjustment": summarize(values[:5]),
           "after_flow_adjustment": summarize(values[5:])}
    text = json.dumps(out, indent=2, allow_nan=False) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
