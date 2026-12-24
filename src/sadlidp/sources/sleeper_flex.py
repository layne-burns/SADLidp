"""Sleeper (RotoWire) projections for the offensive flex: RB, WR and TE (SPEC.md D27, added 2026-12-24).

The sibling of `sleeper_def`, with its own request (`position[]=RB&position[]=WR&position[]=TE`; no other query
string changes) and the same rules: only rows with `stats.gp` and an opponent are real projections, the rest
are placeholders ("no projection", never 0), and a response with no real row is `suspect`. Sleeper's ids need
no matching.

The line is stored as published, less Sleeper's own point totals and draft data, and scored later with the
league's own settings (flex/board.py): a flex number is in the points of the league that shows it. Checked on
2026 week 15: that scoring of Sleeper's actual lines equals Sleeper's official league points for all 141
rostered RB/WR/TE of Kusch's Crooked League, to the cent.

The universe is not complete: a flex player with no real row is "no projection" and is never counted as 0.
"""

from __future__ import annotations

from ..positions import FLEX, flex_position
from .base import OK, SUSPECT, AdapterResult, FetchContext
from .sleeper_def import published_line
from .sleeper_proj import HOST

NAME = "sleeper_flex"
__all__ = ["HOST", "NAME", "fetch"]  # HOST: the per-host request budget (§5.3)


def fetch(ctx: FetchContext) -> AdapterResult:
    """Uses ctx.sleeper, season, week, now and players (the flex-eligible players); nothing is imputed."""
    week = ctx.week
    result = AdapterResult(name=NAME, kind="projection", status="failed", week=week, fetched_at=ctx.now.isoformat())
    payload, error = ctx.sleeper.flex_projections(ctx.season, week)
    if payload is None:
        client = getattr(ctx.sleeper, "client", None)
        result.status = "blocked" if HOST in (getattr(client, "blocked_hosts", None) or ()) else "failed"  # §7
        result.error = error
        return result
    if not isinstance(payload, list):
        result.status, result.error = "parse_error", "expected a list of projection rows"
        return result
    weeks = {int(r["week"]) for r in payload if isinstance(r, dict) and str(r.get("week", "")).isdigit()}
    if weeks and week not in weeks:
        result.status, result.week = "not_yet_published", max(weeks)
        return result
    seen = 0
    for r in payload:
        if not isinstance(r, dict) or r.get("player_id") is None:
            continue
        pid = str(r["player_id"])
        known = (ctx.players or {}).get(pid)
        pos = flex_position(known if known is not None else (r.get("player") or {}))
        if pos is None:
            continue  # anyone the query returns who is not an RB, WR or TE
        seen += 1
        stats = r.get("stats") if isinstance(r.get("stats"), dict) else {}
        if stats.get("gp") and r.get("opponent"):
            line = published_line(stats)
            result.rows[pid] = {"stats": line, "team": r.get("team"), "opponent": r.get("opponent"), "pos": pos}
            result.covered_keys.update(k for k in line if k != "gp")
        else:
            result.no_projection_ids.add(pid)
    if not result.rows:  # nothing posted yet, caught mid-update, or not a flex response at all
        why = "only placeholder rows; Sleeper may be mid-update" if seen else "no RB, WR or TE rows in the response"
        result.status, result.error = SUSPECT, why
        return result
    result.universe = {FLEX: {"complete": False, "depth": None}}
    result.status = OK
    return result
