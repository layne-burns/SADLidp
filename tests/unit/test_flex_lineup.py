"""The flex roster rule (D27): the best lineup really is the best, and a START names the player who would leave it."""

import itertools
import random

from sadlidp.flex import lineup
from sadlidp.pool import PlayerStatus
from sadlidp.positions import FLEX
from sadlidp.roster import p_outscores

RP = ["QB", "RB", "RB", "WR", "WR", "WR", "TE", "FLEX", "K", "DEF", "BN", "BN", "BN", "BN", "BN", "BN"]  # Crooked
NEED, N_FLEX = {"RB": 2, "WR": 3, "TE": 1}, 1
LOCKED = PlayerStatus(reasons=["locked"])


def roster(spec: str) -> tuple[dict, dict]:
    """ "r1=RB:15 w1=WR:12" -> (pos, cons), every player with σ 1 and swing 6."""
    pos, cons = {}, {}
    for item in spec.split():
        pid, rest = item.split("=")
        p, mu = rest.split(":")
        pos[pid], cons[pid] = p, {"mu": float(mu), "sigma": 1.0, "swing": 6.0}
    return pos, cons


MINE = "r1=RB:15 r2=RB:14 r3=RB:13 w1=WR:13 w2=WR:12 w3=WR:9 t1=TE:10 w4=WR:8 t2=TE:7"


def run(spec: str, waiver: str, statuses=None, starters=None, spots=0, mine=None):
    pos, cons = roster(spec + " " + waiver)
    mine = mine or [item.split("=")[0] for item in spec.split()]
    st = {pid: PlayerStatus() for pid in mine} | (statuses or {})
    order = [item.split("=")[0] for item in waiver.split()]
    return lineup.panel({"players": mine}, pos, cons, st, order, RP, starters, 0.6, spots), cons


def test_roster_slots_and_the_real_lineup_are_read_from_sleeper():
    assert lineup.slots_needed(RP) == (NEED, 1)
    starters = ["q", "r1", "r2", "w1", "w2", "0", "t1", "r3", "k", "DET"]
    assert lineup.real_lineup(RP, starters) == {
        "r1": "RB",
        "r2": "RB",
        "w1": "WR",
        "w2": "WR",
        "t1": "TE",
        "r3": "FLEX",
    }
    assert lineup.real_lineup(RP, None) is None and lineup.real_lineup(RP, []) is None


def test_a_superflex_is_the_quarterbacks_while_one_who_can_play_is_in_it():
    sadl, pos = ["QB", "RB", "WR", "TE", "SUPER_FLEX", "K"], {"r1": "RB", "r2": "RB", "w1": "WR", "t1": "TE"}

    def read(last, can_play=lambda pid: True):
        starters = None if last is None else ["q1", "r1", "w1", "t1", last, "k"]
        return lineup.this_weeks_slots(sadl, starters, pos, can_play)[4]

    assert read("q2") == "QB" and read(None) == "QB"  # a quarterback has it; no lineup known: taken to be his
    assert read("r2") == FLEX and read("0") == FLEX  # a back has it; nobody does
    assert read("q2", can_play=lambda pid: pid != "q2") == FLEX  # its quarterback is out or on bye
    assert lineup.this_weeks_slots(RP, None, pos, lambda pid: True) == RP  # a league without one: unchanged


def test_the_greedy_lineup_has_the_highest_total_of_any_legal_lineup():
    rng = random.Random(27)
    for _ in range(300):
        n = rng.randint(3, 10)
        pos = {f"p{i}": rng.choice(["RB", "WR", "TE"]) for i in range(n)}
        mu = {pid: round(rng.uniform(1, 20), 1) for pid in pos}
        got = lineup.best_lineup(mu, pos, NEED, N_FLEX)
        best = 0.0
        for k in range(1, 8):  # every set of players that fits the slots: extras over a position's slots go to FLEX
            for chosen in itertools.combinations(pos, k):
                over = sum(max(0, sum(pos[p] == x for p in chosen) - NEED[x]) for x in NEED)
                if over <= N_FLEX:
                    best = max(best, sum(mu[p] for p in chosen))
        assert abs(sum(mu[p] for p in got) - best) < 1e-9, (pos, mu, got)
        used = {x: sum(1 for p, s in got.items() if s == x) for x in (*NEED, FLEX)}
        assert all(used[x] <= NEED[x] for x in NEED) and used[FLEX] <= N_FLEX
        assert all(s in (pos[p], FLEX) for p, s in got.items())  # nobody starts at another position's slot


