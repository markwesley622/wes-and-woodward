#!/usr/bin/env python3
"""Build data/site/players/<playerId>.json for one Red Wing.

Sources (all cached under data/raw/players/<playerId>/):
  NHL API landing + game log      bio, season line, per-game box score
  HockeyStatCards game log        per-game iXG, on-ice xGF/xGA, GF/GA, Luszczyszyn Game Score
  MoneyPuck skaters.csv           individual + on-ice xG, league percentiles (via build_site_data pools)
  Evolving-Hockey exports         GAR / xGAR components + RAPM (research/rasmussen/raw/eh, subscriber export)

The W-Value is a QBR-style 0-100 rating (positionless: 50 = the average NHL
skater, ~23 points per standard deviation, one decimal), NOT a percentile, of a shrunken
goals-above-replacement composite. Each component is pulled toward zero by a reliability
factor TOI/(TOI+k) whose k reflects how repeatable that component is; the likely range is
the reliability standard error mapped back to percentiles. Two versions: sustainable
(built on xGAR, chances) and results (built on GAR, goals). Headline = sustainable.

Usage: python3 pipeline/build_player.py 8481542 [--fetch]
"""
import csv, datetime as dt, io, json, math, pathlib, re, ssl, subprocess, sys, time, unicodedata, urllib.error, urllib.request
import certifi

ROOT = pathlib.Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "pipeline" / "config.json").read_text())
SEASON = CFG["nhl_season"]; EH_SEASON = f"{SEASON[2:4]}-{SEASON[6:8]}"
EH = ROOT / "research" / "rasmussen" / "raw" / "eh"
CTX = ssl.create_default_context(cafile=certifi.where())

Z80 = 1.2816
XK = {"EVO": "xEVO_GAR", "EVD": "xEVD_GAR", "PPO": "xPPO_GAR", "SHD": "xSHD_GAR", "Pens": "Pens_GAR"}
GK = {"EVO": "EVO_GAR", "EVD": "EVD_GAR", "PPO": "PPO_GAR", "SHD": "SHD_GAR", "Pens": "Pens_GAR"}


def _corr(a, b):
    n = len(a); ma = sum(a) / n; mb = sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a)); sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb) if sa and sb else 0.0


def reliability_constants(min_toi=800):
    """Measure each component's year-over-year repeatability across every season in the
    Evolving-Hockey exports (players with min_toi+ minutes in both years), and turn it into a
    shrink constant k such that TOI/(TOI+k) equals that repeatability at the mean TOI.
    Also returns the weights for blending sustainable (xGAR) and results (GAR): each
    proportional to its own repeatability. Nothing here is guessed."""
    def nxt(season):
        a, b = season.split("-"); return f"{int(a) + 1:02d}-{int(b) + 1:02d}"
    def yoy(fn, cols):
        by = {}
        for r in csv.DictReader((EH / fn).open()):
            if f(r["TOI_All"]) >= min_toi: by.setdefault(r["Player"], {})[r["Season"]] = r
        out = {}
        for c in cols:
            a, b, toi = [], [], []
            for seas in by.values():
                for sn, r in seas.items():
                    t = nxt(sn)
                    if t in seas: a.append(f(r[c])); b.append(f(seas[t][c])); toi.append(f(r["TOI_All"]))
            out[c] = (_corr(a, b), sum(toi) / len(toi))
        return out
    x = yoy("xgar_all_seasons.csv", list(XK.values()) + ["xGAR"])
    g = yoy("gar_all_seasons.csv", ["GAR"])
    K = {comp: round(x[col][1] * (1 - x[col][0]) / max(0.05, x[col][0])) for comp, col in XK.items()}
    rx, rg = x["xGAR"][0], g["GAR"][0]
    return K, {"sustainable": rx / (rx + rg), "results": rg / (rx + rg)}, {comp: round(x[col][0], 3) for comp, col in XK.items()}



def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "wings-data-pipeline/0.1"})
    return json.load(urllib.request.urlopen(req, context=CTX, timeout=30))


def f(v):
    try: return float(v)
    except (TypeError, ValueError): return 0.0


_CSV = {}


def read_csv(path):
    """Read once per run: the league files are re-read for every player otherwise."""
    if path not in _CSV:
        with path.open() as fh: _CSV[path] = list(csv.DictReader(fh))
    return _CSV[path]


# W&W game score: the average of MoneyPuck's and HockeyStatCards' versions of Luszczyszyn's game score.
# One number everywhere (value box, homepage card, Players table, game log, chart, tiles), so a player's
# season total is exactly the sum of his game log. A game only gets a score once both sources have it.
HSC_LEAGUE = ROOT / "data" / "raw" / "hsc" / "skaters_gamescores.json"


def blend(mp, hsc):
    return None if mp is None or hsc is None else round((mp + hsc) / 2, 2)


def mp_games(pid, mp_season=None):
    """MoneyPuck game-by-game game score for one season (the career file, situation 'all'); default this season."""
    req = urllib.request.Request(f"https://moneypuck.com/moneypuck/playerData/careers/gameByGame/regular/skaters/{pid}.csv",
                                 headers={"User-Agent": "Mozilla/5.0 wings-data-pipeline/0.1"})
    try: text = urllib.request.urlopen(req, context=CTX, timeout=60).read().decode("utf-8")
    except urllib.error.HTTPError as e:
        if e.code == 404: return []
        raise
    return [{"gameId": int(r["gameId"]), "date": r["gameDate"], "gameScore": float(r["gameScore"])}
            for r in csv.DictReader(io.StringIO(text)) if r["season"] == (mp_season or CFG["mp_season"]) and r["situation"] == "all"]


def norm(name):
    """Evolving-Hockey spells names its own way (Debrincat, Van Riemsdyk, no accents)."""
    return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower())


def eh_row(rows, name, team=None):
    """The player's row in an EH table; prefers the row for `team` when a midseason move split him."""
    hits = [r for r in rows if norm(r["Player"]) == norm(name)]
    if team:
        pref = [r for r in hits if r["Team"] == team]
        if pref: return pref[0]
    return hits[0] if hits else None


def shrink(toi, k):
    return toi / (toi + k) if toi > 0 else 0.0


def composite(row, keys, toi):
    """Shrunken sum of GAR-style components (goals)."""
    total, wsum = 0.0, 0.0
    for comp, col in keys.items():
        s = shrink(toi, K[comp]); total += s * f(row[col]); wsum += s
    return total, (wsum / len(keys) if keys else 0.0)


def percentile(pool, value):
    return round(100 * sum(1 for v in pool if v < value) / max(1, len(pool)), 1)


def qbr(pool, value):
    """QBR-style 0-100 rating, not a percentile: 50 is the average player at the position,
    each standard deviation is about 23 points (logistic on the z-score), one decimal."""
    mean = sum(pool) / len(pool)
    sd = (sum((v - mean) ** 2 for v in pool) / max(1, len(pool) - 1)) ** 0.5
    z = (value - mean) / sd if sd else 0.0
    return round(100 / (1 + math.exp(-z)), 1)


K, BLEND_MEASURED, REPEAT = reliability_constants()
# Editorial weighting (Mark, 9/23): sustainable a bit above results. The measured
# repeatability split (BLEND_MEASURED, ~53/47) is kept for reference in the JSON.
BLEND = {"sustainable": 0.60, "results": 0.40}

