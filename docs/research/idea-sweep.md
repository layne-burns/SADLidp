# Idea sweep (2026-12-24): what could make the model more precise

Owner request, 2026-12-24: "look for even more ideas we may be missing ... leave as few stones unturned as
possible in trying to improve the model."

**Nothing in this file changes a number in force.** `docs/eval-protocol.md` allows that only at a checkpoint.
The candidates that earned a place are listed in §8 for the season-end checkpoint.

## How the work was done

- **Ideas.** Thirteen independent readers, each with one angle (combining forecasts, uncertainty, offense, IDP,
  kickers and defenses, decisions, sources, markets and crowds, timing, an own projection, evaluation method, a red
  team, the published literature), produced about 160 ideas. Merged, they are the 111 in §9.
- **History.** New archives were collected slowly (one request at a time with pauses, far below each site's
  limits): FantasyPros expert ranks 2021–2026 (a Friday copy for every week; ranks close to kickoff for 2023–2026),
  nflverse injuries, snaps, rosters and game lines, ESPN projections 2021–2026, crowd numbers from Sleeper and ESPN,
  and an NFL.com projection archive. Sleeper's projections and results 2021–2026 were already in use.
- **Tests.** Ten test packages. Each was planned before its results were computed, then recomputed from scratch by
  a second analyst whose only job was to refute it. **Verified** means the second analyst reproduced the number.
  **Downgraded** means only a weaker claim survived; the weaker claim is the one written here.
- **Two more tests** (§4 ESPN, §5 betting lines) were run by one analyst only, because the budget ran short.
  They are marked "one analyst" and deserve less trust.
- **Units.** The week is the unit of evidence. "±" is two standard errors across weeks. Anything fitted is fitted
  on other seasons than the one it is scored on. Two methods are always scored on the same rows.
- **Two limits on every archive number.** Sleeper's archive keeps only players who played and behaves like the
  projection about an hour before kickoff, so every result is conditional on playing. The Friday expert ranks are
  1.5 to 3.5 days old at kickoff.

## 1. The short version, largest measured effect first

| # | Finding | Size | Evidence |
|---|---|---|---|
| 1 | A fresh page on game day matters more than any formula change. The Sunday-morning sync **did not run in weeks 9–14**: GitHub started only 2 to 5 of the 13 scheduled runs on those Sundays, none inside the window (§2). | A list two days old costs 1.6 ± 0.6 points per roster-week on real Crooked rosters; a day-old list about 0.6. | Verified; the cause is from the Actions run list (one analyst). |
| 2 | A week is mostly luck. | One projected point is about 1.3 (Crooked) or 1.0 (SADL) percentage points of win probability. The best lineup in hindsight is 12 (Crooked) to 30 (SADL) points above the projection's lineup. | One analyst, registered (§3). |
| 3 | Streaming a defense pays; streaming a kicker cannot be shown to. | The best available defense scores 2.1 ± 1.3 above a random available one, whichever sensible rule picks it. Kicker picks are not told apart from random ones. | Verified. |
| 4 | The 60:40 blend of projection and expert rank is right, and small. | +0.0086 ± 0.0031 rank correlation over Sleeper alone, all six seasons; about +0.2 points per roster-week. No other weight beats 0.6. | Verified. |
| 5 | An injury tag has a measurable meaning the model does not use. | Questionable starters play 56% / 79% / 89% of the time after no / limited / full last practice. A Questionable flex player who plays scores 0.8 ± 0.4 below his projection. | Verified (§5). |
| 6 | Two new voices carry a small, real signal. | Betting line for defenses: +0.016 ± 0.012. ESPN as a second flex projection: +0.004 ± 0.002. Neither is visible in points. | One analyst (§4, §5). |
| 7 | The weekly kicker and defense weights in force (0.70 and 0.43) are noise. | No kicker weight from 0.0 to 0.8 can be told apart on six seasons; defense 0.43 against 0.60: −0.006 ± 0.005. | Verified. |
| 8 | Some stated odds run high. | Free agents flagged at 60% against rostered SADL defensive starters won about half the time (Sleeper-only numbers). DB pairs and kickers run a few points high. | Downgraded or unregistered: re-test on the model's own frozen numbers (§6). |
| 9 | Tested, no effect, no change. | Expert disagreement, percent rostered, a history-based rank-to-points curve, calibration lines, per-position IDP weights, experts against Sleeper for QBs, kicker lines and roof, the NFL.com archive. | Verified, except kicker lines (one analyst) and NFL.com (one analyst). |

