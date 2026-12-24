# The offensive flex for Crooked, and what could sharpen the numbers (2026-12-24)

*Owner request, 2026-12-24: "include flex for Kusch's league", "find more rankings and ways to rank for our team",
"find other potential tools/rankings/ideas that may increase our precision"; and: "Crooked is very important because
lower of the toilet bowl has a punishment." Built as SPEC D27. One analyst; nothing here has been reproduced by a
second pair of eyes.*

## 1. What the toilet bowl makes urgent
Crooked's losers bracket advances the **lower** scorer (checked on week 15's results: the roster that scored
102.5 against 151.3 "won"). The owner's team is in it in weeks 16 and 17, and the last roster standing takes the
punishment. So the lineup that matters is this week's and next week's, in Crooked's own scoring: half a point per
reception, no tight-end bonus. SADL pays a full point and a bonus, so none of SADL's offense numbers can be reused.

## 2. How big is the problem? (registered before the data was pulled)
The tests were written down first (`REGISTERED.md` beside the scripts), then run on Sleeper's own weekly
projection and result archives, scored in Crooked's settings. All margins are ± 2 standard errors by week.

| Check | 2024 | 2025 | 2026 | Reading |
|---|---|---|---|---|
| S1. Rank correlation of projection and result, best 150 flex players who played, within a week | 0.478 ± 0.041 | 0.483 ± 0.029 | 0.481 ± 0.029 | Stable, and moderate: projections order starters fairly well |
| S1. The same, waiver band (projection ranks 101 to 175) | 0.229 ± 0.044 | 0.240 ± 0.049 | 0.059 ± 0.262 (4 weeks, 25 players each: says nothing) | Weak: among waiver-level players a projection is a nudge, not a ranking |
| S2. SD of (actual − projected), all flex players | 5.01 | 4.96 | 4.82 | A typical miss is 5 points; the gap between two waiver players is 1 to 2 |
| S3. Waiver-band pairs: how often the higher-projected player outscores, gap 1 to 2 points | 60.2% | 59.7% | 52.3% (n 262) | The honest size of a small edge |
| S3. The same, gap 2 to 3 points | 65.9% | 65.4% | 59.3% (n 97) | |
| S3. The same, gap 3 to 5 points | 67.6% | 70.2% | 52.6% (n 19) | 2026 is too thin to read |

**The spread grows with the projection** (S2): about 2.0 to 3.3 points for a player projected under 3, about 8.3
to 9.2 for one projected 16 or more. A straight line in the variance, swing² = a + b·μ, fitted on one season
predicts the other's spread within 0.97 to 1.09, and 2026's within 0.89 to 1.10 with nothing refitted. Pooled
2024–25 fit, used by the model: RB a 1.96, b 4.16; WR 2.82, 4.21; TE 1.39, 4.01 (a swing of about 4.3, 5.9, 7.2
and 8.3 points at projections of 4, 8, 12 and 16). Misses are right-skewed: the mean is about 0, the median
−0.5 to −0.7. The floor and ceiling use the 20th and 80th percentiles of (actual − projected)/swing on 2024–25,
−0.84 and +0.73; on 2026, 20.5% of games fell below the floor and 20.1% above the ceiling.

**Do expert rankings add anything to Sleeper's projection?** (S4, 2026 weeks 1 to 15, FantasyPros' archived
half-PPR flex list, only players who kicked off after the list was last updated.) Sleeper alone 0.521 ± 0.035,
experts alone 0.531 ± 0.035, an equal blend 0.533 ± 0.035. The registered primary, blend minus Sleeper, is
**+0.0128 ± 0.0049**, with the blend ahead in 13 of 15 weeks. So the rankings carry information the projection
lacks, and the gain is real but small. Blend minus experts is +0.003 ± 0.006: no evidence the projection adds to
the experts. Per the registered rule the model starts at the usual 60:40 prior; whether that split is right for
flex is not known (one season, in sample).

**The scoring is right:** Σ coefficient × stat reproduces Sleeper's official points for all 141 rostered Crooked
RB, WR and TE in week 15, to the cent.

