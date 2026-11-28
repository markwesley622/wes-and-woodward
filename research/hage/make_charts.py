#!/usr/bin/env python3
"""SVG charts for the Michael Hage article, frozen to research/hage/out/summary.json (the Nov 28, 2026 build).
usage: python3 research/hage/make_charts.py     -> research/hage/charts/c1..c4
House style of research/powerplay-finishing/make_charts.py: every rule scoped under .wwc, CSS vars with light fallbacks."""
import html, json, pathlib
HERE = pathlib.Path(__file__).resolve().parent
S = json.load(open(HERE / "out" / "summary.json"))
OUT = HERE / "charts"; OUT.mkdir(exist_ok=True)
STYLE = """<style>
.wwc .a{fill:var(--c-a,#2f55a8)}.wwc .b{fill:var(--c-b,#ce1126)}.wwc .ink{fill:var(--ink,#141414)}.wwc .mut{fill:var(--muted,#5f5e5a)}.wwc .grid{stroke:var(--rule,#c4c3bf);stroke-width:1}.wwc .ax{stroke:var(--ink,#141414);stroke-width:1}.wwc .bar{fill:var(--muted,#5f5e5a);opacity:.55}.wwc .lite{fill:var(--muted,#5f5e5a);opacity:.28}.wwc text{font-family:"IBM Plex Mono",ui-monospace,Menlo,monospace;font-size:11px}.wwc .t{font-family:"Space Grotesk",system-ui,sans-serif;font-size:14px;font-weight:600}.wwc .sub{font-size:11px}.wwc .big{font-size:12px;font-weight:600}
</style>"""
def svg(w, h, body, title, desc):
    return f'<svg class="wwc" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d"><title id="t">{html.escape(title)}</title><desc id="d">{html.escape(desc)}</desc>{STYLE}{body}</svg>'
def txt(x, y, s, cls="ink", anchor="start", extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}" {extra}>{html.escape(str(s))}</text>'
def rect(x, y, w, h, cls): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 0):.1f}" height="{h:.1f}" rx="1.5" class="{cls}"/>'
def legend(x, y, items):
    out = ""
    for cls, label in items:
        out += rect(x, y - 8, 12, 9, cls) + txt(x + 17, y, label, "ink"); x += 17 + 6.7 * len(label) + 18
    return out
def last(n): return n.split()[-1] if n not in ("William Karlsson", "Mikael Granlund", "Markus Granlund", "Linus Karlsson") else n.replace("William", "W.").replace("Mikael", "Mi.").replace("Markus", "Ma.").replace("Linus", "L.")
CLS = {"1C": "b", "2C": "a", "3C": "bar", "depth": "lite"}

# ---- c1 the 50 closest paths and where each one's best NHL season landed
def c1():
    rows = S["site"]["rows"]; stuck = sorted((r for r in rows if r["peakPct"] is not None), key=lambda r: -r["peakPct"]); gone = [r for r in rows if r["peakPct"] is None]
    W = 760; x0, x1 = 150, 540; top = 86; rh = 15; H = top + rh * len(stuck) + 78
    sx = lambda v: x0 + (x1 - x0) * v / 100
    body = txt(16, 24, f"The 50 closest paths to Hage's last two seasons: {len(stuck)} had an NHL career, {len(gone)} did not", "t")
    body += txt(16, 42, "Best NHL season of each, as a points-per-game percentile among forwards who played half the games.", "mut sub")
    body += legend(16, 62, [("b", "first-line center scoring"), ("a", "second-line"), ("bar", "third-line"), ("lite", "depth")])
    for v in (25, 50, 75, 100):
        body += f'<line x1="{sx(v):.1f}" y1="{top - 6}" x2="{sx(v):.1f}" y2="{top + rh * len(stuck)}" class="grid"/>' + txt(sx(v), top - 10, f"{v}th", "mut", "middle")
    for k, r in enumerate(stuck):
        y = top + k * rh
        body += txt(x0 - 8, y + 10, r["name"], "ink", "end") + rect(x0, y + 2, sx(r["peakPct"]) - x0, rh - 5, CLS[r["line"]])
        body += txt(sx(r["peakPct"]) + 6, y + 10, f"{r['peakPct']:.0f}", "ink") + txt(x1 + 40, y + 10, f"{r['bestLine']} GP, {r['bestSeason'][:5]}{r['bestSeason'][7:]}", "mut")
    y = top + rh * len(stuck) + 22
    names = ", ".join(last(r["name"]) for r in gone)
    body += txt(16, y, f"Never played half an NHL season ({len(gone)}):", "big")
    words = names.split(", "); line = ""; yy = y + 16
    for w_ in words:
        if len(line) + len(w_) > 92: body += txt(16, yy, line.rstrip(", ") + ",", "mut"); yy += 14; line = ""
        line += w_ + ", "
    body += txt(16, yy, line.rstrip(", "), "mut")
    desc = "Horizontal bars, one per comparable player who reached the NHL, sorted by best-season percentile. " + "; ".join(f"{r['name']} {r['peakPct']:.0f}" for r in stuck[:8]) + "."
    return svg(W, int(yy + 16), body, "The 50 closest paths to Michael Hage's last two seasons and how each NHL career peaked", desc)

