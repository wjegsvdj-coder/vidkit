#!/usr/bin/env python3
"""Channel experiments with real statistics — no vibes.

  two_prop  : A/B on view-through or CTR proportions
  plan      : sample size you still need before believing a difference
  lift      : how many views a change must add to be worth keeping
"""
import argparse
import math
import sys


def _z(p):
    # inverse normal (Acklam) — enough precision for QA decisions
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
         1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
         6.680131188771972e+01, -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
         -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00,
         3.754408661907416e+00]
    pl, ph = 0.02425, 1 - 0.02425
    if p < pl:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p > ph:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q = p - 0.5
    r = q * q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)


def two_prop(x1, n1, x2, n2, alpha=0.05):
    p1, p2 = x1 / n1, x2 / n2
    p = (x1 + x2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    if se == 0:
        return {"error": "no variance"}
    z = (p2 - p1) / se
    # two-sided p from z
    pval = 2 * (1 - 0.5 * (1 + math.erf(abs(z) / math.sqrt(2))))
    se_diff = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    zc = _z(1 - alpha / 2)
    diff = p2 - p1
    return {
        "rate_a": round(p1, 4), "rate_b": round(p2, 4),
        "absolute_lift": round(diff, 4),
        "relative_lift_pct": round(100 * diff / p1, 1) if p1 else None,
        "z": round(z, 2), "p_value": round(pval, 4),
        "ci95": [round(diff - zc * se_diff, 4), round(diff + zc * se_diff, 4)],
        "significant": pval < alpha,
        "verdict": "believe it" if pval < alpha else "not enough evidence — keep testing",
    }


def plan(baseline, mde, alpha=0.05, power=0.8):
    """Sample size per arm for a proportion test."""
    zc, zp = _z(1 - alpha / 2), _z(power)
    p1 = baseline
    p2 = baseline + mde
    pbar = (p1 + p2) / 2
    n = ((zc * math.sqrt(2 * pbar * (1 - pbar)) + zp * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2) / (mde ** 2)
    return {"baseline": baseline, "target": round(p2, 3), "per_arm": int(math.ceil(n)),
            "total": int(math.ceil(n)) * 2}


def lift(views, rpm, minutes, cost=0.0):
    """Is the extra work worth it? minutes = watch minutes per 1000 views."""
    per_1000 = (minutes / 1000) * rpm
    return {"extra_views_needed": None, "revenue_per_1000_views": round(per_1000, 2),
            "note": "compare against the cost of the change"}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("two_prop")
    t.add_argument("--a", nargs=2, type=float, required=True, metavar=("X", "N"))
    t.add_argument("--b", nargs=2, type=float, required=True, metavar=("X", "N"))
    p = sub.add_parser("plan")
    p.add_argument("--baseline", type=float, default=0.04)
    p.add_argument("--mde", type=float, default=0.01)
    a = ap.parse_args()
    if a.cmd == "two_prop":
        r = two_prop(a.a[0], a.a[1], a.b[0], a.b[1])
    else:
        r = plan(a.baseline, a.mde)
    for k, v in r.items():
        print(f"{k:22} {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