# Production half of the W-Value (11/9): the isolated-impact rating (the EH blend above) and a production
# rating (season W&W game score, the same number as the game log) are combined in z-space. The isolated
# half's weight grows with its own measured reliability and reaches TARGET_ISOLATED at a typical
# full-season workload (REF_TOI = median TOI of the last full season's 20+ GP skaters); production fills the rest.
TARGET_ISOLATED = 0.60
LAST_RANKED = None


def gs_reliability_constant(min_toi=800):
    """k for game score such that TOI/(TOI+k) equals its year-over-year repeatability (per game, players with
    min_toi+ minutes both years) at the mean TOI, across every MoneyPuck season pair on disk. Measured, not guessed."""
    MPD = ROOT / "research" / "sandin-pellikka" / "raw" / "moneypuck"
    def season(y):
        fn = MPD / f"skaters_{y}.csv"
        if not fn.exists(): return {}
        return {r["playerId"]: (f(r["gameScore"]) / max(1, f(r["games_played"])), f(r["icetime"]) / 60) for r in read_csv(fn) if r["situation"] == "all" and f(r["icetime"]) / 60 >= min_toi}
    rs, tois = [], []
    for y in range(2018, 2030):
        a, b = season(y), season(y + 1); ks = [k for k in a if k in b]
        if len(ks) < 100: continue
        rs.append(_corr([a[k][0] for k in ks], [b[k][0] for k in ks])); tois += [a[k][1] for k in ks]
    if not rs: return 293
    r = sum(rs) / len(rs); t = sum(tois) / len(tois)
    return round(t * (1 - r) / max(0.05, r))


def reference_toi():
    """Median TOI_All of the 20+ GP skaters in the most recent completed Evolving-Hockey season."""
    by = {}
    for r in csv.DictReader((EH / "xgar_all_seasons.csv").open()): by.setdefault(r["Season"], []).append(r)
    full = [sn for sn, rs in by.items() if max(int(r["GP"]) for r in rs) >= 70]
    toi = sorted(f(r["TOI_All"]) for r in by[sorted(full)[-1]] if int(r["GP"]) >= 20)
    return toi[len(toi) // 2]


def production_pool():
    """Season game-score totals for every NHL skater who has played: the average of MoneyPuck's and
    HockeyStatCards' season totals, i.e. the same W&W game score as the game logs. Indexed three ways for the
    EH name join (EH has no player ids): exact normalized name, a vowel-stripped skeleton (MoneyPuck's CSV
    drops accented letters outright: 'Lafrenire', 'Sttzle'), and last name + position + team (nicknames:
    Nick/Nicholas, Alex/Alexander, Max/Maxim, Tommy/Thomas). Only the current season has both sources."""
    if not HSC_LEAGUE.exists(): return {}
    mp = read_csv(ROOT / "data" / "raw" / "moneypuck" / "skaters.csv")
    hsc = {str(r["playerId"]): r for r in json.load(HSC_LEAGUE.open())}
    pool = {"exact": {}, "skel": {}, "lpt": {}}
    for r in mp:
        if r["situation"] != "all" or f(r["games_played"]) <= 0 or r["playerId"] not in hsc: continue
        v = {"gs": (f(r["gameScore"]) + hsc[r["playerId"]]["totalAdjGameScore"]) / 2, "toi": f(r["icetime"]) / 60, "pid": r["playerId"], "team": r["team"], "pos": r["position"]}
        pool["exact"].setdefault(norm(r["name"]), []).append(v)
        pool["skel"].setdefault(skel(r["name"]), []).append(v)
        pool["lpt"].setdefault((norm(r["name"].split()[-1]), r["position"], mp_team(r["team"])), []).append(v)
    return pool


def skel(name):
    return re.sub(r"[aeiou]", "", norm(name))


def mp_team(code):
    return {"NJD": "N.J", "TBL": "T.B", "LAK": "L.A", "SJS": "S.J"}.get(code, code)


def gs_lookup(pool, name, eh_pos, eh_team):
    """Match an Evolving-Hockey row to its game-score total (see production_pool). Same-name players are
    split by position (EH 'C/R' counts for both; EH suffixes '(D)' on the second Elias Pettersson), then team."""
    if not pool: return None
    clean = re.sub(r"\s*\([A-Z]\)\s*$", "", name)
    positions = set(eh_pos.split("/"))
    def pick(cands):
        if not cands: return None
        if len(cands) == 1: return cands[0]
        by_pos = [c for c in cands if c["pos"] in positions]
        if len(by_pos) == 1: return by_pos[0]
        by_team = [c for c in (by_pos or cands) if mp_team(c["team"]) == eh_team]
        return by_team[0] if len(by_team) == 1 else None
    hit = pick(pool["exact"].get(norm(clean), []))
    if hit is None: hit = pick(pool["skel"].get(skel(clean), []))
    if hit is None:
        last = norm(clean.split()[-1])
        hit = pick([c for ep in positions for c in pool["lpt"].get((last, ep, eh_team), [])])
    return hit


K_GS = gs_reliability_constant()
REF_TOI = reference_toi()


def stand_in_skater(pid, name, my_total):
    """Until Evolving-Hockey publishes the season (so the W-Value can be computed): cumulative W&W game
    score (a counting stat, so ice time is already in it) on the same 0-100 QBR scale, every NHL skater who
    has played, forwards and defensemen together like the real score. League pool = the average of each
    skater's MoneyPuck and HockeyStatCards season totals; this player's own total is the sum of his game
    log (my_total), so the box and the log can never disagree."""
    mp = read_csv(ROOT / "data" / "raw" / "moneypuck" / "skaters.csv")
    hsc = {str(r["playerId"]): r for r in json.load(HSC_LEAGUE.open())} if HSC_LEAGUE.exists() else {}
    rows = [r for r in mp if r["situation"] == "all" and f(r["games_played"]) > 0 and r["playerId"] in hsc]
    mine = next((r for r in rows if str(r["playerId"]) == str(pid)), None)
    if not rows or not mine or my_total is None: return None
    gs60 = {r["playerId"]: (f(r["gameScore"]) + hsc[r["playerId"]]["totalAdjGameScore"]) / 2 for r in rows}   # season total (name kept for the neighbors payload)
    gs60[mine["playerId"]] = my_total
    pool = list(gs60.values()); my = my_total
    ranked = sorted(rows, key=lambda r: -gs60[r["playerId"]]); ids = [r["playerId"] for r in ranked]; idx = ids.index(mine["playerId"])
    return {"value": qbr(pool, my), "gs": round(my, 2), "gs60": round(my / max(f(mine["icetime"]) / 3600, 1e-9), 2), "gameScore": round(my, 2), "minutes": round(f(mine["icetime"]) / 60), "gp": int(f(mine["games_played"])),
            "rank": idx + 1, "pool": len(pool), "percentile": percentile(pool, my), "group": "skaters", "standIn": True,
            "neighbors": [{"rank": i + 1, "name": r["name"], "team": r["team"], "pos": r["position"], "gp": int(f(r["games_played"])), "value": qbr(pool, gs60[r["playerId"]]), "gs60": round(gs60[r["playerId"]], 2), "isMe": r["playerId"] == mine["playerId"]} for i, r in enumerate(ranked) if abs(i - idx) <= 2],
            "method": "Stand-in until the W-Value is computable: season game score (the average of MoneyPuck's and HockeyStatCards' versions, the same number as the game log), scaled 0-100 the same way, among every NHL skater who has played this season."}


def stand_in_goalie(pid):
    """Goalie stand-in: goals saved above expected per 60 (MoneyPuck), every NHL goalie with 30+ minutes."""
    mp = read_csv(ROOT / "data" / "raw" / "moneypuck" / "goalies.csv")
    rows = [r for r in mp if r["situation"] == "all" and f(r["games_played"]) > 0]
    mine = next((r for r in rows if str(r["playerId"]) == str(pid)), None)
    if not rows or not mine: return None
    g60 = {r["playerId"]: f(r["xGoals"]) - f(r["goals"]) for r in rows}      # season GSAx total
    pool = list(g60.values()); my = g60[mine["playerId"]]
    ranked = sorted(rows, key=lambda r: -g60[r["playerId"]]); ids = [r["playerId"] for r in ranked]; idx = ids.index(mine["playerId"])
    return {"value": qbr(pool, my), "gsax60": round(my, 2), "gsax": round(f(mine["xGoals"]) - f(mine["goals"]), 2), "minutes": round(f(mine["icetime"]) / 60), "gp": int(f(mine["games_played"])),
            "rank": idx + 1, "pool": len(pool), "percentile": percentile(pool, my), "group": "goalies", "standIn": True,
            "neighbors": [{"rank": i + 1, "name": r["name"], "team": r["team"], "gp": int(f(r["games_played"])), "value": qbr(pool, g60[r["playerId"]]), "gsax60": round(g60[r["playerId"]], 2), "isMe": r["playerId"] == mine["playerId"]} for i, r in enumerate(ranked) if abs(i - idx) <= 2],
            "method": "Stand-in until the W-Value is computable: season goals saved above expected (MoneyPuck), scaled 0-100 the same way, among every NHL goalie who has played this season."}


def bio_block(land, pid):
    return {"number": land.get("sweaterNumber"), "position": land.get("position"), "shoots": land.get("shootsCatches"), "heightIn": land.get("heightInInches"),
            "weightLb": land.get("weightInPounds"), "birthDate": land.get("birthDate"), "birthplace": f"{land.get('birthCity', {}).get('default', '')}, {land.get('birthCountry', '')}",
            "draft": land.get("draftDetails"), "headshot": land.get("headshot"), "silhouette": f"/players/{pid}.png"}


def slug_of(name):
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()).strip("-")