## 2. Operations: the page on game day

**What it is worth (verified).** Expert flex lists improve steadily up to the last one before kickoff (+0.010 ±
0.003 over the list two days earlier, every season). At startable ranks 3.6% of the players on the two-day-old list
do not play, against 1.3% on the last list. On 2026 Crooked rosters, following the older list costs 1.6 ± 0.6 points
per roster-week, mostly by starting players who sit. An owner who strikes absent players himself loses at most about
0.6 ± 0.4. A look after the inactive lists is worth about 0.4 ± 0.3 more to someone following the page blindly and
about nothing to an owner who already checks his starters. Kickers gain nothing from waiting. In the model's own
frozen IDP numbers (weeks 6–15), about 8% of listed players did not play whether the last sync was 2 or 48 hours
before kickoff, and about 1.4% when it fell inside the last 90 minutes.

**What happened (GitHub's run list for the `sync` workflow, read 2026-12-24).** The schedule asks for 13 runs on a
Sunday. The window is 4 hours to 15 minutes before the first Sunday kickoff.

| Week | Sunday | Window (UTC) | Runs GitHub started | Started inside the window |
|---|---|---|---|---|
| 6 | 10-18 | 09:30–13:15 | 7 of 13 | 11:00 (synced) |
| 7 | 10-25 | 09:30–13:15 | 7 of 13 | 11:22 (synced) |
| 8 | 11-01 | 14:00–17:45 | 5 of 13 | 16:48 (synced) |
| 9 | 11-08 | 10:30–14:15 | 5 of 13 | none |
| 10 | 11-15 | 10:30–14:15 | 4 of 13 | none |
| 11 | 11-22 | 14:00–17:45 | 4 of 13 | none |
| 12 | 11-29 | 14:00–17:45 | 3 of 13 | none |
| 13 | 12-06 | 14:00–17:45 | 4 of 13 | none |
| 14 | 12-13 | 14:00–17:45 | 2 of 13 | none |
| 15 | 12-20 | 14:00–17:45 | 6 of 13 | 15:41 (synced) |

Every run that started succeeded; most took 15 to 25 seconds because the gate found nothing due. The runs that did
start were hours late and at irregular times. So the cause is GitHub not starting most scheduled runs (its schedule
is "best effort"), not the gate's code and not failed syncs. Two further facts:

- **More schedule lines are not a demonstrated fix.** Thirteen Sunday slots produced 2 to 7 starts.
- **A design gap on Sundays with an early international game** (weeks 6, 7, 9, 10): the window follows the *first*
  Sunday kickoff, so it closes at 09:15 ET, more than two hours before the inactive lists of the main 13:00 slate.
  Runs that started at 11:40 ET (week 9) and 11:19 ET (week 10) were ignored for that reason.

**Recommended, not built here** (none is a model number, so the checkpoint rule does not bind them):
1. Until something better exists: on a game day, press *Run workflow* (Actions, `sync`) after the inactive list for
   the slot that matters, about 90 minutes before its kickoff. A manual run always syncs.
2. A trigger from outside GitHub's schedule for those presses. This is the owner's call (`docs/status.md`).
3. One window per kickoff slot (opens with the inactive list, closes at kickoff), so a late run still catches up
   and international Sundays are covered.
4. A line on the page, computed in the browser: "these numbers are N hours old; next kickoff in M hours."

## 3. What a point is worth (one analyst, registered; 2026 weeks 1–15, every roster in both leagues)

| Measurement | Crooked | SADL |
|---|---|---|
| Spread of (result − projected margin) of a matchup | about 30 points | about 38 points |
| Win probability bought by one projected point | 1.3 percentage points | 1.0 |
| Projection's best lineup − the lineup the manager set | +0.66 ± 1.37 | +1.96 ± 1.85 |
| The same for the owner's roster (one roster: not evidence) | +2.6 (SE 1.9) | −4.5 (SE 3.0) |
| Best lineup in hindsight − projection's best lineup | +11.7 | +29.5 |
| Points lost to starters who did not play, per roster-week | 0.08–0.30 across the league; the owner: 0 | |

The projected favourite won 61.9% of 176 matchups. As a probability forecast the projected margin did **not** beat
a coin flip by the registered margin (Brier skill +0.013 ± 0.028). Read every "points per roster-week" in this file
against this scale: +0.2 points is a quarter of a percentage point of win probability.

## 4. Blends and sources

| Group | Question | Result | Verdict |
|---|---|---|---|
| Flex | Blend 0.6/0.4 against Sleeper alone, best 150 | +0.0086 ± 0.0031, 94 weeks, every season (+0.005 to +0.009 depending on how the pool is chosen) | Verified. Keep. |
| Flex | Best weight chosen without the season it is scored on | 0.6 on Friday ranks, 0.5 on fresh ranks; neither beats 0.6 by 2 SE | Verified. Keep 0.6. |
| Flex | Waiver-depth players | About +0.025 by rostership (+0.015 to +0.04 by how the band is cut) | Downgraded. The blend earns most of its keep here. |
| Flex | Real Crooked lineups, blend − Sleeper | −0.06 ± 0.66 points per roster-week | Verified null: one season cannot see +0.2. |
| Flex | Full-PPR rank pages for a half-PPR league | 0.0000 ± 0.0010 | Verified. No issue. |
| Flex | **ESPN as a second projection** (0.6 × mean(Sleeper, ESPN) + 0.4 × experts − blend now; same rows) | **+0.0036 ± 0.0019** (t 3.8; 2022 flat, the other five seasons ahead). Mean of the two projections − Sleeper: +0.0087 ± 0.0034. Best 24 by each score: −1.2 ± 2.5 points a week. | One analyst. Real, about half the experts' own contribution, invisible in points. Candidate (§8). |
| QB | Experts against Sleeper on the same quarterbacks | +0.002 ± 0.016. An earlier first look (0.48 against 0.35) was wrong: it scored the experts on more rows. | Verified null. |
| QB | Blend near kickoff; spread | +0.012 (t 2.5–2.9, secondary); swing² = 23.7 + 1.85 × value (held-out ratio 0.989 ± 0.029); 60% needs about a 3-point gap | Verified. A QB tab is specified (§8), not built. A START would have fired once in 180 Crooked roster-weeks. |
| IDP | Sleeper + FantasyPros (ESPN has no IDP history) | Waiver-depth gain +0.03 to +0.10 depending on the pool; one weight per position adds +0.0015 ± 0.0017 | Downgraded; no per-position split. |
| IDP | Six-season least-squares share for Sleeper | LB 0.41, DL 0.66, DB 0.67, same order every season | Verified as a description. Candidate priors for 2027. |
| K | Any weight | Signal about 0.11; blend − Sleeper +0.011 ± 0.014, zero without 2024; weights 0.0–0.8 indistinguishable | Verified. The weekly 0.70 is noise. |
| DEF | Expert list on top of Sleeper; 0.43 against 0.60 | −0.001 ± 0.009; −0.006 ± 0.005 (all six seasons negative) | Verified: "probably slightly worse". Freeze at 0.60 (§8). |
| All | The rank-to-points rule against a curve from history | Curve worse on flex (+0.093 ± 0.031 mean absolute error); inside the blend +0.0007 ± 0.0022 | Verified. Keep the rule. |
| All | Percent rostered as a voice | Flex about +0.02 with a fair control; weekly change +0.004 ± 0.014; no benefit in waiver lists | Downgraded. Not used. Useful only to rebuild a waiver pool in backtests: owned under 15% matches a Crooked-depth pool. |
| All | NFL.com projection archive | Only 12 of 86 weeks are provably pre-game copies; in the rest the stored "projection" correlates 0.73–0.87 with results. On the 12 clean weeks it is slightly worse than Sleeper and the average is no better. | One analyst. Rejected as history. |
| IDP | ESPN IDP history | ESPN returns defensive players for the current week only | Blocked. |

ESPN for QB, K and DEF (2025–26, an unregistered look): QB 0.261 against Sleeper's 0.300, average −0.004 ± 0.022;
K and DEF level. Nothing to pursue. ESPN's stored numbers are at Sleeper's level in every season (0.46–0.53 for
flex), which a rewritten archive would not be, but that is a screen, not proof. Pre-game copies of weeks 16 and 17
were saved today to settle it after the games.

## 5. Signals

| Signal | Result | Verdict |
|---|---|---|
| **Defense: the opponent's implied points** (closing line; least squares on other seasons) | Projection + line − projection: **+0.016 ± 0.012** (t 2.6; five of six seasons). Inside the blend +0.014 ± 0.009 (six of six). The line alone orders defenses as well as Sleeper's projection. Best pick +0.1 ± 1.0 points; best streaming pick +0.9 ± 1.2. | One analyst; closing lines are the best case. Supported for ordering, not shown in points. Candidate (§8). |
| Kicker: own team's implied points and an indoor game | +0.022 ± 0.024 (t 1.8; four of six seasons) | One analyst. Not supported, as in the ledger's earlier screen. |
| **Chance to play** from the final injury report | Out and Doubtful: 0. Questionable: 67% of all listed players (66–70% every season); starters 56% / 79% / 89% after no / limited / full last practice, and the same rates reappeared in 2025 and 2026. Brier 0.076 against 0.103 for what the model implies now. | Verified. The DB-only rows are not validated. A starter back from two or more missed weeks plays less (about 0.61 when limited). |
| Questionable and playing (flex) | −0.80 ± 0.39 against the last-hour projection, six of six seasons, clearly only for WR | Verified as a fact. No lineup gain shown (+0.23 ± 0.26 on Crooked). |
| IDP first game back from a missed game | −1.6 ± 0.8 against Sleeper, continuing into the second game back; not visible against the model's own number (ten weeks) | Verified, suggestive only. Shadow flag. |
| IDP at home | −0.3 to −0.4 against Sleeper; does not improve ordering | Verified, suggestive only. |
| A calibration line per position | Flex passes on absolute error (−0.041 ± 0.006) but gains nothing on squared error and cannot reorder a position | Verified. No change. |
| Top of the board | The six best-projected DBs score 3.0 ± 0.6 below Sleeper's projection, LBs 1.8 ± 0.7, kickers 1.0 ± 0.4. The blend repairs LB (slope 0.86 ± 0.21); DB is still low (0.46 ± 0.43). | Verified for Sleeper. For the blend: ten weeks, unplanned. Belongs with the odds checks. |
| Expert disagreement | Does not predict the size of a miss near kickoff (−0.007 ± 0.019), no upside or bust signal, no change in pair odds | Verified null. σ_μ is agreement, not accuracy. One thin lead: a Questionable player the experts split on sat about 28% against 13%. |
| Rookies, Thursday games, home, bye (flex) | t between 1.9 and 2.2 among ten lines looked at | What ten lines give by luck. No change. |

## 6. Odds and ranges

- **Free agents against rostered starters.** With Sleeper-only numbers, pairs flagged at 60% or more against a
  rostered SADL defensive starter won about half the time against 63% stated. It is not shown for the top pick,
  for Crooked, or for the model's own numbers. Downgraded: keep 0.6, re-test on frozen μ (§8). Nothing below 0.6
  pays either.
- **Defense.** The single 5.7 is right on average; the spread grows with the rating (variance about 12.6 + 3.0 ×
  value). A 2–3 point gap wins 64.3 ± 2.2%.
- **Kicker.** Flat at about 4.95. 60% needs about a 2.5-point gap. A hint (unregistered, t −2.2) that kicker odds
  run about 3 points of probability high.
- **DB.** The model's stated odds for DB pairs sit above what happened in every gap bin (for example 0.548 ± 0.051
  against 0.599 stated at 2–3 points); each bin is inside 2 SE.
