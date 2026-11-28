# Michael Hage: research brief

Built Nov 28, 2026, six days after the Larkin trade. Every projection number comes from the site's own prospect model (`pipeline/build_prospects.py`), opened up by `research/hage/analysis.py`. Rebuild with `python3 research/hage/analysis.py && python3 research/hage/make_charts.py`. Full tables are in `out/summary.json`.

Hage is live on the list as of today: 3rd of 35, https://wesandwoodward.com/prospects/michael-hage/

## The short answer

- **Expected outcome:** a middle-six NHL forward. The live number is an expected best season at the 39th percentile of NHL forwards, about 32 points per 82 games. A wider cut of the same comparison pool says 46th, about 36 points.
- **Ceiling:** a first-line scorer. One comparable path in four peaked at the 71st percentile or better (about 56 points per 82), one in ten at the 82nd or better (about 66 points). The best three (Mikael Granlund, William Karlsson, Tyler Toffoli) had seasons at a first-line center's rate.
- **Floor:** never a regular. 18 of his 50 closest paths (36%) never played half an NHL season. The wider cut says 29%.
- **Second-line center or better:** 30% to 50% depending on the read, about 40% in the middle. That counts anyone with at least one season at the scoring rate of the league's 64th center. Doing it three or more times: 16% to 36%.
- **First-line center:** 6% to 34% depending on the read, about 15% in the middle. That is the scoring rate of the 32nd center.
- **How sure:** the method is honest about averages and wide about individuals. Tested on all 1,236 forwards in the age-20 pool, its forecasts track results closely in groups (chart 3), but the correlation for a single player is 0.50. Players it rated like Hage ended up anywhere from out of the league to 90-point seasons.

One thing to settle before writing: the site's number on Hage went **down** when the list switched from last season to this one, even though he is scoring more. Details under "The wrinkle." It changes how hard the article can lean on the live figure.

## What a first-line and second-line center means here

Measured, not assumed. For each season, forwards who played half the games, centers ranked by points per game.

| Line | Who sets the bar | Points per game (2021-22 to 2025-26 average) | Per 82 | Percentile among all forwards |
|---|---|---|---|---|
| First-line center | 32nd center | 0.85 | 69 | 83rd |
| Second-line center | 64th center | 0.62 | 51 | 67th |
| Third-line center | 96th center | 0.47 | 38 | 50th |

The site's tier words line up loosely with this: "top-line" starts at the 73rd percentile and "above average" at the 50th, so a second-line center sits inside "above average" and a first-line center is well into "top-line."

Percentile to points, 2025-26 forwards: 27th = 26 per 82, 39th = 32, 43rd = 35, 50th = 38, 60th = 45, 71st = 56, 73rd = 57, 82nd = 66, 88th = 74, 95th = 89.

These are scoring thresholds. They say nothing about whether he stays at center. Chris Peters at FloHockey is "not 100% positive" he is a top-six center and has "long wondered" if he ends up on the wing; the numbers here cannot settle that. The NHL position labels for the comparable players are too unreliable to split centers from wingers (the feed lists Toffoli and Guentzel as centers).

## Three reads of the same player (chart 2)

| Read | Comparison group | Expected peak | Median | 75th pct | NHL regular | 2C season or better | 1C season | 3+ seasons at 2C |
|---|---|---|---|---|---|---|---|---|
| Live on the site | 50 closest at age 20 to this season (26 points in 14 games) | 39th | 43rd | 71st | 64% | 30% | 6% | 16% |
| Wider slice | all 93 age-20 forwards within 5 NHLe points per 84 of him | 46th | 53rd | 77th | 71% | 41% | 17% | 24% |
| Last season | 50 closest at age 19 to 52 points in 39, draft slot at quarter weight | 55th | 64th | 91st | 78% | 50% | 34% | 36% |

Two more for reference. If he cools to last year's rate the rest of the way (59 points in 39): expected 41st, 62% regulars, 32% a 2C season, 16% a 1C season. If draft slot still counted at quarter weight this season: expected 50th, 72% regulars, 48% and 16%.

## The wrinkle: he scored more and the number fell

Before he reached 10 games this season, the list ran on last year (52 in 39 at age 19) and would have put him at 55, second in the system behind Carter Bear (61). At 10 games it switched to this season (a 72-point pace at age 20) and he came out at 39, third behind Eddie Genborg (46).

Why:

1. **The age-20 pool is thinner at the top.** Of the 178 forwards from the 2008 to 2019 drafts who became top-line scorers, 113 were still outside the NHL at 19 and only 86 at 20. The best college players of that era (Larkin, Connor, Eichel, Keller) left after one season at 17 or 18, so they are not in the pool Hage is matched against. Staying a third year puts him next to players who were not ready earlier.
2. **None of the 50 closest are college players.** They are 30 AHL, 9 SHL, 4 KHL and 7 from other European leagues. A 20-year-old scoring 0.93 points per game in the AHL and one scoring 1.86 in the NCAA are the same player to the model. Among drafted college forwards at 20 from those classes, only Johnny Gaudreau's Hobey Baker year (33.9 NHLe per 84) beats Hage's 30.2. Three such seasons is too few to model on.
3. **Draft slot stops counting at draft+2.** That was a deliberate choice on Oct 6. For Hage it removes a 21st overall pick's prior exactly when the comparison pool gets harsher.
4. **Fifty neighbors is a thin slice.** The 50 nearest happen to be a weak draw: the bands on either side of him do better (30% top-line just below him, 36% across 0.35 to 0.42, against 20% for his 50).
5. **It is 14 games.** The switch to this season happens at 10.