# ---- c2 three reads of the same player
def c2():
    sc = S["scenarios"]; reads = [("Live: two seasons, league strength, draft slot", S["site"], "b"), ("The rule before Nov 28", sc[5], "a"), ("Last season's read", sc[0], "bar")]
    cats = [("NHL regular", "pRegular"), ("Second-line center season or better", "p2C"), ("First-line center season", "p1C"), ("Three or more second-line seasons", "p2Cmulti")]
    W, H = 700, 372; x0, x1 = 250, 640; top = 92; gh = 66; bh = 15
    sx = lambda v: x0 + (x1 - x0) * v
    body = txt(16, 24, "How often the comparable players got there, three ways of reading Hage", "t")
    body += txt(16, 42, "Share of each group. First line = the scoring rate of that season's 32nd center; second = the 64th.", "mut sub")
    body += legend(16, 64, [(c, l) for l, _, c in reads])
    for v in (0, .25, .5, .75, 1):
        body += f'<line x1="{sx(v):.1f}" y1="{top - 8}" x2="{sx(v):.1f}" y2="{top + gh * len(cats) - 10}" class="grid"/>' + txt(sx(v), top + gh * len(cats) + 6, f"{v * 100:.0f}%", "mut", "middle")
    for i, (label, key) in enumerate(cats):
        y = top + i * gh
        body += txt(x0 - 10, y + 27, label, "ink", "end")
        for j, (_, d, cls) in enumerate(reads):
            body += rect(x0, y + j * (bh + 2), sx(d[key]) - x0, bh, cls) + txt(sx(d[key]) + 6, y + j * (bh + 2) + 11, f"{d[key] * 100:.0f}%", "ink")
    desc = "; ".join(f"{label}: " + ", ".join(f"{l} {d[key] * 100:.0f}%" for l, d, _ in reads) for label, key in cats) + "."
    return svg(W, H, body, "Share of comparable players who reached each outcome under three reads of Michael Hage", desc)

# ---- c3 does the method hold up: predicted against actual, every age-20 forward
def c3():
    bins = S["calibration"]["bins"]; W, H = 700, 360; x0, y0, x1, y1 = 60, 70, 660, 300; vmax = 50
    sx = lambda v: x0 + (x1 - x0) * v / vmax; sy = lambda v: y1 - (y1 - y0) * v / vmax
    body = txt(16, 24, f"The forecast against what happened, {S['calibration']['n']:,} forwards at age 20", "t")
    body += txt(16, 42, "Each player forecast from the others only, then sorted into fifths. Dashed line: forecast = result.", "mut sub")
    for v in (0, 10, 20, 30, 40, 50):
        body += f'<line x1="{x0}" y1="{sy(v):.1f}" x2="{x1}" y2="{sy(v):.1f}" class="grid"/>' + txt(x0 - 8, sy(v) + 4, v, "mut", "end") + txt(sx(v), y1 + 16, v, "mut", "middle")
    body += f'<line x1="{sx(0):.1f}" y1="{sy(0):.1f}" x2="{sx(vmax):.1f}" y2="{sy(vmax):.1f}" class="ax" style="stroke-dasharray:5 4"/>'
    for b in bins:
        body += f'<circle cx="{sx(b["predExpected"]):.1f}" cy="{sy(b["actualMeanPeak"]):.1f}" r="6" class="ink"/>' + (txt(sx(b["predExpected"]) + 10, sy(b["actualMeanPeak"]) + 14, f"{b['actualRegular'] * 100:.0f}% became NHL regulars", "mut") if b["predExpected"] > 15 else "")
    hx = S["site"]["score"]; hb = S["calibration"]["hageBand"]
    body += f'<line x1="{sx(hx):.1f}" y1="{y0}" x2="{sx(hx):.1f}" y2="{y1}" style="stroke:var(--c-b,#ce1126);stroke-width:1.6"/>' + txt(sx(hx) - 8, y0 + 12, f"Hage's forecast, {hx:.0f}", "b", "end")
    body += f'<circle cx="{sx((hb["predExpectedRange"][0] + hb["predExpectedRange"][1]) / 2):.1f}" cy="{sy(hb["actualMeanPeak"]):.1f}" r="6" class="b"/>'
    body += txt(sx(hx) - 16, y0 + 27, f"the {hb['n']} forecast like him averaged {hb['actualMeanPeak']:.0f}", "b", "end")
    body += txt((x0 + x1) / 2, H - 14, "Forecast: expected best-season percentile", "ink", "middle") + txt(16, y0 - 8, "Actual average", "ink")
    desc = "Five groups of age-20 forwards: " + "; ".join(f"forecast {b['predExpected']}, actual {b['actualMeanPeak']}" for b in bins) + f". Correlation {S['calibration']['r']}."
    return svg(W, H, body, "Forecast expected peak against actual peak for every age-20 forward in the comparison pool", desc)

