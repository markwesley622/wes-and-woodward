# Michael Hage: research brief

Built Nov 28, 2026, six days after the Larkin trade. Every projection number comes from the site's own prospect model (`pipeline/build_prospects.py`), opened up by `research/hage/analysis.py`. Rebuild with `python3 research/hage/analysis.py && python3 research/hage/make_charts.py`. Updated twice the same day: after the draft-slot change, then after the league-strength and two-season change (see "The wrinkle"). Full tables are in `out/summary.json`.

Hage is live on the list as of today: 2nd of 35, https://wesandwoodward.com/prospects/michael-hage/

## The short answer

- **Expected outcome:** a top-nine NHL forward who is more likely than not to score at an above-average rate. The live number is an expected best season at the 52nd percentile of NHL forwards, about 39 points per 82 games. The median comparable path peaked at the 64th, about 49 points.
- **Ceiling:** a first-line scorer. One comparable path in four peaked at the 82nd percentile or better (about 66 points per 82), one in ten at the 91st or better (about 79 points). Ten of the 50 had a season at a first-line center's rate, led by Johnny Gaudreau (115 points in 2021-22) and Jason Robertson (109 in 2022-23).
- **Floor:** never a regular. 10 of his 50 closest paths (20%) never played half an NHL season.
- **Second-line center or better:** 46% on the live read, 30% to 54% across the reads. That counts anyone with at least one season at the scoring rate of the league's 64th center. Doing it three or more times: 30%.
- **First-line center:** 20% on the live read, 6% to 36% across the reads. That is the scoring rate of the 32nd center. Three or more such seasons: 12%.
- **How sure:** the method is honest about averages and wide about individuals. Tested on all 1,236 forwards in the age-20 pool, its forecasts track results closely in groups (chart 3), but the correlation for a single player is about 0.54. Players it rated like Hage ended up anywhere from out of the league to 100-point seasons.

The live number was 39 this morning, 46 at midday and is 52 now. Two rule changes got it there, both chosen by backtest. Details under "The wrinkle."

## What a first-line and second-line center means here

Measured, not assumed. For each season, forwards who played half the games, centers ranked by points per game.

| Line | Who sets the bar | Points per game (2021-22 to 2025-26 average) | Per 82 | Percentile among all forwards |
|---|---|---|---|---|
| First-line center | 32nd center | 0.85 | 69 | 83rd |
| Second-line center | 64th center | 0.62 | 51 | 67th |
| Third-line center | 96th center | 0.47 | 38 | 50th |

The site's tier words line up loosely with this: "top-line" starts at the 73rd percentile and "above average" at the 50th, so a second-line center sits inside "above average" and a first-line center is well into "top-line."

Percentile to points, 2025-26 forwards: 27th = 26 per 82, 39th = 32, 46th = 37, 50th = 38, 52nd = 39, 56th = 42, 60th = 45, 64th = 49, 71st = 56, 77th = 60, 82nd = 66, 88th = 74, 91st = 79, 95th = 89.

These are scoring thresholds. They say nothing about whether he stays at center. Chris Peters at FloHockey is "not 100% positive" he is a top-six center and has "long wondered" if he ends up on the wing; the numbers here cannot settle that. The NHL position labels for the comparable players are too unreliable to split centers from wingers (the feed lists Toffoli and Guentzel as centers).

## Three reads of the same player (chart 2)

| Read | Comparison group | Expected peak | Median | 75th pct | NHL regular | 2C season or better | 1C season | 3+ seasons at 2C |
|---|---|---|---|---|---|---|---|---|
| Live on the site | 50 closest at age 20 on two seasons of scoring (this one counted double), league strength, draft slot at one-eighth weight | 52nd | 64th | 82nd | 80% | 46% | 20% | 30% |
| The rule before Nov 28 | 50 closest at age 20 on this season alone, any league, no draft slot | 39th | 43rd | 71st | 64% | 30% | 6% | 16% |
| Last season's read | 50 closest at age 19 to his sophomore year (52 in 39) with his freshman year behind it, draft slot at quarter weight | 56th | 68th | 89th | 88% | 54% | 36% | 40% |