def team_name(t):
    """A seasonTotals row's team. The NHL API double-encodes some European names (TimrÃ¥ IK for Timrå IK)."""
    n = (t.get("teamName") or {}).get("default")
    try: return n.encode("latin-1").decode("utf-8")
    except (AttributeError, UnicodeEncodeError, UnicodeDecodeError): return n


def season_line(land):
    """Last season's line: the NHL regular season if he played one, else his biggest non-NHL season (league labelled)."""
    fs = land.get("featuredStats", {})
    sub = fs.get("regularSeason", {}).get("subSeason", {}) if fs.get("season") == int(SEASON) else {}
    nhl_rows = [t for t in land.get("seasonTotals", []) if t.get("season") == int(SEASON) and t.get("gameTypeId") == 2 and t.get("leagueAbbrev") == "NHL"]
    if not sub and nhl_rows:  # featuredStats has moved on to the new season; rebuild the line from seasonTotals (summed across teams)
        sub = {k: sum((t.get(k) or 0) for t in nhl_rows) for k in ("gamesPlayed", "goals", "assists", "points", "plusMinus", "pim", "shots", "powerPlayPoints", "wins", "losses", "otLosses", "shutouts")}
        big = max(nhl_rows, key=lambda t: t.get("gamesPlayed") or 0); sub["avgToi"] = big.get("avgToi"); sub["goalsAgainstAvg"] = big.get("goalsAgainstAvg"); sub["savePctg"] = big.get("savePctg"); sub["shootingPctg"] = big.get("shootingPctg")
    elif sub and nhl_rows and not sub.get("avgToi"):
        sub = dict(sub, avgToi=max(nhl_rows, key=lambda t: t.get("gamesPlayed") or 0).get("avgToi"))
    if sub and sub.get("gamesPlayed"):
        return {"league": "NHL", "team": None, "gp": sub.get("gamesPlayed"), "goals": sub.get("goals"), "assists": sub.get("assists"), "points": sub.get("points"),
                "plusMinus": sub.get("plusMinus"), "pim": sub.get("pim"), "shots": sub.get("shots"), "shootingPct": sub.get("shootingPctg"), "toiPerGame": sub.get("avgToi"),
                "ppPoints": sub.get("powerPlayPoints"), "wins": sub.get("wins"), "losses": sub.get("losses"), "otLosses": sub.get("otLosses"), "gaa": sub.get("goalsAgainstAvg"),
                "savePct": sub.get("savePctg"), "shutouts": sub.get("shutouts")}
    rows = [t for t in land.get("seasonTotals", []) if t.get("season") == int(SEASON) and t.get("gameTypeId") == 2]
    if not rows: return {"league": None}
    t = max(rows, key=lambda r: (r.get("leagueAbbrev") == "NHL", r.get("gamesPlayed") or 0))
    return {"league": t.get("leagueAbbrev"), "team": team_name(t), "gp": t.get("gamesPlayed"), "goals": t.get("goals"), "assists": t.get("assists"),
            "points": t.get("points"), "plusMinus": t.get("plusMinus"), "pim": t.get("pim"), "shots": t.get("shots"), "wins": t.get("wins"), "losses": t.get("losses"),
            "otLosses": t.get("otLosses"), "gaa": t.get("goalsAgainstAvg"), "savePct": t.get("savePctg"), "shutouts": t.get("shutouts")}


def rookie_eligible(land, this_season=False):
    """NHL rookie rule, applied to NEXT season with this season's games counted: under 26 on Sept 15 of
    the coming season, no season of more than 25 NHL games, and not 6+ games in each of two seasons.
    A player who fails it while still a rookie this season has spent his eligibility (Mark, 10/15:
    Brandsegg-Nygård, 14 games last season + 6 this one) and graduates off the prospect list; one who
    would still be a rookie next year if sent down (Johansson, 6 games in one season) stays on it.
    this_season=True asks the plain question for the current season (prior seasons only, age on this Sept 15)."""
    yr = int(SEASON[:4]) + (0 if this_season else 1)
    age = (dt.date(yr, 9, 15) - dt.date.fromisoformat(land["birthDate"])).days / 365.25
    gp = {}
    for t in land.get("seasonTotals", []):
        if t.get("leagueAbbrev") == "NHL" and t.get("gameTypeId") == 2 and (t.get("season", 0) < int(SEASON) if this_season else t.get("season", 0) <= int(SEASON)):
            gp[t["season"]] = gp.get(t["season"], 0) + (t.get("gamesPlayed") or 0)
    return age < 26 and all(v <= 25 for v in gp.values()) and sum(1 for v in gp.values() if v >= 6) < 2


def has_art(pid):
    return (ROOT / "public" / "players" / f"{pid}-art.webp").exists()


def nhl_roster_ids():
    """Player ids on the current NHL roster (data/raw/nhl/roster.json, refreshed nightly by fetch_nhl.py)."""
    p = ROOT / "data" / "raw" / "nhl" / "roster.json"
    if not p.exists(): return set()
    r = json.load(p.open())
    return {x["id"] for k in ("forwards", "defensemen", "goalies") for x in r.get(k, [])}


