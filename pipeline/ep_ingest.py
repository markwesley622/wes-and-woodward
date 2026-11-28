#!/usr/bin/env python3
"""Ingest one saved EliteProspects page into data/raw/ep/ without the in-browser worker.

The Python twin of the extractors in ep_worker.js, for when the unattended pull is blocked and a page was
fetched some other way (a saved .html file, or a scrape result saved as JSON with a "rawHtml" field).
Writes the same record shapes the receiver writes, so build_prospects.py cannot tell the difference.

    python3 pipeline/ep_ingest.py player <saved page>          # -> data/raw/ep/player/<epId>.json
    python3 pipeline/ep_ingest.py system <saved page>          # -> data/raw/ep/system/DET.json
    python3 pipeline/ep_ingest.py league <saved page>          # -> data/raw/ep/league/<lg>_<season>_<F|D>_<age>_p<n>.json
                                                               #    (goalie tab -> pos G; no age filter -> "all")
Then: python3 pipeline/build_prospects.py
"""
import json, re, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EP = ROOT / "data" / "raw" / "ep"
DROP = {"flagUrl", "logo", "__typename", "imageUrl", "teamLogoUrl", "biographyAsHTML", "links", "agencies", "playerHighlights", "playerQuotes"}


def slim(o):
    if isinstance(o, dict): return {k: slim(v) for k, v in o.items() if k not in DROP}
    if isinstance(o, list): return [slim(v) for v in o]
    return o


def as_list(o):
    if isinstance(o, list): return o
    if isinstance(o, dict): return next((v for v in o.values() if isinstance(v, list)), [])
    return []


def pid(path):
    m = re.search(r"/player/(\d+)/", str(path or ""))
    return m.group(1) if m else None


def page_props(path):
    raw = Path(path).read_text()
    if raw.lstrip().startswith("{"):
        d = json.loads(raw); d = d.get("data", d)
        raw = d.get("rawHtml") or d.get("html") or ""
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>([\s\S]*?)</script>', raw)
    if not m: sys.exit(f"no __NEXT_DATA__ in {path} (blocked page?)")
    return json.loads(m.group(1))["props"]["pageProps"]


def now():
    return int(time.time() * 1000)


def player(pp):
    pd = pp.get("playerData") or {}
    rec = {
        "player": slim(pd.get("player")),
        "draftRanking": slim(pd.get("playerDraftRanking")),
        "styles": slim(pd.get("playerStyles")),
        "seasons": [{"season": (s.get("season") or {}).get("slug"), "team": s.get("teamName"), "teamPath": (s.get("team") or {}).get("eliteprospectsUrlPath"),
                     "league": s.get("leagueName"), "leaguePath": (s.get("league") or {}).get("eliteprospectsUrlPath"), "status": s.get("status"),
                     "role": s.get("playerRole"), "contract": s.get("contractType"), "reg": slim(s.get("regularStats")), "post": slim(s.get("postseasonStats")),
                     "postType": s.get("postseasonType")} for s in as_list((pp.get("initialLeagueStats") or {}).get("playerStats"))],
        "careerTotals": slim(pp.get("initialCareerTotals")),
        "gameLog": {"season": (pp.get("initialGameLog") or {}).get("season"), "games": [slim(g) for g in as_list((pp.get("initialGameLog") or {}).get("gameLogs"))]},
        "awards": slim(pp.get("initialAwards")),
        "transactions": slim(pp.get("initialTransactions")),
        "fetchedAt": now(),
    }
    return EP / "player" / f"{rec['player']['id']}.json", rec


def system(pp):
    d = pp.get("data") or {}
    def f(x):
        p = x.get("player") or {}
        return {"id": pid(p.get("eliteprospectsUrlPath")), "name": p.get("name"), "pos": "/".join(p.get("detailedPosition") or []), "status": p.get("gameStatus"),
                "lines": [{"team": s.get("teamName"), "league": s.get("leagueName"), "status": s.get("status"), "reg": slim(s.get("regularStats"))} for s in (x.get("stats") or [])]}
    rec = {"skaters": [f(x) for x in as_list(d.get("skaters"))], "goalies": [f(x) for x in as_list(d.get("goalies"))], "fetchedAt": now()}
    if not rec["skaters"]: sys.exit("system page has no skaters (layout change?)")
    return EP / "system" / "DET.json", rec


def league(pp):
    goalies = bool(pp.get("goalieStats")) and not pp.get("skaterStats")
    st = ((pp.get("goalieStats") if goalies else pp.get("skaterStats")) or {}).get("stats") or {}
    rows = []
    for e in as_list(st.get("edges") or st):
        p = e.get("player") or {}
        rows.append({"playerId": p.get("id"), "name": p.get("name"), "pos": p.get("detailedPosition"), "rights": slim(p.get("nhlRights")), "team": e.get("teamName"),
                     "league": e.get("leagueName"), "reg": slim(e.get("regularStats")), "post": slim(e.get("postseasonStats")), "total": slim(e.get("totalStats"))})
    info = slim(st.get("pageInfo")) or {}
    rec = {"league": pp.get("leagueSlug"), "season": pp.get("seasonSlug"), "age": pp.get("age"), "position": pp.get("position"), "pageInfo": info,
           "totalCount": st.get("totalCount"), "rows": rows, "fetchedAt": now()}
    if not rows or not rec["league"] or not rec["season"]: sys.exit("league page has no rows (layout change?)")
    pos = "G" if goalies else str(rec["position"] or "").upper()
    page = (info.get("offset") or 0) // (info.get("limit") or 100) + 1
    return EP / "league" / f"{rec['league']}_{rec['season']}_{pos}_{rec['age'] or 'all'}_p{page}.json", rec


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("player", "system", "league"): sys.exit(__doc__)
    out, rec = {"player": player, "system": system, "league": league}[sys.argv[1]](page_props(sys.argv[2]))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec))
    n = len(rec.get("rows") or rec.get("skaters") or rec.get("seasons") or [])
    print(f"{out.relative_to(ROOT)}  ({n} rows{', of ' + str(rec['totalCount']) if rec.get('totalCount') else ''})")
