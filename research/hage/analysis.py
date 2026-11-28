#!/usr/bin/env python3
"""Michael Hage research: the site's prospect model opened up. Run from the repo root:
    python3 research/hage/analysis.py        -> research/hage/out/summary.json
Reuses pipeline/build_prospects.py so every number matches the live prospect page."""
import json, math, statistics, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
import build_prospects as bp

OUT = ROOT / "research" / "hage" / "out"; OUT.mkdir(parents=True, exist_ok=True)
EPID = "597678"; K = bp.K_NEIGHBOURS
pools = bp.nhl_pools(); tabs = bp.load_league_tables(); cohort = bp.load_cohort(pools, tabs)
S = {}

# ---- NHL role thresholds: where the 32nd and 64th centers sit, per season
def season_rows(season):
    f = ROOT / "data" / "raw" / "nhl_seasons" / f"skaters_{season.replace('-', '')}.json"
    return json.load(f.open()).get("data", []) if f.exists() else []
ROLE = {}
for (season, g), pool in pools.items():
    if g != "F": continue
    rows = [r for r in season_rows(season) if r["gamesPlayed"] >= pool["threshold"] and r["positionCode"] != "D"]
    cs = sorted((r["points"] / r["gamesPlayed"] for r in rows if r["positionCode"] == "C"), reverse=True)
    teams = 30 if season < "2017-2018" else 31 if season < "2021-2022" else 32
    if len(cs) < 2 * teams: continue
    ROLE[season] = {"teams": teams, "forwards": len(rows), "centers": len(cs), "c1": cs[teams - 1], "c2": cs[2 * teams - 1], "c3": cs[min(len(cs), 3 * teams) - 1],
                    "c1Pct": bp.pct(pool["vals"], cs[teams - 1]), "c2Pct": bp.pct(pool["vals"], cs[2 * teams - 1]), "c3Pct": bp.pct(pool["vals"], cs[min(len(cs), 3 * teams) - 1])}
recent = [s for s in sorted(ROLE) if s >= "2021-2022"]
S["roleThresholds"] = {"bySeason": {s: {k: (round(v, 3) if isinstance(v, float) else v) for k, v in ROLE[s].items()} for s in recent},
    "avg": {k: round(statistics.mean(ROLE[s][k] for s in recent), 3) for k in ("c1", "c2", "c3", "c1Pct", "c2Pct", "c3Pct")},
    "allSeasonsAvgPct": {k: round(statistics.mean(ROLE[s][k] for s in ROLE), 1) for k in ("c1Pct", "c2Pct", "c3Pct")}}

def pgp_at(pctile, season="2025-2026"):
    v = pools[(season, "F")]["vals"]; return v[min(len(v) - 1, int(pctile / 100 * len(v)))]
S["percentileToPoints"] = {str(p): {"pgp": round(pgp_at(p), 3), "per82": round(82 * pgp_at(p), 1), "per84": round(84 * pgp_at(p), 1)} for p in range(20, 100)}

# ---- each cohort player's peak season, measured against that season's center lines
NHLPOS = {}
for f in (ROOT / "data" / "raw" / "nhl_seasons").glob("skaters_*.json"):
    for r in json.load(f.open()).get("data", []):
        d = NHLPOS.setdefault(bp.norm_name(r["skaterFullName"]), {}); d[r["positionCode"]] = d.get(r["positionCode"], 0) + r["gamesPlayed"]
def nhl_pos(name):
    d = NHLPOS.get(bp.norm_name(name)); return max(d, key=d.get) if d else None