def prospect_status(land):
    """Mark's rule (10/6): a prospect is rookie-eligible AND inside draft+4, where the draft year is
    year one (2021 draft -> through 2025-26). Undrafted: no draft year on file, so the window is
    age-based instead (under 23 on Sept 15 of the season) until a signing year is recorded."""
    eligible = rookie_eligible(land)
    draft = land.get("draftDetails") or {}
    yr = int(SEASON[:4])
    if draft.get("year"):
        in_window = yr <= int(draft["year"]) + 4
        window = f"draft+{yr - int(draft['year'])}"
    else:
        age = (dt.date(yr, 9, 15) - dt.date.fromisoformat(land["birthDate"])).days / 365.25
        in_window = age < 23
        window = "undrafted"
    return {"prospect": bool(eligible and in_window), "rookieEligible": eligible, "inWindow": in_window, "window": window, "draftYear": draft.get("year")}


def write_player(pid, out):
    """A page exists only for a player with art (Mark, 9/24). Everyone else is archived, unpublished
    and out of the sitemap, ready to promote if he plays.

    Template rule (Mark, 10/6): the page template follows CURRENT roster status, not eligibility. A
    prospect on the NHL roster (Brandsegg-Nygård, Johansson) gets the same page as DeBrincat; when he
    is sent to Grand Rapids the nightly build swaps him back to the prospect template. One slug, one
    page, whichever status is current is canonical."""
    land = json.load((ROOT / "data" / "raw" / "players" / str(pid) / "landing.json").open())
    st = prospect_status(land)                      # goalies too (Mark, 10/6): same rule, same prospect template off the NHL roster
    on_nhl_roster = pid in nhl_roster_ids()
    out["prospect"] = st["prospect"]
    out["prospectStatus"] = {**st, "onNhlRoster": on_nhl_roster, "template": "nhl" if (on_nhl_roster or not st["prospect"]) else "prospect"}
    if out["prospectStatus"]["template"] == "prospect": out["kind"] = "P"      # bio.position still says G for goalies
    out["art"] = has_art(pid)
    # every page is published (Mark, 10/6): players without commissioned art get the 3D initials line art
    # (src/components/Initials.astro) in the art slot. The art gate of 9/24 and the played-a-game rule
    # of 10/3 are retired; the archive dir now only holds players dropped from the roster/system lists.
    publish = True
    live = ROOT / "data" / "site" / "players"; arch = ROOT / "data" / "archive" / "players"
    live.mkdir(parents=True, exist_ok=True); arch.mkdir(parents=True, exist_ok=True)
    dest = live if publish else arch
    # updatedAt feeds the page's ProfilePage dateModified (Mark, 10/21): it moves only when the file's values move.
    # The W rank and pool shift on nights Detroit doesn't play (the other 700 skaters do), so this compares the
    # whole output against the committed file instead of keying off Red Wings game dates; an unchanged file
    # keeps its stamp, and the nightly commit then has nothing new to say about it.
    prev_path = dest / f"{pid}.json"
    prev = json.loads(prev_path.read_text()) if prev_path.exists() else {}
    stamp = prev.pop("updatedAt", None); out.pop("updatedAt", None)
    same = stamp and json.dumps(prev, sort_keys=True) == json.dumps(out, sort_keys=True)
    out["updatedAt"] = stamp if same else dt.datetime.now().astimezone().isoformat(timespec="seconds")
    (dest / f"{pid}.json").write_text(json.dumps(out, indent=1))
    other = (arch if publish else live) / f"{pid}.json"
    if other.exists(): other.unlink()
    if not publish: print(f"  archived (no art, no games): {out['name']}")


def det_games(nhl_log):
    """Regular-season NHL games he played for Detroit in this game log (the Players list rule, src/lib/pages.js)."""
    return sum(1 for g in nhl_log if g.get("teamAbbrev") == "DET")


def build_no_nhl(pid, raw, land, name, nhl_log=None):
    """A roster player with no NHL season on record last year: bio + the line he did play."""
    fs = season_line(land)
    lines = [{"league": t.get("leagueAbbrev"), "team": team_name(t), "gp": t.get("gamesPlayed"), "goals": t.get("goals"), "assists": t.get("assists"),
              "points": t.get("points"), "plusMinus": t.get("plusMinus"), "pim": t.get("pim")} for t in land.get("seasonTotals", []) if t.get("season") == int(SEASON) and t.get("gameTypeId") == 2]
    out = {"playerId": pid, "name": name, "slug": slug_of(name), "season": SEASON, "seasonLabel": f"{SEASON[:4]}-{SEASON[6:]}", "kind": "S",
           "bio": bio_block(land, pid), "seasonLine": fs, "seasonLines": lines, "score": None, "gameLog": [], "gameScore": None, "teamGameScore": None, "impact": [], "career": [], "comps": [],
           "myComponents": None, "moneypuck": {}, "hsc": {}, "note": f"No NHL games in {SEASON[:4]}-{SEASON[6:]}; the line shown is his {fs.get('league') or 'most recent'} season.",
           "detGames": det_games(nhl_log or []), "currentTeam": land.get("currentTeamAbbrev")}
    write_player(pid, out); print(f"site/players/{pid}.json written: {name} (no NHL season; {fs.get('league')} {fs.get('gp')} GP)")


def goalie_season(pid, nhl_log, mp_rows, site_rows=None):
    """One season of a goalie page: value = QBR-style rating of goals saved above expected (MoneyPuck,
    all situations) among NHL goalies with 600+ minutes; game log from the NHL API. mp_rows = that
    season's MoneyPuck goalies file; site_rows = data/site/goalies.json (current season only)."""
    mp = mp_rows
    pool_rows = [r for r in mp if r["situation"] == "all" and f(r["icetime"]) >= 600 * 60]
    gsax = {r["name"]: f(r["xGoals"]) - f(r["goals"]) for r in pool_rows}
    mine = next((r for r in mp if r["situation"] == "all" and str(r.get("playerId")) == str(pid)), None)
    score = None
    if mine and f(mine["icetime"]) > 0 and len(gsax) >= 2:        # no 600-minute pool yet early in the season: no score
        my = f(mine["xGoals"]) - f(mine["goals"]); pool = list(gsax.values())
        ranked = sorted(gsax.items(), key=lambda t: -t[1]); names = [n for n, _ in ranked]
        my_name = mine["name"]; idx = names.index(my_name) if my_name in names else None
        sd = (sum((v - sum(pool) / len(pool)) ** 2 for v in pool) / max(1, len(pool) - 1)) ** 0.5
        mins = f(mine["icetime"]) / 60; rel = mins / (mins + 1500)  # goaltending repeats poorly; half-trust at 1,500 minutes
        se = sd * math.sqrt(max(0.0, 1 - rel))
        score = {"value": qbr(pool, my), "low": qbr(pool, my - Z80 * se), "high": qbr(pool, my + Z80 * se), "gsax": round(my, 1), "xGoals": round(f(mine["xGoals"]), 1), "goals": f(mine["goals"]),
                 "minutes": round(mins), "pool": len(pool), "rank": (idx + 1) if idx is not None else None, "percentile": percentile(pool, my), "reliability": round(rel, 2), "group": "goalies",
                 "neighbors": [{"rank": i + 1, "name": n, "value": qbr(pool, v), "gsax": round(v, 1), "isMe": n == my_name} for i, (n, v) in enumerate(ranked) if idx is not None and abs(i - idx) <= 2],
                 "method": "A 0-100 rating where 50 is the average NHL goalie with 600+ minutes; built on goals saved above expected (MoneyPuck, all situations), this season only."}
    games = []
    for g in sorted(nhl_log, key=lambda g: g["gameDate"]):
        m, s_ = g["toi"].split(":")
        games.append({"gameId": g["gameId"], "date": g["gameDate"], "opponent": g["opponentAbbrev"], "home": g["homeRoadFlag"] == "H", "started": g.get("gamesStarted"),
                      "decision": g.get("decision"), "shotsAgainst": g.get("shotsAgainst"), "goalsAgainst": g.get("goalsAgainst"), "savePct": g.get("savePctg"),
                      "shutout": g.get("shutouts"), "toi": round(int(m) + int(s_) / 60, 1)})
    sk = next((p for p in site_rows if p["playerId"] == pid), {}) if site_rows is not None else {}
    return score, games, sk


