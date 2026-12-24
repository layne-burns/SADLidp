"""The FLEX tab of a league's page (SPEC.md D27): the same parts every position tab has, built from the
league's own flex board: its waiver tiers, your flex players with the lineup the numbers suggest, the START
suggestions, the decision logs, and each player's result once his game has started.

The shapes are the ones the page template already reads for DL, LB, DB, K and DEF (sync.py `render`), so the
tab needs no page code of its own. A flex card also carries `pos` (RB, WR or TE) and, for your players,
`starts`: the lineup slot the numbers would give him.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from .. import scoring, storage, weeklog
from ..pool import PlayerStatus, rostered_ids
from ..positions import FLEX, FLEX_POSITIONS, SUPER_FLEX, player_name
from ..schedule import Schedule
from ..sleeper import open_spots
from ..tiers import build_tiers, place
from . import lineup
from .board import Board

# a flex player's scored line, as the breakdown shows it ("5.2 rec", "61.0 rec yd", "0.4 rec TD")
STAT_LABELS = (
    ("rec", "rec"), ("rec_yd", "rec yd"), ("rec_td", "rec TD"), ("rush_yd", "rush yd"), ("rush_td", "rush TD"),
    ("fum_lost", "fumble lost"), ("rec_2pt", "2-pt rec"), ("rush_2pt", "2-pt rush"),
)  # fmt: skip
LINEUP_ORDER = (*FLEX_POSITIONS, FLEX)  # RB, WR, TE, FLEX: the order your starters are listed in
NO_FLEX_LABEL = "/".join(FLEX_POSITIONS)  # the tab's name in a league with no FLEX spot (SADL): what it is there for


def breakdown(pid: str, board: Board, sc: dict) -> dict:
    """Per-source parts of a flex player's number (D19), in the shape `sync.breakdown` gives: the league points
    each source has for him, the scored stats or the rank behind them, and each source's share of μ."""
    row = board.cons.get(pid) or {}
    eff, frozen_pts = row.get("eff") or {}, row.get("parts") or {}  # a locked player: his parts at kickoff
    parts = []
    for name, info in board.sources.items():
        label, kind = info.get("label") or name, board.groups.get(name)
        pts = frozen_pts[name] if name in frozen_pts else board.values.get(name, {}).get(pid)
        if pts is None:
            why = ("not used this week (its data is too old)" if info.get("stale")
                   else "not on its rankings, and not projected near their end" if info.get("kind") == "rank"
                   else "no projection for him")  # fmt: skip
            parts.append({"source": label, "missing": why})
            continue
        part = {"source": label, "kind": kind, "pts": round(pts, 2), "share": eff.get(name), "stats": [],
                "late": bool((board.source_rows.get(name) or {}).get(pid, {}).get("late")), "zero": False}  # fmt: skip
        if kind == "rank":
            rk = (row.get("ranks") or {}).get(name) or board.rank_detail.get(name, {}).get(pid) or {}
            part.update(rank=rk.get("rank"), list=rk.get("list"), censored=bool(rk.get("censored")))
        else:
            stats = ((board.source_rows.get(name) or {}).get(pid) or {}).get("stats") or {}
            part["stats"] = [[lbl, round(scoring.num(stats.get(k)), 2), False] for k, lbl in STAT_LABELS
                             if scoring.num(sc.get(k)) and scoring.num(stats.get(k)) >= 0.05]  # fmt: skip
        parts.append(part)
    return {"parts": parts, "mu": round(row["mu"], 2) if row.get("mu") is not None else None, "est": False}