None of this is a bug. Each rule is doing what it was written to do. Together they produce a result most readers will find backwards, in the article that sends them to the list.

Options, in the order I would take them:

- **A. Write it straight.** Use the live number, show the three reads, and make the fall part of the story: this is what staying a third year looks like to a model, and here is what it cannot see. No site change. The article works today.
- **B. Soften the switch.** Blend last season and this one by games played until the current line is a real sample (say 25 games), instead of a hard cut at 10. Changes every prospect's number a little; removes most of the cliff.
- **C. Widen the neighborhood or keep a sliver of draft slot at draft+2.** Either one moves Hage to the mid-40s to 50. More of a model revision; should be tested on the whole list first.

## Does the method hold up (chart 3)

Leave-one-out on every age-20 forward in the pool (1,236): forecast each from the other players, sort into fifths.

| Fifth | Forecast expected peak | Actual average peak | Forecast regulars | Actual regulars |
|---|---|---|---|---|
| Lowest | 1.7 | 2.5 | 8% | 11% |
| 2 | 4.8 | 6.1 | 15% | 17% |
| 3 | 8.7 | 6.7 | 24% | 20% |
| 4 | 18.1 | 19.2 | 37% | 38% |
| Highest | 35.5 | 35.0 | 60% | 59% |

The 71 players forecast between 33 and 45 (Hage's neighborhood): actual average peak 42nd percentile, 72% regulars, 45% above average, 23% top-line, 27% had a second-line center season, 13% a first-line center season. Player-level correlation between forecast and result: 0.50.

So the fair confidence statement: the odds are about right, and they are odds. About 7 in 10 that he is an NHL regular, about 4 in 10 that he has a second-line center season, about 1 in 6 a first-line one.

## The 50 closest paths (chart 1)

What a reader sees as "Closest paths at age 20" on his page is the first eight of these. Full list with best seasons is in `summary.json` under `site.rows`.

- First-line center scoring at their best (3): Mikael Granlund (67 in 77, 2017-18), William Karlsson (78 in 82, 2017-18), Tyler Toffoli (44 in 52, 2020-21).
- Second-line (12): Olofsson, Kapanen, Lehkonen, Cirelli, Barbashev, Bødker, Foligno, Sprong, Spooner, Tippett, Comtois, Bennett.
- Third-line (9) and depth (8): Connolly, Bärtschi, Pärssinen, Pirri, Markus Granlund, Janmark, Loktionov, Steel, and others.
- Never played half an NHL season (18): Pajuniemi, Söderblom (yes, Elmer), Pelletier, Ho-Sang, Denisenko, Benson, Boychuk, Merkley and ten more.

Anthony Cirelli is the comparable worth a paragraph: 72nd overall, 59 points in 80 at his best, a second-line center on Cup teams.

## College context (chart 4)

- 26 points (5-21-26) in 14 games, most in Division I, and first among 206 under-21 forwards by six points (EliteProspects, Nov 28). 99th percentile of college forwards born in 2006.
- Last season: 52 points in 39, tied for third in the country with Max Plante, who won the Hobey Baker and is 6th on this list.
- NHL-equivalent per 84: 25.8 last season, 30.2 this season. Larkin's one Michigan season at 18 was 23.1. Kyle Connor's at 18 was 30.4, Cole Caufield at 19 was 30.2, Gaudreau at 20 was 33.9.
- The catch is age. Larkin did it at 18 and left. Hage is matching Caufield's and Connor's rates two years older than Connor and one older than Caufield.

## The prospect list, for the second half of the piece

Where to send readers: https://wesandwoodward.com/prospects/ (the ranking) and https://wesandwoodward.com/prospects/michael-hage/ (his page).

How the ranking works, in four layers, each measured within position:

1. **League strength.** A published coefficient per league (hockeystats.com Network NHLe). A college point is worth 0.194 NHL points; an AHL point 0.389; an SHL point 0.566.
2. **Production for his age.** Points per game against players at the same position, born the same year, in the same league. Hage: 94th percentile last season, 99th so far this season.
3. **Comparable paths.** The 50 drafted players from 2008 to 2019 at the same position and age with the closest NHL-equivalent scoring, and where each one's best NHL season landed. This gives the expected peak, the ceiling (75th percentile of the 50) and the share who became regulars. Players who never stuck count as zero.
4. **Trajectory.** Change from the season before. Hage: +4.5 NHLe per 84.

Draft slot counts for half in the draft year, a quarter the year after, nothing from the third season on. Rank is by expected peak. The list runs on last season until a player has 10 games this season. It rebuilds every night.

What is on each prospect page: the Pipeline Rankings table (the player, two above, two below, with rank movement since Oct 6), Where he projects (the four tiles), Closest paths (eight named comparable players with draft slot, league, and NHL outcome), and every season line since his draft year.

Top 10 on Nov 28:

| Rank | Player | Pos | Age | League | Expected peak | Ceiling (75th) | Became regulars |
|---|---|---|---|---|---|---|---|
| 1 | Carter Bear | LW/C | 19 | AHL | 61 | 90, elite | 82% |
| 2 | Eddie Genborg | LW/RW | 19 | SHL | 46 | 84, top-line | 82% |
| 3 | Michael Hage | C | 20 | NCAA | 39 | 71, above average | 64% |
| 4 | Trey Augustine | G | 21 | AHL | 37 | 89, elite | 42% |
| 5 | J.P. Hurlbert | F | 18 | NCAA | 36 | 66, above average | 58% |
| 6 | Max Plante | C | 20 | NCAA | 31 | 52, above average | 76% |
| 7 | Jesse Kiiskinen | RW | 21 | AHL | 31 | 52, above average | 62% |
| 8 | Michal Pradel | G | 19 | USHL | 29 | 74, top-line | 42% |
| 9 | Michal Orsulak | G | 19 | WHL | 28 | 69, above average | 40% |
| 10 | Anton Johansson | D | 22 | SHL | 28 | 52, above average | 46% |

A hook for the list: the prospect the hockey world calls Detroit's best is third on it, and the reason why is the best explanation of how it works.

## Facts and quotes

- **Trade, Nov 22, 2026.** Detroit got Hage, Kirby Dach, Samuel Montembeault, Montreal's 2027 first (top-10 protected, becomes an unprotected 2028 first), a 2027 second, Montreal's 2029 first (top-10 protected, becomes an unprotected 2030 first) and a 2028 fourth. Montreal got Dylan Larkin, a 2027 third and a 2028 second. Source: Red Wings release.
- **Hage.** Born Apr 14, 2006, Mississauga per the team (the NHL feed says Oakville). 6-foot-1, 200 pounds per the team (187 in the NHL feed). Shoots right. 21st overall in 2024. Michigan: 34 in 33 as a freshman (Big Ten Rookie of the Year), 52 in 39 as a sophomore (Second-Team All-Big Ten), 26 in 14 as a junior. World Juniors 2026: bronze, led the tournament with 13 assists and 15 points in seven games, All-Star Team. USHL Chicago 2023-24: 75 in 54.
- **He plans to sign when Michigan's season ends.** "Yep. After, hopefully, we win a national championship." (NHL.com, Cotsonika, Nov 24.) Peters notes he could return for a senior year and reach free agency, which gives him leverage.
- **Naurato, Michigan coach:** "What Dylan's done, I think Michael Hage can do that."
- **Pacioretty:** "Offensively, I don't think you're going to find a better skill set outside of the NHL." He also said the next step is playing both sides of the puck.
- **Peters, FloHockey:** "projects as a potential top-six producer"; on pace for a rate "not seen since Johnny Gaudreau touched 80 points"; defensive detail "still not to the point of being a strength."
- **Small world:** Larkin skated with Michigan for two weeks in early November while suspended. Hage's linemate and housemate is Will Horcoff, son of the interim GM who made the trade. Hage wears 19 at Michigan, as Larkin did.
- Michigan was 11-2-0 and No. 2 at the time of the NHL.com story.

Sources: https://www.nhl.com/redwings/news/red-wings-acquire-michael-hage-kirby-dach-samuel-montembeault-conditional-first-round-selection-and-second-round-pick-in-2027-nhl-entry-draft-conditional-first-round-pick-in-2029-nhl-entry-draft-and-fourth-round-pick-in-2028-nhl-entry-draft-from-montreal-canadiens-in-exchange-for-dylan-larkin-third-round-pick-in-2027-nhl-entry-draft-and-second-round-pick-in-2028-nhl-entry-draft · https://www.nhl.com/news/michael-hage-had-ties-to-dylan-larkin-before-trade-between-red-wings-and-canadiens · https://www.flohockey.tv/articles/16457869-what-the-red-wings-are-getting-in-michael-hage

## Charts

`charts/c1_paths.svg` the 50 closest paths · `c2_reads.svg` three reads · `c3_calibration.svg` forecast against result · `c4_college.svg` college seasons. All frozen to the Nov 28 build. `sheet.png` is a preview of all four.

## Caveats and claims that will age

- Everything about this season rests on 14 games. The live number moves nightly; the charts do not.
- Outcomes are points per game. A center who drives play without scoring is undersold, in Hage's comparables and in the role thresholds alike.
- The comparison pool is drafted players from 2008 to 2019. Undrafted college scorers are not in it.
- "First-line center season" means one season at that rate, which is generous. The three-or-more column is the stricter test.
- His page's "Production, age-relative" tile shows last season's 94th percentile even though the page is built on this season; the 99th appears in the note below. Existing behavior, not changed.
- Only the college under-20 and under-21 forward tables were refreshed today. Every other league table on the site is still from Oct 21 because the nightly EliteProspects pull is blocked by Cloudflare. Current-season lines for all prospects stay fresh through the NHL feed.
