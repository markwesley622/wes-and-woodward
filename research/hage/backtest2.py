#!/usr/bin/env python3
"""What else would raise the forecast's correlation? Same leave-one-out as backtest.py (skaters, draft+0..4,
live rule: draft-slot weight 0.5 / 0.25 / 0.125, K 50), one change at a time.
    python3 research/hage/backtest2.py   -> research/hage/out/backtest2.json"""
import json, math, statistics, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "pipeline"))
import build_prospects as bp
pools = bp.nhl_pools(); tabs = bp.load_league_tables(); cohort = [r for r in bp.load_cohort(pools, tabs) if r["group"] in ("F", "D")]
by = {}
for r in cohort:
    r["pk"] = r["peak"] or 0.0; r["n"] = int(r["season"][:4]) - r["year"]; r["lp"] = math.log(r["pick"]); r["lc"] = math.log(r["coef"]); by[(r["pid"], r["age"])] = r
band = {}
for g in ("F", "D"):
    for lo, hi in bp.BANDS:
        seen = {r["pid"]: r["pk"] for r in cohort if r["group"] == g and lo <= r["pick"] <= hi}; band[(g, lo)] = (sum(seen.values()), len(seen))
def prior(r):
    lo = next(b[0] for b in bp.BANDS if b[0] <= r["pick"] <= b[1]); s, n = band[(r["group"], lo)]; return (s - r["pk"]) / (n - 1)
groups = {}
for r in cohort: groups.setdefault((r["group"], r["age"]), []).append(r)
groups = {k: v for k, v in groups.items() if len(v) >= 20}
for rows in groups.values():
    m = statistics.mean(r["feature"] for r in rows)
    for r in rows:
        prev = by.get((r["pid"], r["age"] - 1))
        r["f2"] = (2 * r["feature"] + prev["feature"]) / 3 if prev else r["feature"]          # two seasons, 2:1
        r["fs"] = m + (r["feature"] - m) * r["gp"] / (r["gp"] + 10)                              # shrunk by games
        r["f2s"] = m + (r["f2"] - m) * (r["gp"] + (prev["gp"] if prev else 0)) / (r["gp"] + (prev["gp"] if prev else 0) + 10)
        r["tr"] = (r["feature"] - prev["feature"]) if prev else 0.0
W = lambda n: max(0.125, 0.5 * max(0.0, 1 - max(0, n) / 2))
def run(feat="feature", K=50, coef_w=0.0, traj_w=0.0, kernel=None, ped_scale=1.0, pick_dist=1.0):
    res = []
    for (g, age), rows in groups.items():
        F = np.array([r[feat] for r in rows]); LP = np.array([r["lp"] for r in rows]); LC = np.array([r["lc"] for r in rows]); TR = np.array([r["tr"] for r in rows]); PK = np.array([r["pk"] for r in rows])
        sf, sp, sc, st = F.std() or 1, LP.std() or 1, LC.std() or 1, TR.std() or 1
        for i, r in enumerate(rows):
            if not 0 <= r["n"] <= 4: continue
            w = W(r["n"]) * ped_scale
            d = np.abs(F - F[i]) / sf + pick_dist * 2 * w * np.abs(LP - LP[i]) / sp + coef_w * np.abs(LC - LC[i]) / sc + traj_w * np.abs(TR - TR[i]) / st
            d[i] = 1e9; k_ = min(K, len(rows) - 2); idx = np.argpartition(d, k_)[:k_]
            if kernel:
                h = np.sort(d[idx])[-1] * kernel; ww = np.exp(-0.5 * (d[idx] / h) ** 2); knn = float((ww * PK[idx]).sum() / ww.sum())
            else: knn = float(PK[idx].mean())
            res.append((r["n"], g, w * prior(r) + (1 - w) * knn, r["pk"]))
    return res
def sc(res, f=lambda n, g: True):
    p = np.array([x[2] for x in res if f(x[0], x[1])]); a = np.array([x[3] for x in res if f(x[0], x[1])])
    return {"r": round(float(np.corrcoef(p, a)[0, 1]), 3), "rmse": round(float(np.sqrt(((p - a) ** 2).mean())), 2), "n": int(len(p))}
V = [("live rule", {}), ("two-season scoring (2:1)", {"feat": "f2"}), ("scoring shrunk for short seasons", {"feat": "fs"}), ("two seasons + shrink", {"feat": "f2s"}),
     ("match on league strength too (0.5)", {"coef_w": 0.5}), ("match on league strength too (1.0)", {"coef_w": 1.0}), ("match on year-over-year change (0.5)", {"traj_w": 0.5}),
     ("closer neighbors count more", {"kernel": 0.5}), ("K 100, closer count more", {"K": 100, "kernel": 0.4}), ("K 25", {"K": 25}),
     ("two seasons + league strength 0.5", {"feat": "f2", "coef_w": 0.5}), ("two seasons + league 0.5 + kernel", {"feat": "f2", "coef_w": 0.5, "kernel": 0.5}),
     ("two seasons + shrink + league 0.5 + kernel", {"feat": "f2s", "coef_w": 0.5, "kernel": 0.5})]
out = []
for name, kw in V:
    res = run(**kw); row = {"variant": name, "all": sc(res), "F": sc(res, lambda n, g: g == "F"), "D": sc(res, lambda n, g: g == "D"), **{f"draft+{k}": sc(res, lambda n, g, k=k: n == k) for k in range(5)}}
    out.append(row); print(f"{name:44} all r {row['all']['r']} rmse {row['all']['rmse']} | F {row['F']['r']} D {row['D']['r']} | " + " ".join(f"+{k}:{row[f'draft+{k}']['r']}" for k in range(5)), flush=True)
# what a plain regression on the same inputs gets (5-fold by player), as a yardstick
rows = [r for rows in groups.values() for r in rows if 0 <= r["n"] <= 4]; pids = sorted({r["pid"] for r in rows}); fold = {p: i % 5 for i, p in enumerate(pids)}
def X(r): return [1, r["feature"], r["feature"] ** 2, r["f2"], r["lp"], r["lc"], r["age"], r["age"] * r["feature"], r["tr"], r["group"] == "D", (r["group"] == "D") * r["feature"], r["n"]]
pred = {}
for k in range(5):
    tr = [r for r in rows if fold[r["pid"]] != k]; te = [r for r in rows if fold[r["pid"]] == k]
    A = np.array([X(r) for r in tr], float); y = np.array([r["pk"] for r in tr]); b = np.linalg.lstsq(A.T @ A + 1e-3 * np.eye(A.shape[1]), A.T @ y, rcond=None)[0]
    for r in te: pred[id(r)] = float(np.clip(np.array(X(r), float) @ b, 0, 100))
res = [(r["n"], r["group"], pred[id(r)], r["pk"]) for r in rows]
row = {"variant": "plain regression on the same inputs (yardstick)", "all": sc(res), "F": sc(res, lambda n, g: g == "F"), "D": sc(res, lambda n, g: g == "D"), **{f"draft+{k}": sc(res, lambda n, g, k=k: n == k) for k in range(5)}}
out.append(row); print(row["variant"], row["all"], row["F"], row["D"], " ".join(f"+{k}:{row[f'draft+{k}']['r']}" for k in range(5)))
(ROOT / "research" / "hage" / "out" / "backtest2.json").write_text(json.dumps(out, indent=1))