def build_goalie(pid, raw, land, nhl_log, name):
    score, games, sk = goalie_season(pid, nhl_log, read_csv(ROOT / "data" / "raw" / "moneypuck" / "goalies.csv"), json.load((ROOT / "data" / "site" / "goalies.json").open()))
    out = {"playerId": pid, "name": name, "slug": slug_of(name), "season": SEASON, "seasonLabel": f"{SEASON[:4]}-{SEASON[6:]}", "kind": "G",
           "standIn": stand_in_goalie(pid) if score is None else None,
           "bio": bio_block(land, pid), "seasonLine": season_line(land), "score": score, "moneypuck": sk, "gameLog": games, "gameScore": None, "teamGameScore": None,
           "impact": [], "career": [], "comps": [], "myComponents": None, "hsc": {},
           "note": None if games else f"No NHL games in {SEASON[:4]}-{SEASON[6:]}.",
           "detGames": det_games(nhl_log), "currentTeam": land.get("currentTeamAbbrev")}
    write_player(pid, out); print(f"site/players/{pid}.json written: {name} (goalie) value {score['value'] if score else None} gsax {score['gsax'] if score else None} · {len(games)} games")


# player comps match on true position (Mark, 10/12): centers with centers, wingers (either side) with wingers,
# defensemen with defensemen. Evolving-Hockey lists a few players at two positions ("C/R"); they count for both.
COMP_CLASS = {"C": "C", "L": "W", "R": "W", "D": "D"}


def season_gate(rows):
    """GP gate for a season's W-Value pool: 20 GP over a full 82-game schedule, scaled to how much of the
    schedule the league has played (the most GP any skater has that season), never below 5."""
    max_gp = max((int(r["GP"]) for r in rows), default=82)
    return min(20, max(5, round(20 * max_gp / 82)))


