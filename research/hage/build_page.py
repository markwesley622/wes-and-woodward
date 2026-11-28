#!/usr/bin/env python3
"""Builds hage-brief.html from BRIEF.md + charts/*.svg (W&W house style). Publish that file as the Artifact."""
import html, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
md = (HERE / "BRIEF.md").read_text()
CHART_AFTER = {"Three reads of the same player (chart 2)": "c2_reads", "Does the method hold up (chart 3)": "c3_calibration", "The 50 closest paths (chart 1)": "c1_paths", "College context (chart 4)": "c4_college"}
seen = set()
def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    def link(m):
        u = m.group(0).rstrip(".,)")
        tail = m.group(0)[len(u):]
        if u in seen: return f"<span class='u'>{u.replace('https://', '')}</span>{tail}"
        seen.add(u)
        label = u.replace("https://", "").replace("www.", "")
        if len(label) > 60: label = label.split("/")[0] + "/…/" + label.rstrip("/").split("/")[-1][:38] + "…"
        return f'<a href="{u}" target="_blank" rel="noopener">{label}</a>{tail}'
    return re.sub(r"https://[^\s<]+", link, s)
out = []; lines = md.split("\n"); i = 0
while i < len(lines):
    l = lines[i]
    if l.startswith("# "): i += 1; continue
    if l.startswith("## "):
        h = l[3:]
        if h == "Charts":
            i += 1
            while i < len(lines) and not lines[i].startswith("## "): i += 1
            continue
        out.append(f"<h2>{inline(re.sub(r' \(chart \d\)', '', h))}</h2>")
        if h in CHART_AFTER: out.append(f"<figure class='fig'>{(HERE / 'charts' / (CHART_AFTER[h] + '.svg')).read_text()}</figure>")
        i += 1; continue
    if l.startswith("|"):
        rows = []
        while i < len(lines) and lines[i].startswith("|"): rows.append([c.strip() for c in lines[i].strip("|").split("|")]); i += 1
        head, body = rows[0], rows[2:]
        num = lambda c: bool(re.fullmatch(r"[\d.,%]+(st|nd|rd|th)?( per 82)?", c))
        t = "<div class='tw'><table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
        for r in body: t += "<tr>" + "".join(f"<td{' class=n' if num(c) else ''}>{inline(c)}</td>" for c in r) + "</tr>"
        out.append(t + "</tbody></table></div>"); continue
    if re.match(r"(- |\d+\. )", l):
        tag = "ol" if l[0].isdigit() else "ul"; items = []
        while i < len(lines) and re.match(r"(- |\d+\. )", lines[i]): items.append(re.sub(r"^(- |\d+\. )", "", lines[i])); i += 1
        out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>"); continue
    if l.strip(): out.append(f"<p>{inline(l)}</p>")
    i += 1
body = "\n".join(out)
page = """<title>Michael Hage Brief</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=Space+Grotesk:wght@400;600&display=swap">
<style>
/* layout: one reading column in the Wes & Woodward system; tables and charts may run wider inside their own scrollers */
:root{--paper:#e9e8e5;--panel:#e1e0dc;--ink:#141414;--muted:#5f5e5a;--rule:#c4c3bf;--red:#ce1126;--c-a:#2f55a8;--c-b:#ce1126;
 --disp:"Space Grotesk",system-ui,sans-serif;--mono:"IBM Plex Mono",ui-monospace,Menlo,monospace}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--paper:#141414;--panel:#1e1e1d;--ink:#f2f1ef;--muted:#a3a29e;--rule:#3a3936;--red:#e0343f;--c-a:#5f86e0;--c-b:#e0343f;color-scheme:dark}}
:root[data-theme="dark"]{--paper:#141414;--panel:#1e1e1d;--ink:#f2f1ef;--muted:#a3a29e;--rule:#3a3936;--red:#e0343f;--c-a:#5f86e0;--c-b:#e0343f;color-scheme:dark}
body{background:var(--paper);color:var(--ink);font-family:var(--disp);font-size:16px;line-height:1.55;padding-block:36px 72px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
.shell{max-width:760px;margin:0 auto;display:flex;flex-direction:column;gap:14px;min-width:0}
.eb{font-family:var(--mono);font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
h1{font-size:clamp(30px,6vw,46px);line-height:1.02;font-weight:600;text-transform:uppercase;letter-spacing:-.01em;margin:0;text-wrap:balance}
h2{font-size:20px;font-weight:600;text-transform:uppercase;margin:28px 0 0;padding-top:18px;border-top:1px solid var(--rule);text-wrap:balance}
h2::before{content:"// ";color:var(--red)}
p,ul,ol{margin:0;max-width:68ch}
ul,ol{padding-left:22px;display:flex;flex-direction:column;gap:7px}
a{color:var(--ink);text-decoration-color:var(--red);text-underline-offset:3px;overflow-wrap:anywhere}
a:focus-visible{outline:2px solid var(--red);outline-offset:2px}
code,.u{font-family:var(--mono);font-size:.84em;overflow-wrap:anywhere}
code{background:var(--panel);padding:1px 5px;border-radius:3px}
.tw{overflow-x:auto;border:1px solid var(--rule)}
table{border-collapse:collapse;width:100%;font-family:var(--mono);font-size:12.5px;font-variant-numeric:tabular-nums}
th,td{padding:8px 10px;text-align:left;border-bottom:1px solid var(--rule);vertical-align:top}
th{font-weight:600;font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);background:var(--panel)}
tbody tr:last-child td{border-bottom:0}
td.n{text-align:right;white-space:nowrap}
.fig{margin:6px 0;overflow-x:auto}
.fig svg{display:block;width:100%;min-width:560px;height:auto}
</style>
<div class="shell">
<span class="eb">Wes &amp; Woodward · research brief · Nov 28, 2026</span>
<h1>Michael Hage, floor to ceiling</h1>
""" + body + "\n</div>\n"
(HERE / "hage-brief.html").write_text(page); print(len(page))