_cache = {}
def peak_detail(pid):
    if pid in _cache: return _cache[pid]
    rec = json.load((bp.EP / "player" / f"{pid}.json").open()); best = None
    for s in rec["seasons"]:
        if s.get("league") != "NHL" or not s.get("team") or not s.get("reg"): continue
        gp = s["reg"].get("GP") or 0; pool = pools.get((s["season"], "F"))
        if not pool or gp < pool["threshold"] or s["season"] not in ROLE: continue
        v = (s["reg"].get("PTS") or 0) / gp
        if best is None or v / ROLE[s["season"]]["c2"] > best["rel"]:
            best = {"season": s["season"], "gp": gp, "pts": s["reg"].get("PTS") or 0, "pgp": round(v, 3), "rel": v / ROLE[s["season"]]["c2"],
                    "c1": v >= ROLE[s["season"]]["c1"], "c2": v >= ROLE[s["season"]]["c2"], "c3": v >= ROLE[s["season"]]["c3"]}
    # seasons at each line's production, for "how long", not just "once"
    n1 = n2 = 0
    for s in rec["seasons"]:
        if s.get("league") != "NHL" or not s.get("team") or not s.get("reg") or s["season"] not in ROLE: continue
        gp = s["reg"].get("GP") or 0
        if gp < pools[(s["season"], "F")]["threshold"]: continue
        v = (s["reg"].get("PTS") or 0) / gp; n1 += v >= ROLE[s["season"]]["c1"]; n2 += v >= ROLE[s["season"]]["c2"]
    _cache[pid] = {"best": best, "seasons1C": n1, "seasons2C": n2, "pos": nhl_pos(rec["player"]["name"])}
    return _cache[pid]

NCAA = bp.NHLE["coefficients"]["NCAA"]
def neighbours(age, feature, pick=None, pick_w=0.0, group="F", where=None, k=K, coef=NCAA, legacy=False):
    """The site's match (two-season scoring, league strength, draft slot). legacy = the rule before Nov 28:
    one season of scoring, no league term."""
    full = [r for r in cohort if r["group"] == group and r["age"] == age]
    pool = [r for r in full if where is None or where(r)]
    fk = "feature1" if legacy else "feature"
    sd_f = statistics.pstdev([r[fk] for r in full]) or 1.0; sd_c = statistics.pstdev([math.log(r["coef"]) for r in full]) or 1.0
    lp = [math.log(r["pick"]) for r in pool]; sd_p = statistics.pstdev(lp) or 1.0
    lpick = math.log(pick) if pick else statistics.median(lp)
    d = lambda r: abs(r[fk] - feature) / sd_f + pick_w * abs(math.log(r["pick"]) - lpick) / sd_p + (0 if legacy else bp.LEAGUE_MATCH * abs(math.log(r["coef"]) - math.log(coef)) / sd_c)
    return sorted(pool, key=d)[:k], len(pool)

def describe(nbrs):
    s = bp.summarise(nbrs); det = [peak_detail(n["pid"]) for n in nbrs]; n = len(nbrs)
    peaks = sorted((x["peak"] or 0.0) for x in nbrs)
    s.update({"p10": peaks[int(.1 * n)], "p25": peaks[int(.25 * n)],
        "p1C": round(sum(1 for d in det if d["best"] and d["best"]["c1"]) / n, 2), "p2C": round(sum(1 for d in det if d["best"] and d["best"]["c2"]) / n, 2),
        "p3C": round(sum(1 for d in det if d["best"] and d["best"]["c3"]) / n, 2),
        "p1Cmulti": round(sum(1 for d in det if d["seasons1C"] >= 3) / n, 2), "p2Cmulti": round(sum(1 for d in det if d["seasons2C"] >= 3) / n, 2),
        "nhlCenters": sum(1 for d in det if d["pos"] == "C"), "nhlWingers": sum(1 for d in det if d["pos"] in ("L", "R")),
        "centers1C": sum(1 for d in det if d["pos"] == "C" and d["best"] and d["best"]["c1"]), "centers2C": sum(1 for d in det if d["pos"] == "C" and d["best"] and d["best"]["c2"]),
        "pct200gp": round(sum(1 for x in nbrs if x["nhlGp"] >= 200) / n, 2)})
    return s