def skater_value(name, group, ehs, pos, my_total=None):
    """W-Value, isolated-impact map and player comps for one Evolving-Hockey season (ehs = '25-26').
    Pools are that season's skaters with 20+ GP (a quarter of the schedule; early in a season the gate scales
    with the share of the schedule played, floor 5 GP); when a midseason move split him, his Detroit row counts.
    pos = his NHL position (C/L/R/D), which picks the comps pool."""
    def eh_rows(fn):
        return [r for r in csv.DictReader((EH / fn).open()) if r["Season"] == ehs]
    xg_rows, g_rows = eh_rows("xgar_all_seasons.csv"), eh_rows("gar_all_seasons.csv")
    rapm = {norm(r["Player"]): r for r in eh_rows("rapm_ev_rates_all_seasons.csv")}
    # positionless: every NHL skater with 20+ GP is in the same pool (Mark, 9/23); before anyone can have 20 GP the
    # gate is the same share of the schedule played so far (20/82), never below 5 GP, so the pool exists in-season
    min_gp = season_gate(xg_rows)
    grp = lambda r: int(r["GP"]) >= min_gp
    g_by = {norm(r["Player"]) + r["Team"]: r for r in g_rows}
    def g_for(rx): return g_by.get(norm(rx["Player"]) + rx["Team"]) or eh_row(g_rows, rx["Player"], rx["Team"])
    def blended(rx):
        """This season only, no regression: the point estimate is the reliability-weighted blend of
        sustainable (xGAR) and results (GAR) as delivered. Shrinkage sets only the likely range."""
        toi = f(rx["TOI_All"]); rg = g_for(rx)
        vx = sum(f(rx[c]) for c in XK.values()); vg = sum(f(rg[c]) for c in GK.values()) if rg else vx
        rel = composite(rx, XK, toi)[1]
        return BLEND["sustainable"] * vx + BLEND["results"] * vg, vx, vg, rel
    # ---- isolated half: the EH blend for every pool skater
    iso = [(blended(r)[0], r["Player"], r["Team"], int(r["GP"]), r["Position"], f(r["TOI_All"]), blended(r)[3]) for r in xg_rows if grp(r)]
    x_pool = [t[0] for t in iso]
    xs_pool = [sum(f(r[c]) for c in XK.values()) for r in xg_rows if grp(r)]
    g_pool = [sum(f(r[c]) for c in GK.values()) for r in g_rows if grp(r)]
    me_x = eh_row(xg_rows, name, "DET"); has_eh = me_x is not None
    me_g = g_for(me_x) if has_eh else None
    if has_eh and me_g is None: me_g = me_x
    # ---- production half: season game score for the same skaters (current season only; past seasons stay isolated-only)
    prod = production_pool() if ehs == EH_SEASON else {}
    gs_of = {}
    for t in iso:
        hit = gs_lookup(prod, t[1], t[4], t[2]) if prod else None
        if hit: gs_of[norm(t[1])] = hit["gs"]
    if has_eh and my_total is not None and prod: gs_of[norm(name)] = my_total     # his own total = the sum of his log
    has_prod = len(iso) > 0 and len(gs_of) >= 0.8 * len(iso)
    def zs(vals):
        m = sum(vals) / len(vals); sd = (sum((v - m) ** 2 for v in vals) / max(1, len(vals) - 1)) ** 0.5 or 1.0
        return m, sd
    mx, sx = zs(x_pool)
    gvals = [gs_of[norm(t[1])] for t in iso if norm(t[1]) in gs_of] if has_prod else []
    mg, sg = zs(gvals) if has_prod else (0.0, 1.0)
    ref_rel = sum(shrink(REF_TOI, K[c]) for c in XK) / len(XK)       # isolated-half reliability at the reference workload
    def comp(t):
        """(composite z, weight of the isolated half, z_iso, z_prod, rel_iso, rel_prod) for one pool tuple."""
        rel = t[6]; zi = (t[0] - mx) / sx
        if has_prod and norm(t[1]) in gs_of:
            w = TARGET_ISOLATED * min(1.0, rel / ref_rel); zp = (gs_of[norm(t[1])] - mg) / sg; rp = shrink(t[5], K_GS)
        else:
            w, zp, rp = 1.0, 0.0, 0.0      # no production half: isolated only
        return w * zi + (1 - w) * zp, w, zi, zp, rel, rp
    scored = [(comp(t), t) for t in iso]
    ranked = sorted(((c[0], t[1], t[2], t[3], t[4], c) for c, t in scored), key=lambda u: -u[0])
    c_pool = [u[0] for u in ranked]
    iso_by = {t[1]: t[0] for t in iso}
    score = None
    if has_eh:
      toi = f(me_x["TOI_All"])
      vb, vx, vg, rel = blended(me_x)
      cz, w, zi, zp, rel_i, rel_p = comp((vb, me_x["Player"], me_x["Team"], int(me_x["GP"]), me_x["Position"], toi, rel))
      se = math.sqrt(w ** 2 * rel_i * (1 - rel_i) + (1 - w) ** 2 * rel_p * (1 - rel_p))   # posterior SD of true talent, pool-z units
      my_gs = gs_of.get(norm(name))
      mi = next((j for j, u in enumerate(ranked) if norm(u[1]) == norm(name)), None)
      score = {
          "value": qbr(c_pool, cz), "low": qbr(c_pool, cz - Z80 * se), "high": qbr(c_pool, cz + Z80 * se),
          "isolated": qbr(x_pool, vb), "production": (qbr(gvals, my_gs) if has_prod and my_gs is not None else None), "weightIsolated": round(w, 3),
          "sustainable": qbr(xs_pool, vx), "results": qbr(g_pool, vg), "percentile": percentile(c_pool, cz),
          "goalsBlended": round(vb, 1), "goalsSustainable": round(vx, 1), "goalsResults": round(vg, 1), "gameScore": (round(my_gs, 2) if my_gs is not None else None),
          "blend": {k: round(v, 2) for k, v in BLEND.items()}, "blendMeasured": {k: round(v, 2) for k, v in BLEND_MEASURED.items()}, "k": K, "kGameScore": K_GS, "refToi": round(REF_TOI), "targetIsolated": TARGET_ISOLATED, "repeatability": REPEAT,
          "reliability": round(rel, 3), "reliabilityProduction": round(rel_p, 3), "pool": len(c_pool), "minGp": min_gp, "group": "skaters", "position": group,
          "components": [
              {"key": c, "label": {"EVO": "Even-strength offense", "EVD": "Even-strength defense", "PPO": "Power play", "SHD": "Penalty kill", "Pens": "Penalties drawn minus taken"}[c],
               "sustainable": f(me_x[XK[c]]), "results": f(me_g[GK[c]]), "shrink": round(shrink(toi, K[c]), 2), "repeat": REPEAT[c],
               "counted": round(BLEND["sustainable"] * f(me_x[XK[c]]) + BLEND["results"] * f(me_g[GK[c]]), 1)} for c in XK],
          "raw": {"xGAR": f(me_x["xGAR"]), "GAR": f(me_g["GAR"]), "WAR": f(me_g["WAR"]), "xWAR": f(me_x["xWAR"]), "toiAll": toi},
          "rapm": {k: f(v) for k, v in rapm.get(norm(name), {}).items() if k not in ("Player", "Season", "Team", "Position")},
          "rank": (mi + 1) if mi is not None else None,
          "neighbors": [
              {"rank": i + 1, "name": u[1], "team": u[2], "gp": u[3], "pos": u[4], "value": qbr(c_pool, u[0]), "isolated": qbr(x_pool, iso_by[u[1]]),
               "production": (qbr(gvals, gs_of[norm(u[1])]) if has_prod and norm(u[1]) in gs_of else None), "weight": round(u[5][1], 2), "isMe": norm(u[1]) == norm(name)}
              for i, u in enumerate(ranked) if mi is not None and abs(i - mi) <= 2],
          "method": (f"A 0-100 rating, not a percentile, positionless: 50 is the average NHL skater ({min_gp}+ GP, forwards and defensemen together"
                     + (", the full-season gate of 20 GP scaled to the share of the schedule played so far" if min_gp < 20 else "") + ") and each standard deviation is about 23 points. "
                     "Two halves, each standardized over the same pool: isolated impact (Evolving-Hockey xGAR and GAR blended 60/40: EV offense, EV defense, power play, penalty kill, penalties) and production (season W&W game score, the same number as the game log). "
                     f"The isolated half carries {round(100 * TARGET_ISOLATED)}% of the headline at a typical full-season workload ({round(REF_TOI)} minutes) and less before that, in proportion to its measured reliability at the player's minutes; production carries the rest. "
                     "Nothing is regressed; the likely range is the 80% band from each half's reliability."
                     + ("" if has_prod else " Production is unavailable for this season, so the headline is the isolated half alone.")),
      }
    global LAST_RANKED; LAST_RANKED = ranked

    # ---- isolated impact map: every skater's even-strength RAPM impact this season
    rapm_rows = eh_rows("rapm_ev_rates_all_seasons.csv")
    gp_by = {r["Player"]: int(r["GP"]) for r in xg_rows}
    impact = [{"name": r["Player"], "team": r["Team"], "pos": r["Position"], "off": f(r["xGF/60"]), "def": -f(r["xGA/60"]),
               "toi": round(f(r["TOI"])), "det": r["Team"] == "DET", "me": norm(r["Player"]) == norm(name)}
              for r in rapm_rows if gp_by.get(r["Player"], 0) >= min_gp]
    if not any(d["me"] for d in impact):  # under the gate: still plot him
        rm = eh_row(rapm_rows, name, "DET")
        if rm: impact.append({"name": rm["Player"], "team": rm["Team"], "pos": rm["Position"], "off": f(rm["xGF/60"]), "def": -f(rm["xGA/60"]), "toi": round(f(rm["TOI"])), "det": True, "me": True})

    # ---- player comps: nearest three skaters at his position on the standardized component profile
    def profile(rx):
        rg = g_for(rx)
        return [BLEND["sustainable"] * f(rx[XK[c]]) + BLEND["results"] * f(rg[GK[c]]) if rg else f(rx[XK[c]]) for c in XK]
    cls = COMP_CLASS.get(pos, "D" if group == "D" else "W")
    pool_rows = [r for r in xg_rows if grp(r) and cls in {COMP_CLASS.get(p) for p in r["Position"].split("/")}]
    profs = {r["Player"]: profile(r) for r in pool_rows}
    comps = []; my_components = None
    if has_eh and profs:
        n = len(XK); means = [sum(v[i] for v in profs.values()) / len(profs) for i in range(n)]
        sds = [max(1e-6, (sum((v[i] - means[i]) ** 2 for v in profs.values()) / max(1, len(profs) - 1)) ** 0.5) for i in range(n)]
        mine = profs.get(me_x["Player"]) or profile(me_x)
        def dist(v): return sum(((v[i] - mine[i]) / sds[i]) ** 2 for i in range(n)) ** 0.5
        near = sorted((dist(v), pn) for pn, v in profs.items() if norm(pn) != norm(name))[:3]
        by_name = {r["Player"]: r for r in pool_rows}
        for d, pn in near:
            r = by_name[pn]; v = profs[pn]
            comps.append({"name": pn, "team": r["Team"], "pos": r["Position"], "gp": int(r["GP"]), "distance": round(d, 2),
                          "value": qbr(x_pool, sum(v)), "goals": round(sum(v), 1),
                          "components": {c: round(v[i], 1) for i, c in enumerate(XK)}})
        my_components = {c: round(mine[i], 1) for i, c in enumerate(XK)}
    return score, impact, comps, my_components


def career_arc(name):
    """This player's value by season, blended per component (every Evolving-Hockey season on file; his DET row when split)."""
    def season_rows(fn):
        out = {}
        for r in csv.DictReader((EH / fn).open()):
            if norm(r["Player"]) == norm(name) and (r["Season"] not in out or r["Team"] == "DET"): out[r["Season"]] = r
        return out
    cx, cg = season_rows("xgar_all_seasons.csv"), season_rows("gar_all_seasons.csv")
    career = []
    for sn in sorted(cx):
        rx, rg = cx[sn], cg.get(sn)
        comps = {c: round(BLEND["sustainable"] * f(rx[XK[c]]) + BLEND["results"] * f(rg[GK[c]]) if rg else f(rx[XK[c]]), 1) for c in XK}
        career.append({"season": sn, "gp": int(rx["GP"]), "toi": round(f(rx["TOI_All"])), "components": comps,
                       "total": round(sum(comps.values()), 1), "xGAR": f(rx["xGAR"]), "GAR": f(rg["GAR"]) if rg else None})
    return career


