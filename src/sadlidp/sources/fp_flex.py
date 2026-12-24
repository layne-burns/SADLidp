"""FantasyPros weekly flex rankings (RB, WR and TE in one list), free and logged out (SPEC.md D27, added
2026-12-24).

One page and one request a sync: the expert consensus ranking of every flex player, in the scoring nearest the
league's own (`ctx.cfg["rec"]`, its points per reception: 0 → `flex`, 0.5 → `half-point-ppr-flex`, 1 →
`ppr-flex`). The page embeds the same `ecrData` object as the IDP pages, so it is read by `fp_ecr.read_page`,
with the same checks (week, year, bot challenge). Its robots.txt allows `/nfl/rankings/` and asks for 5 seconds
between requests, which `net.host_interval_s` already keeps.

One list, "FLEX". A row matches by FantasyPros id through the crosswalk, else by name and team (§6.1). Ranks
become points later (rankmap.py), on the scale of the league's own projection. Past weeks are served through
`?week=N`.
"""

from __future__ import annotations

from ..config import load_alias
from ..matching import Matcher, MatchReport
from ..positions import FLEX, FLEX_POSITIONS, IDP_SLOTS, flex_position
from .base import OK, SUSPECT, AdapterResult, FetchContext
from .fp_ecr import CROSSWALK, HOST, _float, _int, published, read_page, team_of

NAME = "fp_flex"
PAGES = {0.0: "flex", 0.5: "half-point-ppr-flex", 1.0: "ppr-flex"}  # points per reception -> the page
__all__ = ["HOST", "NAME", "fetch", "page_for"]


def page_for(rec) -> str:
    """The flex page whose scoring is nearest the league's points per reception (half PPR when unknown)."""
    try:
        rec = float(rec)
    except (TypeError, ValueError):
        rec = 0.5
    return PAGES[min(PAGES, key=lambda x: abs(x - rec))]


def flex_matcher(players: dict, **tables) -> Matcher:
    """A §6.1 matcher over flex-eligible players. `Matcher` indexes players by their tracked slot: an RB, WR or
    TE has none (`slot_of` is None), and one who also plays defense has an IDP slot, so both are named here."""
    eligible = {pid: p for pid, p in players.items() if flex_position(p)}
    return Matcher(eligible, slots=(None, *IDP_SLOTS), **tables)


def fetch(ctx: FetchContext) -> AdapterResult:
    result = AdapterResult(name=NAME, kind="rank", status="failed", week=ctx.week, fetched_at=ctx.now.isoformat())
    page = page_for(ctx.cfg.get("rec"))
    data, status, error = read_page(ctx, page)
    info = {"status": status, "error": error, "page": page, "players": len((data or {}).get("players") or [])}
    if data:
        info.update(week=_int(data.get("week")), experts=data.get("total_experts"), scoring=data.get("scoring"))
    result.report = {"lists": {FLEX: info}, "archive": ctx.archive}
    if status != OK:
        result.status, result.error = status, error
        if status == "not_yet_published":
            result.week = info.get("week")
        return result
    teams = load_alias(ctx.cfg, "fp_teams")
    matcher = ctx.matcher or flex_matcher(ctx.players)
    match = MatchReport()
    best: dict[str, tuple] = {}  # Sleeper id -> (Match, row)
    ranked = 0
    for p in data["players"]:
        if not isinstance(p, dict) or not isinstance(p.get("rank_ecr"), int | float):
            continue
        pos = str(p.get("player_position_id") or "").upper()
        if pos not in FLEX_POSITIONS:
            continue
        ranked += 1
        name, team = p.get("player_name"), team_of(p.get("player_team_id"), teams)
        m = matcher.match(NAME, source_id=str(p.get("player_id")), name=name, team=team, crosswalk=CROSSWALK)
        match.add(m, name=name, team=team, slot=pos)
        if m.pid is None:
            continue
        row = {"rank": p["rank_ecr"], "fp_id": str(p.get("player_id")), "name": name, "team": team, "pos": pos,
               "ave": _float(p.get("rank_ave")), "std": _float(p.get("rank_std"))}  # fmt: skip
        prev = best.get(m.pid)
        if prev is not None:  # two rows on one player: keep the higher-precedence match
            kept, dropped = ((m, row), prev) if m.rank < prev[0].rank else (prev, (m, row))
            match.conflict(m.pid, *(f"{r[1]['name']} (FP {r[1]['fp_id']}, {r[0].how})" for r in (kept, dropped)))
            best[m.pid] = kept
        else:
            best[m.pid] = (m, row)
    info["depth"] = ranked
    for pid, (_m, r) in best.items():
        result.rows[pid] = {"ranks": {FLEX: r["rank"]}, "ave": {FLEX: r["ave"]}, "std": {FLEX: r["std"]},
                            "fp_id": r["fp_id"], "team": r["team"], "pos": r["pos"]}  # fmt: skip
    result.universe = {FLEX: {"complete": False, "depth": ranked}}
    result.lists = {FLEX: {pid: r["rank"] for pid, (_m, r) in best.items()}}  # whatever its kickoff (§6.4)
    result.published_at = published(data)
    result.report |= {"match": match.summary()}
    if not result.rows:  # a list none of whose rows is a known flex player is never saved as an empty week
        result.status, result.error = SUSPECT, f"none of the {ranked} ranked rows matched a flex player"
        return result
    result.status = OK
    return result
