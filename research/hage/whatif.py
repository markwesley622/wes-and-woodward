#!/usr/bin/env python3
"""Why is Hage behind Bear and Genborg, and which tested changes would move him? Recomputes the top skaters
under each candidate rule, and backtests the ones backtest2.py did not cover (exact age).
    python3 research/hage/whatif.py   -> research/hage/out/whatif.json"""
import json, math, statistics, sys, datetime as dt
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "pipeline"))
import build_prospects as bp
pools = bp.nhl_pools(); tabs = bp.load_league_tables(); cohort = [r for r in bp.load_cohort(pools, tabs) if r["group"] in ("F", "D")]
dob = {}
def xage(season, d): return (dt.date(int(season[:4]), 9, 15) - dt.date.fromisoformat(d)).days / 365.25
by = {}
for r in cohort:
    if r["pid"] not in dob: dob[r["pid"]] = json.load((bp.EP / "player" / f"{r['pid']}.json").open())["player"]["dateOfBirth"]
    r["xa"] = xage(r["season"], dob[r["pid"]]); r["pk"] = r["peak"] or 0.0; r["n"] = int(r["season"][:4]) - r["year"]; r["lp"] = math.log(r["pick"]); r["lc"] = math.log(r["coef"]); by[(r["pid"], r["age"])] = r
for r in cohort:
    prev = by.get((r["pid"], r["age"] - 1)); r["f2"] = (2 * r["feature"] + prev["feature"]) / 3 if prev else r["feature"]; r["gp2"] = r["gp"] + (prev["gp"] if prev else 0)
band = {}
for g in ("F", "D"):
    for lo, hi in bp.BANDS:
        seen = {r["pid"]: r["pk"] for r in cohort if r["group"] == g and lo <= r["pick"] <= hi}; band[(g, lo)] = (sum(seen.values()), len(seen))
def prior(g, pick, own=None):
    lo = next(b[0] for b in bp.BANDS if b[0] <= pick <= b[1]); s, n = band[(g, lo)]; return (s - own) / (n - 1) if own is not None else s / n
G = {g: [r for r in cohort if r["group"] == g] for g in ("F", "D")}
ARR = {g: {k: np.array([r[k] for r in rows], float) for k in ("feature", "f2", "lp", "lc", "xa", "age", "pk", "gp", "gp2")} for g, rows in G.items()}
PID = {g: np.array([r["pid"] for r in rows]) for g, rows in G.items()}
W = bp.pedigree_weight
def knn(g, age, xa, f, lp, lc, w, pid=None, feat="feature", coef_w=0.0, age_mode="bucket", age_w=2.0, K=50, shrink=0, gp=None, full=False):
    A = ARR[g]
    m = (A["age"] == age) if age_mode == "bucket" else (np.abs(A["xa"] - xa) <= 1.0)
    if pid is not None: m &= PID[g] != pid
    F = A[feat][m]
    if shrink:
        gg = A["gp2" if feat == "f2" else "gp"][m]; mu = F.mean(); F = mu + (F - mu) * gg / (gg + shrink); f = mu + (f - mu) * gp / (gp + shrink)
    d = np.abs(F - f) / (F.std() or 1) + 2 * w * np.abs(A["lp"][m] - lp) / (A["lp"][m].std() or 1) + coef_w * np.abs(A["lc"][m] - lc) / (A["lc"][m].std() or 1)
    if age_mode != "bucket": d = d + age_w * np.abs(A["xa"][m] - xa)
    k = min(K, len(d) - 1); idx = np.argpartition(d, k)[:k]; pk = A["pk"][m][idx]
    if full: return pk, [G[g][j] for j in np.flatnonzero(m)[idx]]
    return float(pk.mean())
V = {"live": {}, "league 0.5": {"coef_w": 0.5}, "league 1.0": {"coef_w": 1.0}, "two-season": {"feat": "f2"}, "two-season + shrink": {"feat": "f2", "shrink": 10},
     "exact age (w2)": {"age_mode": "x", "age_w": 2.0}, "exact age (w4)": {"age_mode": "x", "age_w": 4.0},
     "exact age + league 0.5": {"age_mode": "x", "age_w": 2.0, "coef_w": 0.5}, "exact age + league 0.5 + two-season": {"age_mode": "x", "age_w": 2.0, "coef_w": 0.5, "feat": "f2"},
     "league 0.5 + two-season": {"coef_w": 0.5, "feat": "f2"}}
out = {"backtest": {}, "players": {}}
if "--no-bt" not in sys.argv:
    for name, kw in V.items():
        P, Y, N = [], [], []
        for g in ("F", "D"):
            for r in G[g]:
                if not 0 <= r["n"] <= 4: continue
                w = W(r["n"], g); f = r[kw.get("feat", "feature")]
                c = knn(g, r["age"], r["xa"], f, r["lp"], r["lc"], w, pid=r["pid"], gp=r["gp2" if kw.get("feat") == "f2" else "gp"], **kw)
                P.append(w * prior(g, r["pick"], r["pk"]) + (1 - w) * c); Y.append(r["pk"]); N.append(r["n"])
        P, Y, N = map(np.array, (P, Y, N)); rr = lambda m: round(float(np.corrcoef(P[m], Y[m])[0, 1]), 3)
        out["backtest"][name] = {"all": rr(N >= 0), "rmse": round(float(np.sqrt(((P - Y) ** 2).mean())), 2), **{f"+{k}": rr(N == k) for k in range(5)}}
        print(f"{name:40}", out["backtest"][name], flush=True)
site = json.load((ROOT / "data/site/prospects.json").open())["prospects"]
for p in site:
    if p["group"] == "G" or not p.get("anchor") or not p.get("ceiling") or not p.get("draft"): continue
    a = p["anchor"]; g = p["group"]; xa = xage(a["season"], p["birthDate"]); age = int(bp.age_at(a["season"], p["birthDate"])); w = p["blend"]["w"]; pick = p["draft"]["overall"]
    tr = p.get("trajectory"); prevf = tr["from"]["feature"] if tr and tr["to"]["season"] == a["season"] else None; prevgp = tr["from"]["gp"] if prevf is not None else 0
    f2 = (2 * a["feature"] + prevf) / 3 if prevf is not None else a["feature"]
    row = {"rank": p["rank"], "age": round(xa, 2), "w": w, "feature": a["feature"], "f2": round(f2, 3), "gp": a["lineGp"]}
    for name, kw in V.items():
        two = kw.get("feat") == "f2"
        c = knn(g, age, xa, f2 if two else a["feature"], math.log(pick), math.log(a["coef"]), w, gp=a["lineGp"] + (prevgp if two else 0), **kw)
        row[name] = round(w * prior(g, pick) + (1 - w) * c, 1)
    out["players"][p["name"]] = row
names = sorted(out["players"], key=lambda n: out["players"][n]["rank"])[:14]
print(f"{'':22}" + " ".join(f"{v[:13]:>13}" for v in V))
for n in names: print(f"{n[:21]:22}" + " ".join(f"{out['players'][n][v]:13}" for v in V), out["players"][n]["age"], out["players"][n]["feature"], out["players"][n]["f2"])
(ROOT / "research/hage/out/whatif.json").write_text(json.dumps(out, indent=1))
