#!/usr/bin/env python3
"""Option C backtest: does a longer draft-slot horizon or a wider neighborhood forecast skaters better?
Leave-one-out over every skater season in the cohort (2008-2019 classes), scored the way the site scores:
score = w x pick-band prior + (1 - w) x mean peak of the K nearest, pick weight 2w in the distance.
    python3 research/hage/backtest.py   -> research/hage/out/backtest.json"""
import json, math, statistics, sys, itertools
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "pipeline"))
import build_prospects as bp
pools = bp.nhl_pools(); tabs = bp.load_league_tables(); cohort = [r for r in bp.load_cohort(pools, tabs) if r["group"] in ("F", "D")]
for r in cohort: r["pk"] = r["peak"] or 0.0; r["n"] = int(r["season"][:4]) - r["year"]; r["lp"] = math.log(r["pick"])
# pick-band prior, one row per player
band = {}
for g in ("F", "D"):
    for lo, hi in bp.BANDS:
        seen = {r["pid"]: r["pk"] for r in cohort if r["group"] == g and lo <= r["pick"] <= hi}
        band[(g, lo)] = (sum(seen.values()), len(seen))
def prior(r):
    lo = next(b[0] for b in bp.BANDS if b[0] <= r["pick"] <= b[1]); s, n = band[(r["group"], lo)]
    return (s - r["pk"]) / (n - 1)
groups = {}
for r in cohort: groups.setdefault((r["group"], r["age"]), []).append(r)
stats = {k: (statistics.pstdev([r["feature"] for r in v]) or 1.0, statistics.pstdev([r["lp"] for r in v]) or 1.0) for k, v in groups.items() if len(v) >= 20}
def weight(n, horizon, floor=0.0): return max(floor, 0.5 * max(0.0, 1 - max(0, n) / horizon))
def run(horizon, K, floor=0.0):
    res = []
    for key, rows in groups.items():
        if key not in stats: continue
        sf, sp = stats[key]
        for r in rows:
            if r["n"] < 0 or r["n"] > 4: continue
            w = weight(r["n"], horizon, floor)
            nb = sorted((x for x in rows if x["pid"] != r["pid"]), key=lambda x: abs(x["feature"] - r["feature"]) / sf + 2 * w * abs(x["lp"] - r["lp"]) / sp)[:K]
            knn = sum(x["pk"] for x in nb) / len(nb)
            res.append((r["n"], r["group"], w * prior(r) + (1 - w) * knn, r["pk"]))
    return res
def score(res, f=lambda x: True):
    s = [(p, a) for n, g, p, a in res if f((n, g))]
    mp, ma = statistics.mean(p for p, a in s), statistics.mean(a for p, a in s)
    r = sum((p - mp) * (a - ma) for p, a in s) / math.sqrt(sum((p - mp) ** 2 for p, a in s) * sum((a - ma) ** 2 for p, a in s))
    return {"n": len(s), "rmse": round(math.sqrt(statistics.mean((p - a) ** 2 for p, a in s)), 2), "r": round(r, 3)}
out = []
for horizon, K, floor in [(2, 50, 0), (2, 75, 0), (2, 100, 0), (3, 50, 0), (4, 50, 0), (5, 50, 0), (4, 75, 0), (5, 75, 0), (2, 50, .125), (2, 50, .25), (3, 50, .125), (4, 50, .125), (2, 75, .125), (2, 75, .25), (2, 50, .375)]:
    res = run(horizon, K, floor)
    row = {"horizon": horizon, "k": K, "floor": floor, "all": score(res), **{f"draft+{n}": score(res, lambda x, n=n: x[0] == n) for n in range(5)}, "F": score(res, lambda x: x[1] == "F"), "D": score(res, lambda x: x[1] == "D")}
    out.append(row); print(horizon, K, floor, "all", row["all"]["rmse"], row["all"]["r"], "|", " ".join(f"+{n}:{row[f'draft+{n}']['rmse']}/{row[f'draft+{n}']['r']}" for n in range(5)), "| F", row["F"]["rmse"], "D", row["D"]["rmse"], flush=True)
(ROOT / "research" / "hage" / "out" / "backtest.json").write_text(json.dumps(out, indent=1))