def fragment(board: Board, fdir: Path, *, league: dict, rosters: list[dict], me: dict | None,
             starters: list | None, sc: dict, cfg: dict, players: dict, status_of: Callable[[str], PlayerStatus],
             sched: Schedule, week: int, now: datetime, live_stats, prewaiver: bool) -> dict:  # fmt: skip
    """The page's FLEX parts: {"positions", "mine", "sources", "sigma_out", "note"}; the decision logs are
    written to `fdir` on the way. `starters` = your real lineup this week (Sleeper's matchup), if known."""
    from ..sync import _player_card, build_week_logs, bye_lookahead, footer_info, live_results, since_tuesday

    cons, pos = board.cons, board.pos
    z = float((cfg.get("tiers") or {}).get("z", 1.0))
    depth = int((cfg.get("display") or {}).get("depth", 25))
    threshold = float((cfg.get("swap") or {}).get("threshold", 0.6))
    sigma_out = float((cfg.get("flex") or {}).get("sigma_out", 5.0))
    rostered = rostered_ids(rosters)
    my_ids = {str(pid) for pid in (me or {}).get("players") or []}

    def kickoff_of(pid: str) -> datetime | None:
        return status_of(pid).kickoff

    def claimed(pid: str) -> str | None:
        return "me" if pid in my_ids else "other" if pid in rostered else None

    # the waiver pool and its tiers: one list for RB, WR and TE
    pool = {pid: (c["mu"], c["sigma"]) for pid, c in cons.items() if pid not in rostered and status_of(pid).playable}
    tiers = build_tiers(pool, z)
    order = [pid for t in tiers for pid in t["players"]]
    # a locked rostered player is judged on his status at kickoff (a later injury tag can't empty his slot)
    panel_status: dict[str, PlayerStatus] = {}
    for pid in my_ids & pos.keys():
        st, rec = status_of(pid), board.frozen.get(pid)
        panel_status[pid] = st
        if st.locked and rec is not None:
            reasons = [*(r for r in rec.get("reasons", []) if r != "locked"), "locked"]
            panel_status[pid] = PlayerStatus(reasons, list(rec.get("flags", [])), st.kickoff, st.opponent)
        elif st.locked and pid in cons:
            panel_status[pid] = PlayerStatus(["locked"], list(st.flags), st.kickoff, st.opponent)
    roster_positions = league.get("roster_positions")
    spots = open_spots(me, roster_positions)
    slots = lineup.this_weeks_slots(roster_positions, starters, pos, lambda pid: status_of(pid).comparable)
    pnl = lineup.panel(me or {}, pos, cons, panel_status, order, slots, starters, threshold, spots, sigma_out)
    badge_doc, tiers_doc = build_week_logs(fdir, {FLEX: pnl}, {FLEX: tiers}, cons, {FLEX: sigma_out}, kickoff_of,
                                           now, prewaiver=prewaiver, claimed=claimed,
                                           flags_of=lambda pid: status_of(pid).flags)  # fmt: skip
    storage.write_json(fdir / "badges.json", badge_doc)
    storage.write_json(fdir / "tiers_log.json", tiers_doc)
    started = [pid for pid in {*cons, *pnl["players"]} if status_of(pid).locked]
    results = live_results(live_stats, started, sc, status_of, now)  # in the league's own points

    def card(pid: str, tier, badge, mine: bool, status: PlayerStatus | None = None) -> dict:
        out = _player_card(pid, players.get(pid, {}), cons.get(pid), status or status_of(pid), tier, badge, mine)
        out.update(slot=FLEX, pos=pos.get(pid), also=[], breakdown=breakdown(pid, board, sc))
        return out

    def was_playable(pid: str) -> bool:
        rec = board.frozen.get(pid)
        return not [r for r in rec.get("reasons", []) if r != "locked"] if rec else status_of(pid).comparable

    logged_tier = {pid: r.get("tier") for pid, r in ((tiers_doc or {}).get("last_pre_kickoff") or {}).items()}
    shown, out_tiers = 0, []
    for t in tiers:
        cards = [card(pid, t["tier"], pnl["badges"].get(pid), False) for pid in t["players"][: max(0, depth - shown)]]
        shown += len(cards)
        if cards:
            out_tiers.append({"tier": t["tier"], "anchor_mu": round(t["mu"], 2), "players": cards})
    played_ids = sorted(
        (pid for pid in cons if pid not in rostered and status_of(pid).locked and was_playable(pid)),
        key=lambda pid: (logged_tier.get(pid) or 999, -cons[pid]["mu"], pid),
    )
    played = []
    for pid in played_ids[:depth]:
        played.append({**card(pid, logged_tier.get(pid), None, False), "result": results.get(pid)})
    positions = {
        "since_tuesday": None if prewaiver else since_tuesday(FLEX, (tiers_doc or {}).get("prewaiver"), order, cons,
                                                              players, status_of, claimed),
        "tiers": out_tiers,
        "tier_count": len(tiers),
        "hidden": len(order) - shown,
        "no_projection": 0,  # not counted at flex: most rostered NFL backs and receivers have no projection
        "played": played,
        "played_hidden": max(0, len(played_ids) - depth),
    }  # fmt: skip

    # your flex players: the suggested lineup first (RB, WR, TE, FLEX), then the bench, best first
    mine_cards = []
    for pid in pnl["players"]:
        c, starts = cons.get(pid), pnl["starts"].get(pid)
        out = card(pid, place(c["mu"], c["sigma"], tiers, z) if c else None, None, True, panel_status.get(pid))
        out.update(result=results.get(pid), reserve=pid in pnl["reserve"], taxi=pid in pnl["taxi"],
                   role="starter" if starts else None, starts=starts)  # fmt: skip
        mine_cards.append(out)
    mine_cards.sort(key=lambda x: (LINEUP_ORDER.index(x["starts"]) if x["starts"] else len(LINEUP_ORDER),
                                   -(x["mu"] if x["mu"] is not None else -1.0), x["id"]))  # fmt: skip
    has_flex = FLEX in {str(slot).upper() for slot in roster_positions or []}
    for x in mine_cards:
        if x["starts"] == FLEX and not has_flex:
            x["starts"] = "SUPERFLEX"  # the only spot of that kind his league has (`this_weeks_slots`)
    # several badges over the same player of yours are one move (§6.7): the likeliest stands for it
    moves: dict[str | None, list[tuple[str, dict]]] = {}
    for w, b in pnl["badges"].items():
        moves.setdefault(b["over"], []).append((w, b))
    reps = []
    for members in moves.values():
        members.sort(key=lambda wb: (-wb[1]["p"], -cons[wb[0]]["mu"], wb[0]))
        (w, b), rest = members[0], members[1:]
        reps.append((w, {**b, "others": [player_name(players.get(x, {})) for x, _ in rest]}))
    reps.sort(key=lambda wb: (-cons[wb[0]]["mu"], wb[0]))
    suggestions = [{**b, "player": card(w, None, None, False)} for w, b in reps[:5]]
    names = {pid: player_name(players.get(pid, {})) for pid in pnl["players"]}
    played_sugg = []  # issued this week (active at lock) and already locked: shown with their results
    for e in sorted((badge_doc or {}).get("badges", {}).values(), key=lambda e: (e.get("lock_at") or "", e["w"])):
        if not e.get("active") or not e.get("lock_at") or datetime.fromisoformat(e["lock_at"]) > now:
            continue
        w, over = e["w"], e.get("over")
        if kickoff_of(w) is None or kickoff_of(w) > now:
            continue  # issued, but the suggested player hasn't played yet: still in the live list
        if over:
            names.setdefault(over, player_name(players.get(over, {})))
        played_sugg.append({
            **{k: e.get(k) for k in ("badge", "over", "p", "action", "drop", "reference", "why", "mu_over")},
            "player": {**card(w, None, None, False), "result": results.get(w)},
            "over_result": results.get(over) if over else None,
            "outcome": weeklog.outcome(results.get(w), over, results.get(over) if over else None),
        })  # fmt: skip
    mine = {
        "players": mine_cards,
        "count": pnl["count"],
        "limit": None,  # no league limits its backs and receivers: roster room decides an add
        "open_spots": spots,
        "open_slots": pnl["open_slots"],
        "starter_locked": False,
        "suggestions": suggestions,
        "byes": bye_lookahead(pnl["players"], pnl["reserve"], players, sched, week),
        "played_suggestions": played_sugg[:6],
        "played_suggestions_hidden": max(0, len(played_sugg) - 6),
        "names": names,
    }
    experts = [(info.get("report") or {}).get("lists", {}).get(FLEX, {}).get("experts")
               for info in board.sources.values()]  # fmt: skip
    note = {"rec": scoring.num(sc.get("rec")), "threshold": threshold, "swing": board.swing,
            "experts": next((e for e in experts if e), None), "players": len(cons),
            "label": FLEX if has_flex else NO_FLEX_LABEL}  # fmt: skip
    read_as = [use for slot, use in zip(roster_positions or [], slots, strict=True) if str(slot).upper() == SUPER_FLEX]
    if read_as:  # the page says who fills the superflex this week: a quarterback, or this list
        note["super_flex"] = read_as[0]
    return {"positions": positions, "mine": mine, "sigma_out": sigma_out, "note": note,
            "sources": {name: footer_info(info) for name, info in board.sources.items()}}  # fmt: skip