def test_my_lineup_fills_the_dedicated_slots_then_the_flex():
    pnl, _ = run(MINE, "")
    assert pnl["starts"] == {"r1": "RB", "r2": "RB", "w1": "WR", "w2": "WR", "w3": "WR", "t1": "TE", "r3": "FLEX"}
    assert pnl["open_slots"] == 0 and pnl["badges"] == {} and pnl["limit"] is None and pnl["starter"] is None


def test_a_start_names_the_player_who_leaves_the_lineup_not_the_one_whose_slot_is_taken():
    """A waiver RB projected 18 takes an RB slot and my second back (14) slides to FLEX. The player who drops out
    is the old FLEX back (13), not my weakest starter (the third WR, 9): a back can't take a WR slot."""
    pnl, cons = run(MINE, "x=RB:18")
    b = pnl["badges"]["x"]
    assert (b["badge"], b["over"], b["slot"]) == ("START", "r3", "RB")
    sp = (1.0 + 36.0) ** 0.5
    assert b["p"] == round(p_outscores(18.0, sp, 13.0, sp), 3) and b["p"] >= 0.6
    assert b["action"] == "choose_drop" and b["drop"] is None and not b["reference"]  # roster full: you choose


def test_no_badge_for_a_player_who_would_not_start_or_whose_edge_is_a_coin_flip():
    pnl, _ = run(MINE, "a=WR:8.5 b=WR:10 c=TE:10.5")
    # a (8.5) is below every starter; b (10) and c (10.5) would start, but beat w3 (9) / t1 (10) far under 60%
    assert pnl["badges"] == {}
    pnl, _ = run(MINE, "d=WR:13")  # 4 points over w3 with a spread of about 8.6: phi(4/8.6) = 0.68
    assert pnl["badges"]["d"]["over"] == "w3" and 0.6 <= pnl["badges"]["d"]["p"] < 0.75


def test_an_empty_slot_is_filled_outright():
    pnl, cons = run("r1=RB:15 r2=RB:14 w1=WR:13 w2=WR:12 w3=WR:9 r3=RB:13", "t=TE:6", spots=2)
    assert pnl["open_slots"] == 1 and "t1" not in pnl["starts"]
    b = pnl["badges"]["t"]
    assert b["over"] is None and b["slot"] == "TE" and b["action"] == "add"
    assert b["p"] == round(p_outscores(6.0, 37**0.5, 0.0, 0.0), 3)


def test_roster_room_decides_the_action():
    assert run(MINE, "x=RB:18", spots=1)[0]["badges"]["x"]["action"] == "add"
    assert run(MINE, "x=RB:18", spots=None)[0]["badges"]["x"]["action"] == "add"  # unknown: taken as room
    assert run(MINE, "x=RB:18", spots=0)[0]["badges"]["x"]["action"] == "choose_drop"


def test_a_player_whose_game_started_is_settled():
    starters = ["q", "r1", "r2", "w1", "w2", "w3", "t1", "r3", "k", "DET"]
    # r3, my FLEX, has kicked off: he keeps the slot, so a waiver RB at 18 now pushes out r2 (14), not r3 (13)
    pnl, _ = run(MINE, "x=RB:18", statuses={"r3": LOCKED}, starters=starters)
    assert pnl["starts"]["r3"] == "FLEX" and pnl["badges"]["x"]["over"] == "r2"
    # w4 on my bench has kicked off: he can't start, even projected above a starter
    spec = MINE.replace("w4=WR:8", "w4=WR:20")
    pnl, _ = run(spec, "", statuses={"w4": LOCKED}, starters=starters)
    assert "w4" not in pnl["starts"] and pnl["starts"]["w3"] == "WR"
    # with no lineup known, a locked player counts on his number at kickoff
    pnl, _ = run(spec, "", statuses={"w4": LOCKED}, starters=None)
    assert pnl["starts"]["w4"] == "WR" and "w3" not in pnl["starts"]


def test_reserve_and_unavailable_players_never_start():
    pos, cons = roster(MINE)
    st = {pid: PlayerStatus() for pid in pos} | {"r1": PlayerStatus(reasons=["Out"])}
    pnl = lineup.panel({"players": list(pos), "reserve": ["w1"]}, pos, cons, st, [], RP, None, 0.6, 0)
    assert "r1" not in pnl["starts"] and "w1" not in pnl["starts"]
    assert pnl["reserve"] == ["w1"] and pnl["count"] == len(pos) - 1
