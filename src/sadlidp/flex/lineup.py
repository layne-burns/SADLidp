"""The flex roster rule (SPEC.md D27): your best lineup, and who a waiver player would replace.

The K and DEF rule compares a waiver player with "your starter" at his position. A flex-eligible player has no
single starter to beat: an RB can start at RB or at FLEX. So the comparison is with the lineup itself.

    best lineup  = your best players at each dedicated slot (2 RB, 3 WR, 1 TE in Crooked), then the best of
                   everyone left in each FLEX slot. That order gives the highest total of projected points.
    a waiver player W gets START when, added to your roster, W is in your best lineup, and
                   P(W outscores the player who drops out of it) >= the threshold (`[swap] threshold`).

The odds use each player's own predictive spread, sqrt(σ_μ² + swing²), exactly as for every other position
(roster.p_outscores). There is no UPGRADE at flex: a bench is a matter of byes and injuries weeks ahead, which
one week's projection does not measure.

A SUPER_FLEX also takes a quarterback, and this tab has no quarterback numbers. `this_weeks_slots` settles it before
the rule runs: the slot is the quarterback's while one who can play is in it, and a FLEX otherwise.

A player whose game has started is settled: if he is in your real lineup he keeps his slot, and if he is on
your bench he can no longer start. With no lineup known, every comparable player counts, on his number at
kickoff.
"""

from __future__ import annotations

import math
from collections.abc import Callable

from ..pool import PlayerStatus
from ..positions import FLEX, FLEX_POSITIONS, SUPER_FLEX
from ..roster import p_outscores


def this_weeks_slots(roster_positions: list | None, starters: list | None, pos: dict[str, str],
                     can_play: Callable[[str], bool]) -> list[str]:  # fmt: skip
    """The roster's slots with each SUPER_FLEX read as what it is this week: "QB" while your real lineup has a
    quarterback there who can play, else FLEX (an RB, WR or TE is in it, nobody is, or its quarterback is out or on
    bye). With no lineup known it is taken to be the quarterback's: in SADL's 2026 weeks 1 to 15 a second starting
    quarterback projected above the best RB, WR or TE left over on 89% of rosters (docs/research/flex.md)."""
    slots = [str(p).upper() for p in roster_positions or []]
    for i, slot in enumerate(slots):
        if slot == SUPER_FLEX:
            pid = str(starters[i]) if starters and i < len(starters) else None
            quarterback = pid is None or (pid != "0" and pid not in pos and can_play(pid))
            slots[i] = "QB" if quarterback else FLEX
    return slots


def slots_needed(roster_positions: list | None) -> tuple[dict[str, int], int]:
    """({"RB": 2, "WR": 3, "TE": 1}, 1) for Crooked: its dedicated RB, WR and TE slots, and its FLEX slots."""
    rp = [str(p).upper() for p in roster_positions or []]
    return {pos: rp.count(pos) for pos in FLEX_POSITIONS}, rp.count(FLEX)


def real_lineup(roster_positions: list | None, starters: list | None) -> dict[str, str] | None:
    """player id -> the slot he is in (RB, WR, TE or FLEX) in your real lineup; None when it isn't known.
    Sleeper's `starters` is aligned with `roster_positions`; an empty slot holds "0"."""
    if not starters:
        return None
    out = {}
    for slot, pid in zip([str(p).upper() for p in roster_positions or []], starters, strict=False):
        if slot in (*FLEX_POSITIONS, FLEX) and pid not in (None, "0"):
            out[str(pid)] = slot
    return out


def best_lineup(mu: dict[str, float], pos: dict[str, str], need: dict[str, int], n_flex: int) -> dict[str, str]:
    """player id -> slot for the lineup with the highest total μ among the players of `mu`.

    Greedy and exact: walking the players from the highest μ down, each takes a free dedicated slot at his own
    position; the best players then left fill the FLEX slots. Any lineup uses `need[p]` players of position p
    plus `n_flex` more, and the best such set is the top `need[p]` at each position plus the best of the rest."""
    order = sorted(mu, key=lambda pid: (-mu[pid], pid))
    left, out = dict(need), {}
    for pid in order:
        if left.get(pos[pid], 0) > 0:
            out[pid] = pos[pid]
            left[pos[pid]] -= 1
    for pid in [p for p in order if p not in out][: max(0, n_flex)]:
        out[pid] = FLEX
    return out


def panel(roster: dict, pos: dict[str, str], cons: dict[str, dict], statuses: dict[str, PlayerStatus],
          waiver_ids: list[str], roster_positions: list | None, starters: list | None, threshold: float,
          open_spots: int | None = None, sigma_out: float = 0.0) -> dict:  # fmt: skip
    """The FLEX part of the roster panel, in the shape `roster.panel` gives one slot.

    `pos[pid]` = RB, WR or TE for every flex-eligible player; `cons[pid]` = his μ, σ and swing; `statuses` =
    your players' status (a locked one as at his kickoff); `waiver_ids` = the available, playable players with a
    μ, best first. `starts` maps each player of your best lineup to his slot. A badge names the player W would
    replace in `over` (None: W fills an empty slot)."""
    reserve, taxi = set(roster.get("reserve") or []), set(roster.get("taxi") or [])
    here = [pid for pid in roster.get("players") or [] if pid in pos]
    need, n_flex = slots_needed(roster_positions)
    now_in = real_lineup(roster_positions, starters)

    def sp(pid: str) -> float:
        out = float(cons[pid].get("swing") or sigma_out)
        return math.sqrt(cons[pid]["sigma"] ** 2 + out * out)

    def locked(pid: str) -> bool:
        return pid in statuses and statuses[pid].locked

    comparable = [pid for pid in here if pid not in reserve and pid in cons and statuses[pid].comparable]
    # settled players: a locked starter keeps his slot, a locked bench player can't start (lineup known)
    fixed = {pid: slot for pid, slot in (now_in or {}).items() if pid in here and locked(pid)}
    free = [pid for pid in comparable if pid not in fixed and not (now_in is not None and locked(pid))]
    for slot in fixed.values():
        if slot == FLEX:
            n_flex -= 1
        else:
            need[slot] -= 1
    mu = {pid: cons[pid]["mu"] for pid in free}
    mine = best_lineup(mu, pos, need, n_flex)
    open_slots = sum(max(0, n) for n in need.values()) + max(0, n_flex) - len(mine)

    badges: dict[str, dict] = {}
    for w in waiver_ids:
        with_w = best_lineup({**mu, w: cons[w]["mu"]}, pos, need, n_flex)
        if w not in with_w:
            continue
        out = next((pid for pid in mine if pid not in with_w), None)
        mu_out, sp_out = (cons[out]["mu"], sp(out)) if out else (0.0, 0.0)  # an empty slot scores 0
        p = p_outscores(cons[w]["mu"], sp(w), mu_out, sp_out)
        if p < threshold:
            continue
        action = "add" if open_spots is None or open_spots > 0 else "choose_drop"
        badges[w] = {"badge": "START", "over": out, "p": round(p, 3), "action": action, "drop": None,
                     "reference": False, "why": [], "slot": with_w[w]}  # fmt: skip
    starts = {**fixed, **mine}
    return {
        "players": here,
        "reserve": sorted(pid for pid in here if pid in reserve),
        "taxi": sorted(pid for pid in here if pid in taxi),
        "starter": None,  # no single starter at flex: see `starts`
        "other": None,
        "starts": starts,
        "open_slots": open_slots,
        "count": sum(1 for pid in here if pid not in reserve),
        "limit": None,
        "open_spots": open_spots,
        "starter_locked": False,
        "lineup_starter": None,
        "badges": badges,
    }