Two more for reference. If he cools to last year's rate the rest of the way (59 points in 39): expected 49th, 76% regulars, 42% a 2C season. If the model ignored last season and used only these 14 games under the new rule: 54th, 82% and 48%, so the two-season blend costs him about two points today and protects him if he cools.

## The wrinkle: he scored more and the number fell

Before he reached 10 games this season, the list ran on last year (52 in 39 at age 19) and would have put him at 55. At 10 games it switched to this season (a 72-point pace at age 20) and he came out at 39.

Why it fell:

1. **The age-20 pool is thinner at the top.** Of the 178 forwards from the 2008 to 2019 drafts who became top-line scorers, 113 were still outside the NHL at 19 and only 86 at 20. The best college players of that era (Larkin, Connor, Eichel, Keller) left after one season at 17 or 18, so they are not in the pool Hage is matched against.
2. **Almost none of the closest paths are college players.** A 20-year-old scoring 0.93 points per game in the AHL and one scoring 1.86 in the NCAA are the same player to the model. Among drafted college forwards at 20 from those classes, only Johnny Gaudreau's Hobey Baker year (33.9 NHLe per 84) beats Hage's 30.2.
3. **Draft slot stopped counting at draft+2.** For Hage that removed a 21st overall pick's prior exactly when the comparison pool got harsher.
4. **It is 14 games.** The switch to this season happens at 10.

**First change on Nov 28: draft slot keeps one-eighth weight.** I tested it on every skater season in the comparison pool, 9,584 of them, forecasting each from the others (`research/hage/backtest.py`):

| Rule | Correlation, all skaters | Correlation at draft+2 | Error at draft+2 (RMSE) |
|---|---|---|---|
| Old: no draft slot from draft+2 | 0.529 | 0.492 | 22.8 |
| Wider neighborhood (75 or 100 instead of 50) | 0.531 | 0.492 | 22.8 |
| Draft slot kept at one-eighth weight from draft+2 | 0.538 | 0.529 | 22.3 |
| Draft slot kept at one-quarter weight | 0.533 | 0.517 | 22.4 |

Widening did nothing. Keeping a one-eighth weight on draft slot was the best of everything tried, so that shipped: 0.5 in the draft year, 0.25 the year after, 0.125 from then on, skaters only. Hage went from 39 to 46 and sat level with Eddie Genborg, behind him on a tiebreak.

**Second change on Nov 28: league strength and two seasons.** You said readers would not believe Genborg above Hage. The tie came from three things the model did to Hage: 40 of his 50 comparables were AHL players and one was a college player, last season's 52 points in 39 counted for nothing once he reached 10 games, and age is counted in whole years. Two fixes were tested and shipped (`backtest2.py`, `whatif.py`):

| Rule | Correlation, all skaters | Bear | Hage | Genborg |
|---|---|---|---|---|
| After the first change | 0.538 | 60.6 | 46.4 | 46.4 |
| + match on league strength | 0.549 | 56.3 | 49.7 | 42.9 |
| + two seasons of scoring, this one counted double (shipped) | 0.551 | 57.9 | 51.8 | 41.2 |

Skaters are now matched on (2 x this season + last season) / 3 and on league strength at half weight. Goalies already worked this way. Two honest notes for the piece:

- Hage's comparables are still 42 AHL seasons and only 4 college ones (Gaudreau, Compher, Bobby Brink, Henrik Borgström). League matching cannot invent college players who scored like him at 20. Of 308 drafted college forwards at that age, only Gaudreau outscored his current pace.
- League strength has to stay at half weight. At full weight the model reaches down to college players scoring half what he does and his number drops to 42.

Effect on the list: Bear 58, Hage 52, Genborg 41. Hage's share of comparables who became regulars went from 72% to 80%. Max Plante rose from 31 to 39 and J.P. Hurlbert from 36 to 39, both passing Trey Augustine. Jesse Kiiskinen slipped from 30 to 28 and Anton Johansson from 27 to 24. Goalies did not move.

He is now within four points of last season's read (56). The remaining gap is the thinner age-20 pool.

