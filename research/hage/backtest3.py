#!/usr/bin/env python3
"""On top of the shipped rule (league strength 0.5 + two seasons 2:1): what to do when the season before is
missing, and whether international play (World Juniors) adds anything as its own signal.
    python3 research/hage/backtest3.py   -> research/hage/out/backtest3.json"""
import json, math, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "pipeline"))
import build_prospects as bp
pools = bp.nhl_pools(); tabs = bp.load_league_tables(); cohort = [r for r in bp.load_cohort(pools, tabs) if r["group"] in ("F", "D")]
recs = {}
def lines(pid, season):
    if pid not in recs: recs[pid] = json.load((bp.EP / "player" / f"{pid}.json").open())
    out = []
    for s in recs[pid]["seasons"]:
        if s.get("season") != season or not s.get("team") or not s.get("reg"): continue
        name, c = bp.coef_for(s.get("league")); gp = s["reg"].get("GP") or 0
        if c is None or gp <= 0: continue
        out.append((name, c, gp, s["reg"].get("PTS") or 0))
    return out
by = {}
for r in cohort:
    L = lines(r["pid"], r["season"]); wj = [l for l in L if l[0] == "WJC-20"]; club = [l for l in L if not l[0].startswith("WJC")]
    r["wjc"] = 1.0 if wj else 0.0; r["wjcN"] = sum(l[2] * l[1] and l[3] * l[1] for l in wj) / sum(l[2] for l in wj) if wj else None
    f = lambda k: sum(l[3] * l[1] * (k if l[0].startswith("WJC") else 1) for l in L) / sum(l[2] * (k if l[0].startswith("WJC") else 1) for l in L)
    r["f_w3"] = f(3); r["f_w0"] = (sum(l[3] * l[1] for l in club) / sum(l[2] for l in club)) if club else r["feature"]
    r["pk"] = r["peak"] or 0.0; r["n"] = int(r["season"][:4]) - r["year"]; r["lp"] = math.log(r["pick"]); r["lc"] = math.log(r["coef"]); by[(r["pid"], r["age"])] = r
ever = {}
for r in sorted(cohort, key=lambda r: r["age"]):
    ever[r["pid"]] = max(ever.get(r["pid"], 0.0), r["wjc"]); r["wjcEver"] = ever[r["pid"]]
groups = {}
for r in cohort: groups.setdefault((r["group"], r["age"]), []).append(r)
groups = {k: v for k, v in groups.items() if len(v) >= 20}
for (g, age), rows in groups.items():
    m = float(np.mean([r["feature"] for r in rows])); prevm = float(np.mean([x["feature"] for x in groups.get((g, age - 1), rows)]))
    for r in rows:
        p = by.get((r["pid"], r["age"] - 1)); r["has2"] = p is not None
        for src, dst in (("feature", "f2"), ("f_w3", "f2_w3"), ("f_w0", "f2_w0")): r[dst] = (2 * r[src] + p[src]) / 3 if p else r[src]
        r["f2_mean"] = r["f2"] if p else (2 * r["feature"] + m) / 3            # missing season filled with his age group's average
        r["f2_shr"] = r["f2"] if p else m + (r["feature"] - m) * 0.85          # missing: pulled 15% toward the average
W = bp.pedigree_weight
band = {}
for g in ("F", "D"):
    for lo, hi in bp.BANDS:
        seen = {r["pid"]: r["pk"] for r in cohort if r["group"] == g and lo <= r["pick"] <= hi}; band[(g, lo)] = (sum(seen.values()), len(seen))
def prior(r):
    lo = next(b[0] for b in bp.BANDS if b[0] <= r["pick"] <= b[1]); s, n = band[(r["group"], lo)]; return (s - r["pk"]) / (n - 1)
def run(feat="f2", coef_w=0.5, flag=None, flag_w=0.0, K=50):
    res = []
    for (g, age), rows in groups.items():
        F = np.array([r[feat] for r in rows]); LP = np.array([r["lp"] for r in rows]); LC = np.array([r["lc"] for r in rows]); PK = np.array([r["pk"] for r in rows])
        FL = np.array([r[flag] for r in rows]) if flag else np.zeros(len(rows))
        for i, r in enumerate(rows):
            if not 0 <= r["n"] <= 4: continue
            w = W(r["n"], g)
            d = np.abs(F - F[i]) / (F.std() or 1) + 2 * w * np.abs(LP - LP[i]) / (LP.std() or 1) + coef_w * np.abs(LC - LC[i]) / (LC.std() or 1) + flag_w * np.abs(FL - FL[i])
            d[i] = 1e9; k = min(K, len(rows) - 2); idx = np.argpartition(d, k)[:k]
            res.append((r["n"], r["has2"], r["wjcEver"], w * prior(r) + (1 - w) * float(PK[idx].mean()), r["pk"]))
    return res
def sc(res, f=lambda x: True):
    p = np.array([x[3] for x in res if f(x)]); a = np.array([x[4] for x in res if f(x)])
    return {"r": round(float(np.corrcoef(p, a)[0, 1]), 3), "rmse": round(float(np.sqrt(((p - a) ** 2).mean())), 2), "n": int(len(p))}
V = [("live before today (one season, no league match)", {"feat": "feature", "coef_w": 0.0}), ("shipped: league 0.5 + two seasons", {}),
     ("missing season: fill with age-group average", {"feat": "f2_mean"}), ("missing season: pull 15% to average", {"feat": "f2_shr"}),
     ("World Juniors games count triple", {"feat": "f2_w3"}), ("World Juniors games left out", {"feat": "f2_w0"}),
     ("match on played World Juniors that season (0.5)", {"flag": "wjc", "flag_w": 0.5}), ("match on ever played World Juniors (0.5)", {"flag": "wjcEver", "flag_w": 0.5}),
     ("match on ever played World Juniors (1.0)", {"flag": "wjcEver", "flag_w": 1.0})]
out = []
for name, kw in V:
    res = run(**kw); row = {"variant": name, "all": sc(res), "twoSeasons": sc(res, lambda x: x[1]), "oneSeason": sc(res, lambda x: not x[1]), **{f"draft+{k}": sc(res, lambda x, k=k: x[0] == k) for k in range(5)}}
    out.append(row); print(f"{name:52} all {row['all']['r']} {row['all']['rmse']} | two {row['twoSeasons']['r']} (n {row['twoSeasons']['n']}) one {row['oneSeason']['r']} (n {row['oneSeason']['n']}) | " + " ".join(f"+{k}:{row[f'draft+{k}']['r']}" for k in range(5)), flush=True)
rows = [r for rows in groups.values() for r in rows if 0 <= r["n"] <= 4]
wj = [r for r in rows if r["wjcEver"]]; no = [r for r in rows if not r["wjcEver"]]
print("ever WJC rows", len(wj), "mean peak", round(np.mean([r["pk"] for r in wj]), 1), "| never", len(no), round(np.mean([r["pk"] for r in no]), 1))
for lo, hi in bp.BANDS:
    a = {r["pid"]: r["pk"] for r in wj if lo <= r["pick"] <= hi}; b = {r["pid"]: r["pk"] for r in no if lo <= r["pick"] <= hi and r["pid"] not in a}
    print(f"  picks {lo}-{hi}: WJC {len(a)} players mean {np.mean(list(a.values())):.1f} | no WJC {len(b)} mean {np.mean(list(b.values())) if b else 0:.1f}")
(ROOT / "research/hage/out/backtest3.json").write_text(json.dumps(out, indent=1))