def rows(nbrs):
    out = []
    for x in nbrs:
        d = peak_detail(x["pid"]); b = d["best"]
        out.append({"name": x["name"], "draft": x["year"], "pick": x["pick"], "season": x["season"], "league": x["league"], "gp": x["gp"], "nhle": x["feature"], "nhle84": round(84 * x["feature"], 1), "nhle84season": round(84 * x.get("feature1", x["feature"]), 1),
                    "peakPct": x["peak"], "tier": bp.tier(x["peak"]), "nhlGp": x["nhlGp"], "nhlPos": d["pos"], "bestSeason": b and b["season"], "bestLine": b and f"{b['pts']} in {b['gp']}",
                    "line": ("1C" if b["c1"] else "2C" if b["c2"] else "3C" if b["c3"] else "depth") if b else "did not stick", "seasons1C": d["seasons1C"], "seasons2C": d["seasons2C"]})
    return out

me = json.load((ROOT / "data" / "site" / "prospects" / "8484799.json").open())
A = me["anchor"]; AGE = me["ceiling"]["age"]
PICK = me["draft"]["overall"]; PW = me["ceiling"]["pickWeight"]
nb, pool_n = neighbours(AGE, A["feature"], PICK, PW)
site = describe(nb); assert abs(site["expected"] - me["ceiling"]["expected"]) < 0.05, (site["expected"], me["ceiling"]["expected"])
S["site"] = {"age": AGE, "nhle": A["feature"], "poolN": pool_n, "score": me["score"], "pedigreeWeight": me["blend"]["w"], **site, "rows": rows(nb)}

# ---- scenarios: what the number rests on
last = me["trajectory"]["from"]; cur_pg = A["pts"] / A["lineGp"]; last_pg = 52 / 39; full = 39
rec_me = json.load((bp.EP / "player" / f"{EPID}.json").open())
f_2425 = bp.primary_line(rec_me, "2024-2025", "F", tabs)["feature"]; F1 = A["feature1"]            # this season alone
two = lambda this, before: (2 * this + before) / 3
def scen(label, age, feat, pick=None, w=0.0, note="", legacy=False):
    n, _ = neighbours(age, feat, pick, w, legacy=legacy); d = describe(n); d.pop("n", None)
    return {"label": label, "age": age, "nhle": round(feat, 3), "nhle84": round(84 * feat, 1), "note": note, **d}
rest_last = (A["pts"] + last_pg * (full - A["lineGp"])) / full
rest_mid = (A["pts"] + (last_pg + cur_pg) / 2 * (full - A["lineGp"])) / full
S["scenarios"] = [
    scen("Last season's read (what the list would have said before he reached 10 games)", AGE - 1, two(last["feature"], f_2425), 21, 0.5, "52 points in 39 at 19, with his freshman year behind it, draft slot at quarter weight"),
    scen("This season, cools to last year's rate the rest of the way", AGE, two(rest_last * A["coef"], last["feature"]), PICK, PW, note=f"{rest_last * full:.0f} points in {full}"),
    scen("This season, splits the difference the rest of the way", AGE, two(rest_mid * A["coef"], last["feature"]), PICK, PW, note=f"{rest_mid * full:.0f} points in {full}"),
    scen("Live on the site (two seasons, league strength, draft slot at one-eighth weight)", AGE, A["feature"], PICK, PW, note=f"{A['pts']} points in {A['lineGp']} this season counted double, 52 in 39 last season counted once"),
    scen("This season alone, same rule", AGE, F1, PICK, PW, note=f"if the model ignored last season: {A['pts']} points in {A['lineGp']}, a {cur_pg * full:.0f}-point pace over {full}"),
    scen("The rule before Nov 28 (one season, any league, no draft slot)", AGE, F1, legacy=True, note="the 38.8 the site showed on the morning of Nov 28"),
]
S["scenarioInputs"] = {"lastPgp": round(last_pg, 3), "curPgp": round(cur_pg, 3), "fullSeasonGames": full}