- **Measured by one idea author only, not re-checked:** an odds slope per position (FLEX 1.10, DL 0.90, LB 0.65,
  DB 0.50, K 0.55, DEF 1.05), and that players Sleeper declines to project but the model values at 8 or more played
  49% of the time.

## 7. Waivers on real rosters (verified)

"Take the best projected free agent whenever he is projected above your starter" gained +0.8 ± 2.5 points per
roster-week at K and DEF in Crooked and +1.8 ± 5.7 across four SADL slots: not distinguishable from zero in one
season. In hindsight one perfect pickup a week was worth about 4 points more than perfect start/sit (16.8 against
12.6), but a projection captures 1.7 ± 2.2 of it. That says where the luck sits, not that waivers can be exploited.

## 8. Agenda for the season-end checkpoint

Registered here. No change before the checkpoint; each needs the protocol's bar on the model's own frozen record
unless it says "shadow".

1. **K and DEF weights.** Stop the weekly update and fix both at the 0.60 prior.
2. **IDP priors for 2027.** Test "LB's Sleeper share 0.2 below DL and DB" on the frozen record.
3. **Free agents against rostered starters.** Realized win share minus mean stated odds for issued and would-be
   START pairs on frozen μ; shrink only at |t| ≥ 2.5.
4. **Odds by position.** Stated against realized by gap bin, DB and K first.
5. **Chance to play.** Show 0.56 / 0.79 / 0.89 for a Questionable player by last practice (0.76 when it is unknown)
   on syncs after the final report (Friday 16:00 ET), and multiply a Questionable free agent's START odds by it. Do
   not use it Tuesday to Thursday, and not the DB-only rows.