def mp_skater(pid, name, group, mp_rows, site_rows=None):
    """MoneyPuck tiles. site_rows = data/site/skaters.json (current Red Wings, already percentiled); anyone
    else, and every past season, is computed from that season's league file (mp_rows)."""
    sk = next((p for p in site_rows if p["playerId"] == pid), {}) if site_rows is not None else {}
    if not sk:
        mp = mp_rows
        rows_all = [r for r in mp if r["situation"] == "all" and str(r["playerId"]) == str(pid)]
        rows_5 = [r for r in mp if r["situation"] == "5on5" and str(r["playerId"]) == str(pid)]
        if rows_all:
            ra = max(rows_all, key=lambda r: f(r["icetime"])); ixg = f(ra["I_F_xGoals"]); goals = f(ra["I_F_goals"]) if "I_F_goals" in ra else None
            sk = {"playerId": pid, "name": name, "ixG": round(ixg, 2), "goalsAboveExpected": round((goals if goals is not None else f(ra.get("I_F_goals", 0))) - ixg, 2), "gameScore": f(ra.get("gameScore"))}
        if rows_5:
            r5 = max(rows_5, key=lambda r: f(r["icetime"])); ice5 = f(r5["icetime"]); xg_pct = f(r5["onIce_xGoalsPercentage"])
            pool = [f(r["onIce_xGoalsPercentage"]) for r in mp if r["situation"] == "5on5" and f(r["icetime"]) >= 300 * 60 and (("D" if r["position"] == "D" else "F") == group)]
            sk["fiveOnFive"] = {"icetimeMinutes": round(ice5 / 60, 1), "onIceXgPct": xg_pct, "onIceCorsiPct": f(r5["onIce_corsiPercentage"]), "ixgPer60": round(f(r5["I_F_xGoals"]) / ice5 * 3600, 3) if ice5 else 0,
                                "pctl_onIceXgPct": percentile(pool, xg_pct), "qualifiesForPercentiles": ice5 >= 300 * 60}
    return sk


def skater_games(nhl_log, hsc_log, mp_log):
    """Game log: NHL box score joined to HockeyStatCards by date (HSC dates were MM-DD until 12/7/2026 and are YY-MM-DD since; the last five characters are MM-DD either way) and MoneyPuck by game id."""
    hsc_by_date = {}
    for g in hsc_log:
        mmdd = g["Date"][-5:]; hsc_by_date[mmdd] = g
    mp_by_id = {g["gameId"]: g["gameScore"] for g in mp_log}
    games = []
    for g in sorted(nhl_log, key=lambda g: g["gameDate"]):
        mmdd = g["gameDate"][5:]; hx = hsc_by_date.get(mmdd, {})
        hsc_gs = float(hx["Game Score"]) if hx.get("Game Score") not in (None, "") else None
        m, s = g["toi"].split(":")
        games.append({
            "gameId": g["gameId"], "date": g["gameDate"], "opponent": g["opponentAbbrev"], "home": g["homeRoadFlag"] == "H",
            "goals": g["goals"], "assists": g["assists"], "points": g["points"], "plusMinus": g["plusMinus"], "shots": g["shots"],
            "pim": g["pim"], "toi": round(int(m) + int(s) / 60, 1),
            "ixg": f(hx.get("iXG")) if hx else None, "xgf": f(hx.get("xGF")) if hx else None, "xga": f(hx.get("xGA")) if hx else None,
            "gf": f(hx.get("GF")) if hx else None, "ga": f(hx.get("GA")) if hx else None, "blocks": f(hx.get("Blk")) if hx else None,
            "gameScore": blend(mp_by_id.get(g["gameId"]), hsc_gs),
            "gameScoreParts": {"moneypuck": mp_by_id.get(g["gameId"]), "hockeystatcards": hsc_gs},
        })
    return games


def team_context(games, pid, tg_path):
    """Team context for the game-score tiles (a team_gamescores file: that season's 20+ GP Red Wings)."""
    if not tg_path.exists(): return None
    tp = json.load(tg_path.open())["players"]
    by_date = {g["date"][5:]: g for g in games}
    def game_ref(mmdd):
        g = by_date.get(mmdd); return {"date": g["date"], "gameId": g["gameId"], "opponent": g["opponent"], "home": g["home"]} if g else {"date": mmdd}
    ordered = sorted(tp, key=lambda r: -r["average"])
    best = max(tp, key=lambda r: r["best"]["value"]); worst = min(tp, key=lambda r: r["worst"]["value"])
    most2 = sorted(tp, key=lambda r: -r["above2"])
    return {"players": len(tp), "minGames": json.load(tg_path.open())["minGames"],
            "avgRank": (1 + [r["playerId"] for r in ordered].index(pid)) if any(r["playerId"] == pid for r in ordered) else None,
            "best": {"name": best["name"], "playerId": best["playerId"], "value": best["best"]["value"], **game_ref(best["best"]["date"])},
            "worst": {"name": worst["name"], "playerId": worst["playerId"], "value": worst["worst"]["value"], **game_ref(worst["worst"]["date"])},
            "most2": {"name": most2[0]["name"], "playerId": most2[0]["playerId"], "above2": most2[0]["above2"], "below0": most2[0]["below0"]},
            "next2": {"name": most2[1]["name"], "above2": most2[1]["above2"]} if len(most2) > 1 else None}


def game_score_summary(games):
    gs = [g["gameScore"] for g in games if g["gameScore"] is not None]
    scored = [g for g in games if g["gameScore"] is not None] or games
    best = max(scored, key=lambda g: g["gameScore"] if g["gameScore"] is not None else -99); worst = min(scored, key=lambda g: g["gameScore"] if g["gameScore"] is not None else 99)
    return {"average": round(sum(gs) / max(1, len(gs)), 2), "games": len(gs), "best": {"date": best["date"], "opponent": best["opponent"], "value": best["gameScore"] or 0},
            "worst": {"date": worst["date"], "opponent": worst["opponent"], "value": worst["gameScore"] or 0}, "above2": sum(1 for v in gs if v >= 2), "below0": sum(1 for v in gs if v < 0)}


