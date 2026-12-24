"""The offensive flex (SPEC.md D27): RB, WR and TE for a league that asks for it, in that league's own
scoring.

The shared consensus is computed once, in the primary league's scoring (D26). A flex number can't be shared
that way: SADL pays a full point per reception and a tight-end bonus, Crooked half a point. So the flex is a
league's own stage. It runs after that league's page has been rendered, only where the league's config table
(`[leagues.<key>]`, or `[league]` for SADL) says `flex = true` and its roster starts an RB, WR or TE, and it keeps
every file under the league's week folder (SADL's is `data/<season>/week<NN>/`):

    data/leagues/<key>/<season>/week<NN>/flex/sources/<source>.json   each source's rows, frozen at kickoff
    data/leagues/<key>/<season>/week<NN>/flex/frozen.json             each player's numbers at kickoff
    data/leagues/<key>/<season>/week<NN>/flex/badges.json             the suggestions issued (the decision log)
    data/leagues/<key>/<season>/week<NN>/flex/tiers_log.json          the tiers shown before kickoff
    data/leagues/<key>/<season>/week<NN>/flex/actuals.json            the players' final lines, once settled

and adds the FLEX tab to the league's `consensus.json` (the page data). A failure here leaves that page as
it was rendered, without the tab, and never touches another league.

board.py   the numbers: sources, freezing, scoring, blending, swing
lineup.py  the roster rule: your best lineup, and who a waiver player would replace
page.py    the tab: tiers, your players, suggestions, logs, results
"""

from __future__ import annotations

import traceback
from collections.abc import Callable
from datetime import datetime, timedelta
from functools import cache
from pathlib import Path

from .. import storage
from ..pool import player_status
from ..positions import FLEX, FLEX_POSITIONS
from ..sleeper import my_roster
from . import board as boardmod
from . import page

__all__ = ["league_cfg", "refresh_actuals", "run", "run_guarded", "wanted"]


def wanted(table: dict | None, league: dict) -> bool:
    """Does this league get a FLEX tab: its config table says `flex = true` and its roster starts an RB, WR or TE."""
    slots = {str(p).upper() for p in league.get("roster_positions") or []}
    return bool((table or {}).get("flex")) and bool(slots & {FLEX, *FLEX_POSITIONS})


def league_cfg(cfg: dict, table: dict | None) -> dict:
    """`cfg` with the league's own range numbers (`flex_swing` in its table) where it has any: how far a week swings
    is measured in points, and a full point per catch makes bigger ones than half a point."""
    own = (table or {}).get("flex_swing")
    return {**cfg, "flex": {**(cfg.get("flex") or {}), "swing": own}} if own else cfg


def with_todays_injuries(players: dict, rows: list | None) -> dict:
    """`players` with each RB's, WR's and TE's injury tag as this sync's projection rows carry it. The players DB is
    read once a day (Sleeper asks for no more), so on game day it can still say "Questionable" about a man ruled out
    since: he has lost his projection, but the experts' list may still rank him, and he would be told to start."""
    tags = {str(r.get("player_id")): r["player"]["injury_status"] for r in rows or []
            if isinstance(r, dict) and "injury_status" in (r.get("player") or {})}  # fmt: skip
    return {**players, **{pid: {**players[pid], "injury_status": tag} for pid, tag in tags.items() if pid in players}}


def refresh_actuals(base: Path, sleeper, season: int, week: int, sched, now: datetime) -> list[int]:
    """Save the flex players' stat lines for earlier weeks that have a flex board: once when the week's games
    are over, and once more after its stat corrections close (`settles_at`). The past weeks' pages read them.
    Two Sleeper requests a week in all (the shared actuals re-read every sync until then; the flex page can wait
    for the final line). Returns the weeks written."""
    written = []
    for w in range(1, week):
        fdir = storage.week_dir(base, season, w) / "flex"
        ids = (storage.read_json(fdir / "frozen.json") or {}).get("players")
        kicks = [g.kickoff for g in sched.week_games(w) if g.kickoff]
        if not ids or not kicks or max(kicks) + timedelta(hours=4) > now:
            continue
        settles, captured = sched.settles_at(w), (storage.read_json(fdir / "actuals.json") or {}).get("captured_at")
        if captured and (settles is None or now < settles or datetime.fromisoformat(captured) >= settles):
            continue  # saved once already and corrections are still open, or saved after they closed: final
        payload, _ = sleeper.stats(season, w)
        if isinstance(payload, dict):
            lines = {pid: payload[pid] for pid in ids if isinstance(payload.get(pid), dict)}
            storage.write_json(fdir / "actuals.json", {"week": w, "captured_at": now.isoformat(), "stats": lines})
            written.append(w)
    return written


def run(view, cfg: dict, log: Callable[[str], None] = print, *, client, sleeper, season: int, week: int,
        now: datetime, players: dict, sched, crosswalk: dict | None, starters: list | None, live_stats,
        prewaiver: bool) -> dict:  # fmt: skip
    """Build one league's flex board and add its FLEX tab to the page data `render` just wrote. `view` is the
    league's `sync.LeagueView` (its rosters, scoring and folder); `starters` my real lineup this week, as the
    sync already read it (None when unknown). Two requests: Sleeper's flex projections and one FantasyPros page."""
    lwdir = storage.week_dir(view.base, season, week)
    fdir = lwdir / "flex"
    players = with_todays_injuries(players, sleeper.flex_projections(season, week)[0])
    status_of = cache(lambda pid: player_status(players.get(pid, {}), sched, week, now))
    made = boardmod.build(fdir, view.sc, cfg, client=client, sleeper=sleeper, season=season, week=week, now=now,
                          players=players, status_of=status_of, crosswalk=crosswalk, log=log)  # fmt: skip
    me = my_roster(view.rosters, view.user_id)
    part = page.fragment(made, fdir, league=view.league, rosters=view.rosters, me=me, starters=starters,
                         sc=view.sc, cfg=cfg, players=players, status_of=status_of, sched=sched, week=week, now=now,
                         live_stats=live_stats, prewaiver=prewaiver)  # fmt: skip
    path = lwdir / "consensus.json"
    data = storage.read_json(path)
    data["positions"][FLEX], data["my_idps"][FLEX] = part["positions"], part["mine"]
    data["sources"] = {**data["sources"], **part["sources"]}
    data["sigma_out"] = {**data["sigma_out"], FLEX: part["sigma_out"]}
    data["flex"] = part["note"]
    data["warnings"] = [*data["warnings"], *made.warnings]
    storage.write_json(path, data)
    settled = refresh_actuals(view.base, sleeper, season, week, sched, now)
    return {"status": "rendered", "players": len(made.cons), "warnings": made.warnings,
            **({"actuals_written": settled} if settled else {})}  # fmt: skip


def run_guarded(view, cfg: dict, log: Callable[[str], None] = print, **kw) -> dict:
    """`run`, where a failure costs the FLEX tab alone: the league's page stays as rendered (D27)."""
    try:
        return run(view, cfg, log, **kw)
    except Exception as e:
        log(traceback.format_exc())
        name = view.key or "SADL"
        log(f"sync: flex for league {name} failed ({type(e).__name__}: {e}); its page has no FLEX tab this sync")
        return {"status": "failed", "reason": f"{type(e).__name__}: {e}"}