6. **Defense: the betting line as a third voice.** Shadow from week 1 of 2027. The nflverse game file carries the
   spread and total for coming games, so no key is needed.
7. **ESPN as a second flex projection.** Shadow, after its archive is proven with the week 16–17 copies.
8. **A QB tab for Crooked.** Sources `sleeper_qb` and `fp_qb`, α 0.6, swing² = 23.7 + 1.85 × value, range ± 0.85,
   the existing 0.6 rule.
9. **Defense spread that grows with the rating** (12.6 + 3.0 × value against 5.7²): a range check like FX1.
10. **Shadow flags, graded through 2027:** IDP first game back (−1.6), Questionable flex (−0.8).
11. **The week-13 checkpoint.** The review of the docs found no recorded result for the checks registered for
    2026-12-15. Run them with the season-end ones.

## 9. Every idea and where it stands

Status words: **verified** (two analysts), **downgraded** (the weaker claim survived), **one analyst**, **author
only** (measured by the idea's author, not re-checked), **by hand** (done once for this week), **not built**,
**not tested**, **blocked**, **rejected**. Priority 1 is the idea list's own highest.

| Priority | Area | Idea | Status | Note |
|---|---|---|---|---|
| 1 | ALL | Chance-to-play table from game status x last practice | verified | Holds out of sample (§5). Not built; agenda 5. |
| 1 | PROCESS | A sync after each inactive list, for every kickoff slot (press list until built) | not built | Worth about 0.4 ± 0.3 to a blind follower, nothing to an owner who checks (§2). |
| 1 | ALL | Read injury status from the projection rows fetched at every sync | not built | Needed for the chance-to-play table. |
| 1 | PROCESS | Staleness warning tied to kickoffs, computed in the browser | not built | Recommended (§2). |
| 1 | ALL | Flag players Sleeper declines to project | author only | Such players valued at 8+ played 49% of the time. |
| 1 | ALL | Guarantee a FantasyPros read in the last hours before each slate | verified | Fresh ranks beat two-day-old ones by 0.010 ± 0.003 (§2). Not built. |
| 1 | PROCESS | Name dead roster spots and their best use in the last two weeks | by hand | Crooked week 16: two roster spots with no projection in either remaining week. |
| 1 | FLEX | Make a failed or thin FLEX stage loud, and check its first live run | not built | Flex has not yet run in Actions; its first live run needs a look. |
| 2 | PROCESS | Find why six Sunday syncs vanished; offline gate; more slots | one analyst | Cause found: GitHub started 2-5 of 13 scheduled runs on those Sundays (§2). Fix not built. |
| 2 | PROCESS | Freeze the K, DEF and FLEX projection:ranking split; stop weekly updates | verified | K and DEF weekly weights are noise (§4). Agenda 1. |
| 2 | ALL | Threshold by cost: show free sub-60% swaps, keep 60% for costly moves | downgraded | Nothing below 0.6 paid for free agents (§6). No change. |
| 2 | ALL | One odds slope per position so a shown 60% is a real 60% | author only | Slopes in §6; DB and K hints agree. Agenda 4. |
| 2 | IDP | Cut the LB snap-share coefficient (5.5) to what the blend supports | not tested | Needs the snap term refitted on the blend. |
| 2 | ALL | Matchup card: win odds now, and late-week choices given the live margin | one analyst | The scale is measured (§3). The card is not built. |
| 2 | QB | QB board for Crooked from Sleeper projection plus FantasyPros QB ranks | verified | Experts add nothing over Sleeper alone; blend +0.012 near kickoff (§4). Agenda 8. |
| 2 | FLEX | Wait-or-pivot rule for the owner's Questionable starters | verified | The table gives the rule; worth about nothing once inactives are known (§5). |
| 2 | PROCESS | Pre-kickoff checklist; latest kickoff goes in FLEX | not tested | Costs nothing and cannot hurt: put the latest kickoff in FLEX. |
| 2 | PROCESS | SADL FAAB endgame: public budgets give a sure-win bid | not tested |  |
| 2 | ALL | 'Vanished from the FantasyPros list' as a will-not-play flag | not tested | Related: 3.6% against 1.3% absentees on old and fresh lists (§2). |
| 2 | PROCESS | Run the week-13 registered checks as code, on schedule | not built | The week-13 checks were not run (agenda 11). |
| 2 | PROCESS | Log every sync: numbers, flags, practice status, pools, rosters, lines | not built |  |
| 2 | PROCESS | Snapshot now, re-pull after: prove the offense, QB, K and DEF archives | by hand | Pre-game copies of weeks 16 and 17 saved; the comparison waits for the games. |
| 2 | PROCESS | Standing multi-season backtest harness on the blend's misses | not built | The loaders and scoring kit used here are a start (`26-crooked`, `research/scripts/tools`). |
| 3 | ALL | Show what a move is worth: real points and matchup win chance | not built | The conversion is in §3. |
| 3 | ALL | Stop showing '+/- disagreement' as accuracy; tiers by calibrated odds | verified | Disagreement does not predict miss size (§5). Relabel not built. |
| 3 | ALL | Winner's-curse correction for the top of a list and the displayed pick | downgraded | Seen for SADL IDP free agents on Sleeper-only numbers (§6). Agenda 3. |
| 3 | ALL | Chance-to-play inside the odds, and grade sat players as misses not void | not built | Agenda 5. |
| 3 | PROCESS | Grade the odds on all 24 rosters, and give Crooked a scoreboard | not built | §3 is a first pass on all 24 rosters. |
| 3 | PROCESS | Lineup grader: page vs the lineup set vs hindsight, both leagues | one analyst | §3 measured it once; not built into the model. |
| 3 | ALL | Haircut for Questionable players who do play | verified | -0.8 ± 0.4 for flex, no lineup gain shown (§5). Agenda 10. |
| 3 | ALL | Rest flag for teams with nothing to play for (weeks 17-18) | not tested |  |
| 3 | IDP | Shrink projected big-play points for LBs, stat by stat | not tested | Top LB projections run 1.8 high on Sleeper; the blend repairs most of it (§5). |
| 3 | IDP | DL matchup: show it now, settle the formula at season end | not tested |  |
| 3 | IDP | Injury-exit exception in the snap term | not tested |  |
| 3 | DEF | DEF: a betting-line voice (opponent implied total) as a third source | one analyst | +0.016 ± 0.012 in ordering, not shown in points (§5). Agenda 6. |
| 3 | DEF | Backup-quarterback term or heads-up for DEF | not tested |  |
| 3 | DEF | Next-week DEF board (stream one week early) | by hand | Computed for week 17 this once. |
| 3 | DEF | Stash week-17 K/DEF before they lock (two-week plan with $0 FAAB) | by hand | Checked for the owner's Crooked roster: no upgrade available. |
| 3 | PROCESS | Sweep free agents right after the waiver run | not tested |  |
| 3 | ALL | Opponent view: free agents that would upgrade this week's opponent | not tested |  |
| 3 | FLEX | Skewed, history-based odds for fixed-number questions | not tested |  |
| 3 | FLEX | QB-switch week flag for wide receivers | not tested |  |
| 3 | FLEX | Wind flag (15+ mph) for QBs and pass catchers | not tested | Needs a weather source. |
| 3 | PROCESS | Re-estimate every split on kickoff-time expert ranks, not Friday ranks | verified | On fresh ranks the best flex weight is 0.5, not better than 0.6 by 2 SE (§4). |
| 3 | FLEX | ESPN as a second projection for FLEX, D/ST and QB | one analyst | Flex +0.0036 ± 0.0019; QB, K, DEF nothing (§4). Agenda 7. |
| 3 | IDP | Probe ESPN for 2021-25 IDP weekly projections | blocked | ESPN returns defensive players for the current week only. |
| 3 | PROCESS | Shadow lane: store archive-less sources at weight zero from now | not built |  |
| 3 | IDP | Per-position Sleeper:ESPN share for IDP | blocked | No ESPN IDP history. |
| 3 | IDP | IDP role disputes: lean to ESPN when Sleeper and ESPN split by 6+ | blocked | No ESPN IDP history. |
| 3 | ALL | Fixed multi-season split per group, including LB about 0.36 | downgraded | One weight per position adds +0.0015 ± 0.0017; shares LB 0.41, DL 0.66, DB 0.67 (§4). Agenda 2. |
| 3 | PROCESS | A stronger archive baseline for testing IDP ideas | not built |  |
| 3 | PROCESS | 'As shown' grading that counts players who sat as zero | not built |  |
| 3 | PROCESS | Grade on available players and pick value | not built | Used in these tests (best-k picks, pair win rates). |
| 3 | PROCESS | Pair win rate as the headline; never test 'points gained' directly | not built | Used in these tests. |
| 3 | PROCESS | Minimum-detectable-effect line on every registered test | not built |  |
| 3 | PROCESS | Test registry with false-discovery control and a by-season sign rule | not built | A by-season sign rule was used in these tests. |
| 3 | PROCESS | Judge archives by an equivalence margin, not '99% identical' | not built |  |
| 3 | PROCESS | Refit every fitted coefficient leaving one season out; publish the spread | not built | Every fit in these tests left one season out. |
| 4 | K | Kicker roof and game-line voice (shadow; roof as a tie-break) | one analyst | +0.022 ± 0.024, four of six seasons: not supported (§5). |
| 4 | K | Wind and cold heads-up for kickers and DEF (display, not mu) | author only | Wind for kickers: -0.26 (SE 0.44), nothing. |
| 4 | DEF | DEF: opposing offence's sacks-allowed rate (team or starting QB) | not tested |  |
| 4 | DEF | Short-rest check for DEF | not tested |  |
| 4 | DEF | Show a DEF floor-ceiling; keep the single 5.7 | verified | 5.7 is right on average; the spread grows with the rating (§6). Agenda 9. |
| 4 | ALL | Wider odds for weeks 16-18 | not tested |  |
| 4 | IDP | Floors and ceilings that depend on how high the projection is | not tested | Found for QB and DEF (§4, §6); not tested for IDP. |
| 4 | PROCESS | Grade ranges with pinball loss and odds with Brier on decision pairs | not built |  |
| 4 | ALL | Fit how much source disagreement should widen the range | verified | Null: disagreement should not widen the range (§5). |
| 4 | PROCESS | Shrink each weight by its own standard error, not a fixed four weeks | not tested |  |
| 4 | IDP | Use FantasyPros' stored expert spread to set its weight per IDP player | verified | Null by the expert-disagreement tests (§5). |
| 4 | FLEX | Flex split that differs by depth (and by expert agreement) | not tested | The blend gains more at waiver depth (§4); a split rule was not tested. |
| 4 | FLEX | Position-specific flex split (WR lower than RB) | not tested | The gain is mostly WR (+0.012 ± 0.005). |
| 4 | FLEX | Last-game snap share as a flex form term (WR, TE) | not tested |  |
| 4 | FLEX | Teammate-out alert without a number change | not tested |  |
| 4 | FLEX | Player-level spread at equal projection | not tested |  |
| 4 | ALL | First game back after missed games | verified | IDP -1.6 ± 0.8 against Sleeper, not seen against the blend; flex null (§5). Agenda 10. |
| 4 | IDP | Next man up when a starter is ruled Out | not tested |  |
| 4 | IDP | Compare dual-eligible players in every slot they can fill | not tested |  |
| 4 | IDP | DL only: wider form term fitted on six seasons | not tested |  |
| 4 | IDP | Set 2027 IDP blend priors per position from the expert archive | verified | Shares described on six seasons (§4). Agenda 2. |
| 4 | IDP | IDP: home stat-crew index for tackle points | not tested | Related: home IDPs score 0.3-0.4 less (§5). |
| 4 | IDP | Weekly outlier audit of source parts | not tested |  |
| 4 | ALL | Crowd start share (Sleeper and ESPN) and trending adds as shadow signals | not tested | Sleeper and ESPN crowd numbers were collected; only rostership was tested (null). |
| 4 | ALL | ESPN analysts' weekly ranks as a shadow rank source | not tested | Collected for 2026 (16 weeks); too short to settle anything. |
| 4 | ALL | Player props and timestamped lines (needs an odds key) | blocked | Needs a key: the owner's call. |
| 4 | FLEX | FantasyPros' official API with a free prototype key | blocked | Needs a key: the owner's call. |
| 4 | IDP | Independent IDP rankers that update on Sunday morning | blocked | Needs new hosts: the owner's call. |
| 4 | PROCESS | FAAB bid guide from the league's own bid history | not tested |  |
| 4 | PROCESS | Tell the owner when a starter changed since the last look | not built |  |
| 4 | ALL | Mark a source stale for a player when news is newer than the source | not tested |  |
| 4 | FLEX | Quarterback-change alert for a team's players and the opposing DEF | not tested |  |
| 4 | PROCESS | Add a learned-baseline rung to the scoreboard | not built |  |
| 4 | PROCESS | Say plainly that the owner's own results cannot validate the model | one analyst | Agreed: one roster's margin is ±2 to ±3 points a week (§3). |
| 4 | PROCESS | Stats page: split by provenance and freshness; report paired gains | not built |  |
| 5 | ALL | Stacks and correlation at the start of the week: tie-break only | not tested |  |
| 5 | FLEX | Rookie WR late-season bump | verified | Rookies +0.31 ± 0.31, luck-level among ten lines (§5). No change. |
| 5 | FLEX | Top-end tight end shrink for cross-position calls | verified | TE top decile -0.35, not significant (§5). No change. |
| 5 | FLEX | RB game-script term (favourites run more) | not tested |  |
| 5 | FLEX | FLEX: team implied total in the projection (tested today, null) | author only | Null. |
| 5 | FLEX | FLEX: game total as an input to the range | not tested |  |
| 5 | FLEX | FLEX and QB: usage, expected-points and touchdown-luck corrections (tested, null) | author only | Null. |
| 5 | FLEX | Route participation instead of snap share for WR and TE | not tested | No free source with history. |
| 5 | IDP | Opponent offensive-line starters ruled Out, as a DL matchup add-on | not tested |  |
| 5 | IDP | Pass-play vs run-play snap share as the IDP role signal | not tested |  |
| 5 | IDP | DB coverage targets as a shadow term | not tested |  |
| 5 | IDP | IDP: game total for DL and LB (six-season re-test) | not tested | Rejected on 2025-26 in the ledger; the six-season re-test was not run. |
| 5 | IDP | IDP: crowd roster share (tested today, not shown on the real blend) | verified | Not shown on the real blend (§4). |
| 5 | IDP | Readiness guard for rankings read early in the week | not tested | Related: 8% of listed IDPs sat at any lead time before the last 90 minutes (§2). |
| 5 | ALL | NFL.com projections archive as a third voice with history | rejected | The archive is rewritten after the games in 74 of 86 weeks (§4). |
| 5 | K | Single FantasyPros expert pages for K and DST: test before asking the owner | not tested |  |
| 5 | ALL | Expert-level aggregation instead of one consensus rank | not tested |  |
| 5 | FLEX | Daily-fantasy salaries and ownership (expect nothing) | not tested | Expected to add nothing. |

## 10. What this sweep did not do

- The second round of tests was cut from ten packages to two one-analyst tests when the budget ran short. Every
  row marked "not tested" above is a stone still unturned; the priority column says where to start.
- No model number, schedule line or page was changed. The only code on this branch is the flex stage (D27).
- ESPN's archive is screened, not proven. The NFL.com archive is unusable. ESPN has no IDP history, so no IDP
  result here includes ESPN.
- Every archive result is conditional on playing; the injury table is the one piece that addresses who plays.
- The owner's own results are one roster and cannot validate or refute anything.

## Where the evidence is

The scripts, each test's full report, both analysts' verdicts, the merged idea list and the pre-game copies of
weeks 16 and 17 are in the owner's `26-crooked` repository under `research/`. The downloaded archives themselves
are not committed (size, and they are other sites' data).