## 3. What was built (SPEC D27)
A league-owned stage, `src/sadlidp/flex/`, run after Crooked's page renders, opt-in by `[leagues.crooked] flex =
true`. Two sources (Sleeper's projection, FantasyPros' flex ranking); two extra requests a sync; its own files
under `data/leagues/crooked/<season>/week<NN>/flex/`. The page gains a FLEX tab: every unrostered RB, WR and TE in
tiers, and the owner's players with the lineup that has the highest total of projected points. A waiver player
gets START when he would be in that lineup and would outscore the player he pushes out at least 60% of the time.
SADL's files are byte-identical with flex on or off (`tests/unit/test_flex_league.py`).

## 4. Rankings and projections: what exists, what was read
Each was opened logged out with a plain GET, robots.txt first, at most one request every 5 seconds a host (10 for
Razzball, as its robots.txt asks), no retries, a generic user agent.

| Source | What it gives for RB/WR/TE | Verdict |
|---|---|---|
| Sleeper projections (RotoWire) | Full stat lines, every player, archive back to 2024 | **In** (`sleeper_flex`) |
| FantasyPros weekly flex ECR | One consensus ranking, 26 experts in week 16, 417 players, standard / half / full PPR pages, past weeks by `?week=N` | **In** (`fp_flex`) |
| ESPN (the owner's public league) | Full stat-line projections; stat ids checked against Sleeper's actual lines | **Candidate**: a second projection voice. Needs an adapter and its own registered test |
| CBS | RB and WR projection tables | Candidate. No archive, so it can only be judged on live weeks |
| FFToday | Weekly projections in whole-number stats (also kickers) | Candidate, coarse |
| FantasyData | Position rankings | Candidate |
| FantasyPros projections | No table for a logged-out reader | **Out** |
| Razzball | Behind a membership | **Out** |
| FantasySharks | A Cloudflare challenge on robots.txt itself | **Out**: a challenge is a "no", and is not worked around |
| RotoBaller offense | Not probed | Open |

**What another voice is worth.** Averaging k forecasts whose errors correlate at ρ leaves (1 + (k−1)ρ)/k of the
error variance. Published projections lean on the same depth charts and betting lines, so ρ is high: at ρ = 0.9, a
third voice removes about 3% of the error variance, and the noise of the game itself (section 2) is untouched.
S4 measured the second voice at +0.013 rank correlation. A third is likely worth less. Each is cheap to try and
none should be expected to move a decision often.

## 5. Other ways to rank, and ideas for precision
Ordered by what I expect them to be worth for the toilet bowl, largest first. "Untested" means exactly that.

1. **Timing beats modelling.** The largest avoidable flex errors are players ruled out, or promoted to a starting
   job, after the last sync. A projection changes by 5 to 15 points when a starter is scratched; no blending
   weight moves a number that far. A sync inside the last two hours before Sunday's early games, and the page's
   existing Q/Out flags, are worth more than any source in section 4. Untested here (it needs no model, only a
   check of when the scheduled syncs run against the 90-minutes-before-kickoff inactive lists).
2. **Quarterback.** QB is the one starting slot the Crooked page does not cover. The same stage would carry it
   (Sleeper projects QBs; FantasyPros has a weekly QB list): a dedicated slot, so the simple K-style rule applies.
   Not built.
3. **Matchup odds, and choosing variance on purpose.** In a win-or-lose week, P(win) = Φ((μ_mine − μ_theirs) /
   √(σ²_mine + σ²_theirs)). A favourite wants the steadier of two equal players; an underdog wants the wilder one.
   With the swing model above the page could show the matchup's odds and flag such a choice. Expect little: this
   week the two lineups' flex positions are 87.5 and 85.1 projected points with a spread near 25, about 54:46, and
   swapping one player moves the spread by a point or so. A tiebreaker, not an edge. Not built; QB, K and DEF
   would have to be in the total first.
4. **Player props.** Sportsbook lines on yards, receptions and touchdowns are widely held to be the sharpest
   public forecasts. They need an odds API key and a host this project does not read. Untested. Game lines were
   tested for IDP and kickers and rejected (`docs/methods-review.md`); that says nothing about player props.
5. **Usage data** (snap share, routes, targets from nflverse): the offensive analogue of the IDP form term.
   Projection makers already use it, so the expected gain over a blend is small. Untested.
6. **A skewed range.** Flex results are right-skewed, and START odds assume a symmetric bell curve. Empirical
   quantiles would be a little more honest near 60%. Small.
7. **Position lists beside the flex list.** FantasyPros' RB, WR and TE pages rank the same experts' opinions; they
   would add requests and almost no information. Not worth it.

## 6. Known limits of the flex tab
- Weights are priors (60:40, equal within a kind). Nothing was fitted to flex results except the swing line.
- `FLEX` slots (RB/WR/TE), and a SUPER_FLEX only as "the quarterback's" or "a FLEX" (section 8). No WR/RB-only flex, no QB.
- No UPGRADE badge: a bench is about byes and injuries weeks ahead, which one week's projection does not measure.
- A full roster means "you choose the drop": the model does not rank your bench across positions.
- No recap of last week's flex suggestions, no Stats page, and the FAAB line does not count flex claims.
- The waiver band's signal is weak (section 2). The page says so above the list.
- FantasyPros' week-16 list matched 416 of 417 rows; the miss (Bam Knight, RB ARI) is listed in the source report.
- A dual-position player is filed under his first flex position.

## 7. Where the evidence is
The scripts and saved responses were in the session's scratch folder and are copied, without the downloaded
pages, to the `26-crooked` repository's working branch: `REGISTERED.md`, `sizing.py` (S1 to S3), `s4.py`,
`band.py`, `board.py` (an independent week-16 board: it agrees with the pipeline on all 442 players, the largest
difference 0.19 points on a player projected 0.5).

## 8. SADL's RB/WR/TE tab (added the same day)
The owner's point: a flex slot asks for the best RB, WR or TE not already in one of the dedicated slots, so the rule
carries over. It does. SADL's RB, WR and TE slots are filled by the same rule, and five checks (one analyst; rows in
`docs/methods-review.md`) said what else had to change:
- **Tight-end bonus.** SADL pays half a point more per tight-end catch. Sleeper's lines carry it; no expert list knows of
  it. Mapped straight onto SADL points, ranks left tight ends 0.55 points too low; mapped without the bonus, with each
  player's own projected bonus added back, 0.01.
- **Ranges.** Crooked's line fits RB and WR in SADL points but is 10% too narrow for TE, so SADL has its own.
- **The blend** is never worse than Sleeper alone within a position, and better at WR.
- **Superflex.** On SADL's own rosters (2026 weeks 1–15, 155 roster-weeks with a second starting quarterback) he
  projected above the best RB, WR or TE left over in 89%, and then outscored him 67 ± 7% of the time. So the slot is his
  while he can play, and the tab says so. It does not compare the two: about one time in ten that would change the answer,
  and it needs quarterback numbers (the QB tab, `docs/status.md` §10).