def build(pid, fetch=False):
    raw = ROOT / "data" / "raw" / "players" / str(pid); raw.mkdir(parents=True, exist_ok=True)
    if fetch or not (raw / "landing.json").exists():
        (raw / "landing.json").write_text(json.dumps(get(f"https://api-web.nhle.com/v1/player/{pid}/landing"), indent=1))
    if fetch or not (raw / "gamelog_nhl.json").exists():   # build_prospects.id_map() caches landing.json alone
        (raw / "gamelog_nhl.json").write_text(json.dumps(get(f"https://api-web.nhle.com/v1/player/{pid}/game-log/{SEASON}/2"), indent=1))
    sys.path.insert(0, str(ROOT / "research" / "sandin-pellikka" / "raw" / "hsc")); import fetch_hsc as h
    _land = json.load((raw / "landing.json").open()); _log = json.load((raw / "gamelog_nhl.json").open()).get("gameLog", [])
    if _land.get("position") != "G" and _log:
        if fetch or not (raw / "hsc_logs.json").exists():
            (raw / "hsc_logs.json").write_text(json.dumps(h.logs(pid, season=SEASON, gtype=2), indent=1)); time.sleep(4)
        if fetch or not (raw / "hsc_card.json").exists():
            try: (raw / "hsc_card.json").write_text(json.dumps(h.card(pid), indent=1))
            except Exception as e: print("  hsc card failed:", e)
            time.sleep(4)
        if fetch or not (raw / "mp_games.json").exists():
            (raw / "mp_games.json").write_text(json.dumps(mp_games(pid), indent=1))
    land = json.load((raw / "landing.json").open())
    nhl_log = json.load((raw / "gamelog_nhl.json").open()).get("gameLog", [])
    name = f"{land['firstName']['default']} {land['lastName']['default']}"
    pos = land["position"]; group = "D" if pos == "D" else "F"; kind = "G" if pos == "G" else "S"
    has_nhl = len(nhl_log) > 0
    if kind == "G":
        return build_goalie(pid, raw, land, nhl_log, name)
    if not has_nhl:
        return build_no_nhl(pid, raw, land, name)
    hsc_log = json.load((raw / "hsc_logs.json").open()) if (raw / "hsc_logs.json").exists() else []
    hsc_card = json.load((raw / "hsc_card.json").open()) if (raw / "hsc_card.json").exists() else {}
    mp_log = json.load((raw / "mp_games.json").open()) if (raw / "mp_games.json").exists() else []

    games = skater_games(nhl_log, hsc_log, mp_log)
    gs = [g["gameScore"] for g in games if g["gameScore"] is not None]
    score, impact, comps, my_components = skater_value(name, group, EH_SEASON, pos, round(sum(gs), 2) if gs else None)
    career = career_arc(name)
    sk = mp_skater(pid, name, group, read_csv(ROOT / "data" / "raw" / "moneypuck" / "skaters.csv"), json.load((ROOT / "data" / "site" / "skaters.json").open()))
    team_gs = team_context(games, pid, ROOT / "data" / "site" / "team_gamescores.json")
    fs = season_line(land)
    lines = [{"league": t.get("leagueAbbrev"), "team": team_name(t), "gp": t.get("gamesPlayed"), "goals": t.get("goals"), "assists": t.get("assists"),
              "points": t.get("points"), "plusMinus": t.get("plusMinus"), "pim": t.get("pim")} for t in land.get("seasonTotals", []) if t.get("season") == int(SEASON) and t.get("gameTypeId") == 2]
    out = {
        "playerId": pid, "name": name, "slug": slug_of(name), "season": SEASON, "seasonLabel": f"{SEASON[:4]}-{SEASON[6:]}",
        "bio": bio_block(land, pid),
        "kind": "S", "seasonLine": fs, "seasonLines": lines,
        "moneypuck": sk, "hsc": hsc_card.get("ratings", {}), "score": score, "standIn": stand_in_skater(pid, name, round(sum(gs), 2) if gs else None) if score is None else None,
        "impact": impact, "career": career, "comps": comps, "myComponents": my_components,
        "gameLog": games,
        "teamGameScore": team_gs,
        "gameScore": game_score_summary(games),
        "detGames": det_games(nhl_log), "currentTeam": land.get("currentTeamAbbrev"),
    }
    write_player(pid, out)
    print(f"site/players/{pid}.json written: {name} " + (f"value {score['value']} rank {score['rank']}/{score['pool']}" if score else f"no EH row yet · {len(games)} NHL games"))


def new_arrivals(known):
    """Rows for roster_pages.json: Detroit players no page covers yet (Mark, 11/3). roster_pages.json was kept by hand
    and the nightly only rebuilds who is on it, so Englund played 10 games with no page. Anyone on the NHL roster feed
    or with a game for Detroit this season (data/raw/nhl, refreshed nightly by fetch_nhl.py) now gets a row. src/lib/pages.js
    still decides what shows: no Detroit game yet means off the Players list, and noindex if he has no NHL game at all."""
    raw = ROOT / "data" / "raw" / "nhl"
    roster = json.load((raw / "roster.json").open()); club = json.load((raw / "club_stats.json").open())
    people = [(x["id"], x, x["positionCode"]) for k in ("forwards", "defensemen", "goalies") for x in roster.get(k, [])]
    people += [(x["playerId"], x, x["positionCode"]) for x in club.get("skaters", [])]
    people += [(x["playerId"], x, "G") for x in club.get("goalies", [])]          # the goalie rows carry no positionCode
    rows = {}
    for pid, x, pos in people:
        if pid not in known and pid not in rows:
            rows[pid] = {"playerId": pid, "name": f'{x["firstName"]["default"]} {x["lastName"]["default"]}', "position": pos, "returning": False,
                         "note": f"auto-added from the NHL feed {dt.date.today().isoformat()}"}
    return list(rows.values())


def add_new_arrivals(path, roster, known):
    """Writes any new arrivals to roster_pages.json and says so. Never fatal: a problem here must not stop the stats refresh."""
    try:
        rows = new_arrivals(known)
        if not rows: return []
        path.write_text(json.dumps(roster + rows, indent=1))
        names = ", ".join(r["name"] for r in rows)
        print(f"new arrivals added to roster_pages.json: {names}")
        subprocess.run(["osascript", "-e", f'display notification "{names}" with title "New Red Wings page: needs an illustration"'], check=False)
        return rows
    except Exception as e:
        print("new arrival check FAILED, continuing with the list on disk:", repr(e))
        return []


if __name__ == "__main__":
    if "--fetch" in sys.argv or not HSC_LEAGUE.exists():   # league-wide HSC season totals for the stand-in pool
        sys.path.insert(0, str(ROOT / "research" / "sandin-pellikka" / "raw" / "hsc")); import fetch_hsc as h
        HSC_LEAGUE.parent.mkdir(parents=True, exist_ok=True)
        # HockeyStatCards drops or stalls this request a few mornings a month; one bad response must not
        # sink the whole nightly run, so retry with a growing pause and then keep yesterday's file
        league = None
        for attempt in range(1, 5):
            try:
                league = h.league_gamescores(SEASON); break
            except Exception as e:
                print(f"HSC league pull attempt {attempt}/4 failed: {e!r}")
                if attempt < 4: time.sleep(30 * attempt)
        if league is not None:
            HSC_LEAGUE.write_text(json.dumps(league, indent=1))
        elif HSC_LEAGUE.exists():
            print("HSC league pull FAILED after 4 attempts, continuing with the file on disk")
        else:
            sys.exit("HSC league pull failed and there is no file on disk to fall back on")
    if sys.argv[1] == "--roster":
        roster_path = ROOT / "data" / "raw" / "players" / "roster_pages.json"
        roster = json.load(roster_path.open())
        # a row flagged "removed" (Mark, 12/8: Larkin, Englund) gets no page: it is never built, and staying on the
        # list keeps the new-arrivals check and the EliteProspects id map from bringing the player back
        removed = {r["playerId"] for r in roster if r.get("removed")}
        ids = [(r["playerId"], r["name"]) for r in roster if r["playerId"] not in removed]
        # plus everyone in the Detroit system on EliteProspects with a matched NHL id (build_prospects.id_map)
        idmap = ROOT / "data" / "raw" / "ep" / "idmap.json"
        if idmap.exists():
            have = {p for p, _ in ids} | removed
            ids += [(v, f"ep {k}") for k, v in json.load(idmap.open()).items() if v and v not in have]
        ids += [(r["playerId"], r["name"]) for r in add_new_arrivals(roster_path, roster, {p for p, _ in ids} | removed)]
        for pid, name in ids:
            try: build(pid, fetch="--fetch" in sys.argv)
            except Exception as e: print("FAILED", name, repr(e))
    else:
        build(int(sys.argv[1]), fetch="--fetch" in sys.argv)