# ---- college-only comparables: same league, same age, nearest scoring
nc, nc_pool = neighbours(AGE, A["feature"], where=lambda r: r["league"] == "NCAA", k=25)
S["ncaa"] = {"poolN": nc_pool, **describe(nc), "rows": rows(nc)}
top = sorted((r for r in cohort if r["group"] == "F" and r["league"] == "NCAA" and r["age"] in (AGE - 1, AGE, AGE + 1) and r["feature"] >= 0.30), key=lambda r: -r["feature"])
S["ncaaTopSeasons"] = [{**x, "age": r["age"]} for r in top for x in rows([r])]
S["ncaaAt"] = {"aboveOrNear": describe([r for r in cohort if r["group"] == "F" and r["league"] == "NCAA" and r["age"] == AGE and r["feature"] >= 0.30])}

# ---- how much to trust it: leave-one-out on every age-20 forward in the cohort
P = [r for r in cohort if r["group"] == "F" and r["age"] == AGE]
sd = statistics.pstdev([r["feature"] for r in P]); sdc = statistics.pstdev([math.log(r["coef"]) for r in P])
res = []
for r in P:
    n = sorted((x for x in P if x["pid"] != r["pid"]), key=lambda x: abs(x["feature"] - r["feature"]) / sd + bp.LEAGUE_MATCH * abs(math.log(x["coef"]) - math.log(r["coef"])) / sdc)[:K]
    s = bp.summarise(n); d = peak_detail(r["pid"])["best"]
    res.append({"exp": s["expected"], "pReg": s["pRegular"], "pAbove": s["pAboveAvg"], "pTop": s["pTopLine"], "peak": r["peak"] or 0.0, "reg": r["regular"], "feature": r["feature"],
                "c1": bool(d and d["c1"]), "c2": bool(d and d["c2"])})
res.sort(key=lambda x: x["exp"]); q = len(res) // 5
S["calibration"] = {"n": len(res), "bins": [{"predExpected": round(statistics.mean(x["exp"] for x in b), 1), "actualMeanPeak": round(statistics.mean(x["peak"] for x in b), 1),
    "predRegular": round(statistics.mean(x["pReg"] for x in b), 2), "actualRegular": round(sum(x["reg"] for x in b) / len(b), 2),
    "predAbove": round(statistics.mean(x["pAbove"] for x in b), 2), "actualAbove": round(sum(x["peak"] >= 50 for x in b) / len(b), 2),
    "predTop": round(statistics.mean(x["pTop"] for x in b), 2), "actualTop": round(sum(x["peak"] >= 73 for x in b) / len(b), 2), "n": len(b)} for b in (res[i * q:(i + 1) * q if i < 4 else len(res)] for i in range(5))]}
mx, my = statistics.mean(x["exp"] for x in res), statistics.mean(x["peak"] for x in res)
S["calibration"]["r"] = round(sum((x["exp"] - mx) * (x["peak"] - my) for x in res) / math.sqrt(sum((x["exp"] - mx) ** 2 for x in res) * sum((x["peak"] - my) ** 2 for x in res)), 3)
LO, HI = round(me["score"]) - 6, round(me["score"]) + 6
band = [x for x in res if LO <= x["exp"] <= HI]
S["calibration"]["hageBand"] = {"predExpectedRange": [LO, HI], "n": len(band), "actualMeanPeak": round(statistics.mean(x["peak"] for x in band), 1), "regular": round(sum(x["reg"] for x in band) / len(band), 2),
    "above": round(sum(x["peak"] >= 50 for x in band) / len(band), 2), "top": round(sum(x["peak"] >= 73 for x in band) / len(band), 2), "c1": round(sum(x["c1"] for x in band) / len(band), 2), "c2": round(sum(x["c2"] for x in band) / len(band), 2)}