**If a player does not have two seasons.** He is matched on the one season he has. That is 285 of the 9,584 skater seasons in the pool (3%), nearly all of them the first season on file for a player. I tested filling the missing season with his age group's average and pulling the single season toward the average (`backtest3.py`): neither forecast better (0.550 and 0.551 against 0.551). No skater on today's list is in that position. The season before also has to be at least 10 games outside the NHL to count.

## Does the method hold up (chart 3)

Leave-one-out on every age-20 forward in the pool (1,236): forecast each from the other players, sort into fifths.

| Fifth | Forecast expected peak | Actual average peak | Forecast regulars | Actual regulars |
|---|---|---|---|---|
| Lowest | 1.5 | 2.3 | 6% | 6% |
| 2 | 3.4 | 2.0 | 14% | 11% |
| 3 | 9.9 | 10.3 | 26% | 27% |
| 4 | 19.6 | 16.4 | 42% | 36% |
| Highest | 38.7 | 38.5 | 66% | 64% |

The 68 players forecast between 46 and 58 (Hage's neighborhood): actual average peak 52nd percentile, 79% regulars, 57% above average, 37% top-line, 44% had a second-line center season, 19% a first-line center season.

So the fair confidence statement: the odds are about right, and they are odds. About 8 in 10 that he is an NHL regular, a little under half that he has a second-line center season, about 1 in 5 a first-line one.

## What else would raise the correlation

Shipped rule = 0.551. A plain regression on the same inputs gets 0.554, so points, age, league and draft slot are close to used up.

**International play (your idea, tested in `backtest3.py`).** World Juniors scoring already counts: it is blended into a season's NHL-equivalent rate by games, at a coefficient of 0.269. Hage's 15 points in 7 lifted last season from 21.7 to 25.8 per 84. What the model does not use is selection itself, and that is the real signal:

| Draft range | Played at the World Juniors, average peak | Did not, average peak |
|---|---|---|
| Picks 6-15 | 67th (97 players) | 42nd (13) |
| Picks 16-32 | 49th (138) | 28th (53) |
| Picks 33-64 | 32nd (177) | 17th (166) |
| Picks 65-120 | 21st (180) | 10th (414) |

| Change | Correlation |
|---|---|
| Shipped rule | 0.551 |
| World Juniors games count triple | 0.552 |
| World Juniors games left out | 0.549 |
| Match on whether he has played at the World Juniors | 0.554 |
| Match on whether he played there that season | 0.556 |

Matching on selection is the best single addition found so far. On today's list it would put Bear at 60, Hage at 55 and Genborg at 42, and lift Kiiskinen from 28 to 35. Not shipped. One thing to settle first: an 18-year-old who has not had his World Juniors yet (Hurlbert drops from 39 to 37) should not be marked down for it, so it should only apply from the season after a player's first eligible tournament. This season's tournament is in December, so "that season" cannot be used until January.

**Still untested, needing new data:** goals and primary assists split from secondary assists, even-strength scoring separate from the power play, share of team scoring, and a steadier outcome (best three seasons instead of the single best). Exact age in months was tested: it adds 0.001 and would cut Bear's lead on Hage from six points to four.

## The 50 closest paths (chart 1)

What a reader sees as "Closest paths at age 20" on his page is the first eight of these: Josh Norris, Beau Bennett, Johnny Gaudreau, Zach Boychuk, Sven Bärtschi, Markus Granlund, Maxime Comtois, Mikkel Bødker. Full list with best seasons is in `summary.json` under `site.rows`. 42 of the 50 are AHL seasons, 4 are college, and 44 were picked in the first two rounds.

- First-line center scoring at their best (10): Johnny Gaudreau (115 in 82, 2021-22), Jason Robertson (109 in 82, 2022-23), Nazem Kadri (87 in 71), William Karlsson, Jordan Kyrou, Mikael Granlund, Teuvo Teräväinen, Jason Zucker, Tyler Toffoli, Drake Batherson.
- Second-line (13): Norris, Bennett, Comtois, Bødker, Sprong, Roslovic, Vrána, Palmieri, Compher, Kapanen, Lehterä, Barbashev, Cirelli.
- Third-line and depth (17): Bärtschi, Markus Granlund, Connolly, Brink, Frost, Pirri, Steel, Borgström and others.
- Never played half an NHL season (10): Boychuk, Dano, Denisenko, Pelletier, Benson, Merkley, Filatov, Rychel, Ho-Sang, Khokhlachyov.

Two worth a paragraph. Nazem Kadri was a top-10 pick who spent his age-20 season in the AHL and did not have his 87-point year until he was 31. J.T. Compher, a current Red Wing, is one of the four college players in the 50: 27.0 NHLe per 84 at Michigan at the same age, 48 points at his NHL best.

## College context (chart 4)

- 26 points (5-21-26) in 14 games, most in Division I, and first among 206 under-21 forwards by six points (EliteProspects, Nov 28). 99th percentile of college forwards born in 2006.
- Last season: 52 points in 39, tied for third in the country with Max Plante, who won the Hobey Baker and is 5th on this list.
- NHL-equivalent per 84: 25.8 last season, 30.2 this season. Larkin's one Michigan season at 18 was 23.1. Kyle Connor's at 18 was 30.4, Cole Caufield at 19 was 30.2, Gaudreau at 20 was 33.9.
- The catch is age. Larkin did it at 18 and left. Hage is matching Caufield's and Connor's rates two years older than Connor and one older than Caufield.

## The prospect list, for the second half of the piece

Where to send readers: https://wesandwoodward.com/prospects/ (the ranking) and https://wesandwoodward.com/prospects/michael-hage/ (his page).

How the ranking works, in four layers, each measured within position:

1. **League strength.** A published coefficient per league (hockeystats.com Network NHLe). A college point is worth 0.194 NHL points; an AHL point 0.389; an SHL point 0.566.
2. **Production for his age.** Points per game against players at the same position, born the same year, in the same league. Hage: 94th percentile last season, 99th so far this season.
3. **Comparable paths.** The 50 drafted players from 2008 to 2019 at the same position and age with the closest NHL-equivalent scoring over two seasons (this one counted double), from leagues of similar strength first, and where each one's best NHL season landed. This gives the expected peak, the ceiling (75th percentile of the 50) and the share who became regulars. Players who never stuck count as zero.
4. **Trajectory.** Change from the season before. Hage: +4.5 NHLe per 84.

Draft slot counts for half in the draft year, a quarter the year after, an eighth from the third season on. Rank is by expected peak. The list runs on last season until a player has 10 games this season. It rebuilds every night.

What is on each prospect page: the Pipeline Rankings table (the player, two above, two below, with rank movement since Oct 6), Where he projects (the four tiles), Closest paths (eight named comparable players with draft slot, league, and NHL outcome), and every season line since his draft year.

Top 10 on Nov 28:

| Rank | Player | Pos | Age | League | Expected peak | Ceiling (75th) | Became regulars |
|---|---|---|---|---|---|---|---|
| 1 | Carter Bear | LW/C | 19 | AHL | 58 | 84, top-line | 82% |
| 2 | Michael Hage | C | 20 | NCAA | 52 | 82, top-line | 80% |
| 3 | Eddie Genborg | LW/RW | 19 | SHL | 41 | 76, top-line | 76% |
| 4 | J.P. Hurlbert | F | 18 | NCAA | 39 | 79, top-line | 64% |
| 5 | Max Plante | C | 20 | NCAA | 39 | 81, top-line | 76% |
| 6 | Trey Augustine | G | 21 | NCAA | 37 | 89, elite | 42% |
| 7 | Michal Pradel | G | 19 | USHL | 29 | 74, top-line | 42% |
| 8 | Jesse Kiiskinen | RW | 21 | AHL | 28 | 48, below average | 62% |
| 9 | Michal Orsulak | G | 19 | WHL | 28 | 69, above average | 40% |
| 10 | Anton Johansson | D | 22 | SHL | 24 | 37, below average | 34% |

A hook for the list: the prospect the hockey world calls Detroit's best is second on it, six points behind a 19-year-old scoring a point a game in the AHL, and the reason why is the best explanation of how it works.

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