# ---- c4 college seasons that came before him
def c4():
    keep = {("Kyle Connor", "2015-2016"), ("Jack Eichel", "2014-2015"), ("Clayton Keller", "2016-2017"), ("Dylan Larkin", "2014-2015"), ("Johnny Gaudreau", "2013-2014"), ("Johnny Gaudreau", "2012-2013"),
            ("Cole Caufield", "2020-2021"), ("Matt Boldy", "2020-2021"), ("Brock Boeser", "2016-2017")}
    rows = [{"name": r["name"], "season": r["season"], "age": r["age"], "gp": r["gp"], "v": r["nhle84"], "me": False} for r in S["collegeStars"] if (r["name"], r["season"]) in keep]
    for r in S["ncaaTopSeasons"]:
        if r["name"] in ("Ryan Donato", "J.T. Compher", "Derek Stepan"): rows.append({"name": r["name"], "season": r["season"], "age": r["age"], "gp": r["gp"], "v": r["nhle84season"], "me": False})
    h = S["hage"]; rows.append({"name": "Michael Hage", "season": "2026-2027", "age": 20, "gp": h["anchor"]["lineGp"], "v": h["anchor"]["nhlePace"], "me": True})
    rows.append({"name": "Michael Hage", "season": "2025-2026", "age": 19, "gp": h["trajectory"]["from"]["gp"], "v": round(84 * h["trajectory"]["from"]["feature"], 1), "me": True})
    rows.sort(key=lambda r: -r["v"])
    W = 700; x0, x1 = 250, 590; top = 74; rh = 19; H = top + rh * len(rows) + 30; vmax = 36
    sx = lambda v: x0 + (x1 - x0) * v / vmax
    body = txt(16, 24, "Hage's last two college seasons next to the best by drafted forwards since 2009", "t")
    body += txt(16, 42, "NHL-equivalent points per 84 games (college points x 0.194). Age on Sept. 15 of the season.", "mut sub")
    for v in (0, 10, 20, 30):
        body += f'<line x1="{sx(v):.1f}" y1="{top - 6}" x2="{sx(v):.1f}" y2="{top + rh * len(rows)}" class="grid"/>' + txt(sx(v), top - 10, v, "mut", "middle")
    for k, r in enumerate(rows):
        y = top + k * rh
        body += txt(x0 - 8, y + 12, f"{r['name']}, {r['season'][:5]}{r['season'][7:]} · age {r['age']}", "b" if r["me"] else "ink", "end") + rect(x0, y + 3, sx(r["v"]) - x0, rh - 7, "b" if r["me"] else "bar")
        body += txt(sx(r["v"]) + 6, y + 12, f"{r['v']:.1f}" + (f"  ({r['gp']} GP so far)" if r["me"] and r["season"] == "2026-2027" else f"  ({r['gp']} GP)"), "b" if r["me"] else "ink")
    body += txt(16, H - 10, "Drafted forwards, 2008-2019 classes, plus Hage. EliteProspects lines; coefficient from hockeystats.com.", "mut")
    desc = "; ".join(f"{r['name']} {r['season']} age {r['age']}: {r['v']}" for r in rows) + "."
    return svg(W, H, body, "NHL-equivalent scoring of Michael Hage's college seasons against notable college seasons since 2009", desc)

for name, fn in (("c1_paths", c1), ("c2_reads", c2), ("c3_calibration", c3), ("c4_college", c4)):
    (OUT / f"{name}.svg").write_text(fn()); print("wrote", name)