feats = sorted(r["feature"] for r in P); S["site"]["nhlePctInPool"] = bp.pct(feats, A["feature"])

# ---- wider band at the same age: every age-20 forward within 0.06 NHLe of him (the 50 nearest are a thin slice)
wide = [r for r in P if abs(r["feature"] - A["feature"]) <= 0.06]
S["wideBand"] = {"band": [round(A["feature"] - 0.06, 3), round(A["feature"] + 0.06, 3)], **describe(wide), "leagues": {}}
for r in wide: S["wideBand"]["leagues"][r["league"]] = S["wideBand"]["leagues"].get(r["league"], 0) + 1
S["site"]["leagues"] = {}
for r in nb: S["site"]["leagues"][r["league"]] = S["site"]["leagues"].get(r["league"], 0) + 1
# who has already left for the NHL by each age: the pool he is matched against thins out from the top
top = {r["pid"] for r in cohort if r["group"] == "F" and (r["peak"] or 0) >= 73}
S["agePools"] = [{"age": a, "pool": len({r["pid"] for r in cohort if r["group"] == "F" and r["age"] == a}),
                  "futureTopLineStillInPool": len({r["pid"] for r in cohort if r["group"] == "F" and r["age"] == a} & top), "futureTopLineTotal": len(top)} for a in (18, 19, 20, 21)]
S["collegeStars"] = [{"name": r["name"], "season": r["season"], "age": r["age"], "gp": r["gp"], "nhle84": round(84 * r.get("feature1", r["feature"]), 1), "peakPct": r["peak"], "pick": r["pick"]}
                     for nm in ("Dylan Larkin", "Kyle Connor", "Jack Eichel", "Clayton Keller", "Johnny Gaudreau", "Brock Boeser", "Cole Caufield", "Matt Boldy") for r in cohort if r["name"] == nm and r["league"] == "NCAA"]
u21 = {}
for f in (bp.EP / "league").glob("ncaa_2026-2027_F_U21_p*.json"):
    for r in json.load(f.open())["rows"]:
        if r.get("reg") and r["reg"].get("GP"): u21[r["playerId"]] = r
S["ncaaU21"] = {"n": len(u21), "asOf": "2026-11-28", "top": [{"name": r["name"], "team": r["team"], "gp": r["reg"]["GP"], "g": r["reg"]["G"], "a": r["reg"]["A"], "pts": r["reg"]["PTS"]} for r in sorted(u21.values(), key=lambda r: -r["reg"]["PTS"])[:6]]}

# ---- the list around him
allp = json.load((ROOT / "data" / "site" / "prospects.json").open())
S["ranking"] = [{"rank": p["rank"], "name": p["name"], "pos": p["position"], "age": p["age"], "league": (p.get("anchor") or {}).get("league"), "score": p["score"], "p75": (p.get("ceiling") or {}).get("p75"),
                 "tier": (p.get("ceiling") or {}).get("tier"), "pRegular": (p.get("ceiling") or {}).get("pRegular"), "slug": p["slug"]} for p in allp["prospects"][:12]]
S["hage"] = {k: me[k] for k in ("anchor", "performance", "pedigree", "blend", "trajectory", "rank", "score", "draft", "birthDate", "height", "weight", "shoots")}
(OUT / "summary.json").write_text(json.dumps(S, indent=1))
for x in S["scenarios"]: print({k: x[k] for k in ("label", "nhle84", "expected", "median", "p75", "p90", "pRegular", "p2C", "p1C", "p2Cmulti", "p1Cmulti")})
print({k: v for k, v in S["site"].items() if k != "rows"}); print({k: v for k, v in S["ncaa"].items() if k != "rows"}); print(S["wideBand"]); print(S["calibration"]["hageBand"], S["calibration"]["r"])
print([(r["name"], r["league"], r["pick"], r["peakPct"], r["line"]) for r in S["site"]["rows"]])
print(S["site"]["leagues"])
