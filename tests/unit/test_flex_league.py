"""The flex stage (D27), end to end and offline: the same three syncs (pre-waiver, Thursday game kicked off,
Thursday game final) with the Crooked league's flex off and on. Flex must change nothing outside its own
folder and the league's page data; the tab must show my lineup in the league's own scoring; a locked player
keeps his numbers; and a flex failure must cost the FLEX tab alone.

The flex world is the trimmed real week-16 responses relabelled as the fixture's week 5: TB @ DAL is its
Thursday game (Sean Tucker, Javonte Williams), KC and CAR are on bye (Travis Kelce, Tommy Tremble)."""

import copy
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_kickers_isolation import MINE
from test_leagues import CFG_ONE, CLID, CROOKED, DefClient, def_routes, files
from test_sync_site import FIXTURES, FRIDAY, ME, NOW, SCHED, TNF

from sadlidp import flex, scoring
from sadlidp.net import Response
from sadlidp.site.build import build_all, flex_results
from sadlidp.sleeper import API, V1
from sadlidp.sync import run_sync

PROJ = json.loads((FIXTURES / "sleeper_flex_projections_week16_trimmed.json").read_text())
PAGE = (FIXTURES / "fp_flex_week16_trimmed.html").read_text().replace('"week": "16"', '"week": "5"')
FLEX_ROUTE = f"{API}/projections/nfl/2026/5#FLEX"
FP_URL = "https://www.fantasypros.com/nfl/rankings/half-point-ppr-flex.php"
SC = CROOKED["scoring_settings"]
TABLE = {"names": [CROOKED["name"]], "league_id": CLID, "label": "Crooked"}
CFG_OFF = {**CFG_ONE, "leagues": {"crooked": TABLE}}
CFG_ON = {**CFG_ONE, "leagues": {"crooked": {**TABLE, "flex": True}}}
TUCKER, CORUM, WILLIAMS, MARKS = "9506", "11586", "7588", "12474"  # RB: TB, LAR, DAL, HOU
FLOWERS, WILSON, BOSTON, AYOMANOR = "9997", "8146", "13346", "12499"  # WR
KELCE, LAPORTA, HENDERSON, TRACY, TREMBLE = "1466", "10859", "12529", "11655", "7694"
MY_FLEX = [TUCKER, CORUM, WILLIAMS, MARKS, FLOWERS, WILSON, BOSTON, AYOMANOR, KELCE, LAPORTA, HENDERSON]
THEIRS = ["9221", "9488", "7594", "4034"]  # rostered by another team
TUCKER_LINE = {"gp": 1.0, "rush_att": 18.0, "rush_yd": 80.0, "rush_td": 1.0, "rec": 2.0, "rec_yd": 20.0}  # 17.0 here


class FlexClient(DefClient):
    """DefClient that also tells the flex request apart: it is served from the route ending "#FLEX"."""

    def get(self, url, **kw):
        if "position[]=RB" not in url:
            return super().get(url, **kw)
        self.calls.append(url)
        body = self.routes.get(url.split("?")[0] + "#FLEX", 404)
        if isinstance(body, int):
            return Response(url=url, final_url=url, status=body)
        return Response(url=url, final_url=url, status=200, body=json.dumps(body).encode())


def flex_routes(step: int = 0, times: dict | None = None, **over) -> dict:
    """The two-league world plus the flex players, their projections and the FantasyPros flex page. From the
    second sync on (`step` >= 1) Sleeper doubles Tucker's and Corum's projections, and the last one has Tucker's
    real line. `times` multiplies a player's projection in every sync."""
    r = def_routes()
    players, rows = r[f"{V1}/players/nfl"], []
    scale = {**({TUCKER: 2.0, CORUM: 2.0} if step >= 1 else {}), **(times or {})}
    for row in copy.deepcopy(PROJ):
        pid, p = row["player_id"], row["player"]
        # (a few are already in the fixture's players DB, rostered in SADL: their record is brought to this week)
        players[pid] = {**players.get(pid, {}),
                        "full_name": f"{p['first_name']} {p['last_name']}", "first_name": p["first_name"],
                        "last_name": p["last_name"], "position": p["position"],
                        "fantasy_positions": p["fantasy_positions"], "team": row["team"],
                        "status": "Active" if row["team"] else "Inactive", "active": bool(row["team"]),
                        "injury_status": p["injury_status"]}  # fmt: skip
        opp = SCHED.opponent(row["team"], 5)
        row.update(week=5, opponent=opp.lstrip("@") if opp else None)
        if not opp:
            row["stats"] = {}  # no game in week 5: Sleeper sends a placeholder
        row["stats"] = {k: v * (scale.get(pid, 1.0) if k != "gp" else 1.0) for k, v in row["stats"].items()}
        rows.append(row)
    r[FLEX_ROUTE], r[FP_URL] = rows, PAGE
    mine = {"roster_id": 1, "owner_id": ME, "players": [MINE, "KC", "DET", *MY_FLEX], "reserve": [HENDERSON],
            "taxi": [], "starters": [MINE, "DET"]}  # fmt: skip
    theirs = {"roster_id": 2, "owner_id": "x", "players": ["TB", "MIN", *THEIRS], "reserve": [], "taxi": []}
    r[f"{V1}/league/{CLID}/rosters"] = [mine, theirs]
    if step == 2:
        r[f"{V1}/stats/nfl/regular/2026/5"] = {TUCKER: TUCKER_LINE}
    r.update(over)
    return r


def run(cfg, data: Path, cache: Path, steps=((NOW, False), (TNF, True), (FRIDAY, True)), **kw) -> list:
    return [run_sync(cfg, data, cache, now, force=force, client=FlexClient(flex_routes(i, **kw)), log=lambda m: None)
            for i, (now, force) in enumerate(steps)]  # fmt: skip


def page_of(data: Path) -> dict:
    return json.loads((data / "leagues" / "crooked" / "2026" / "week05" / "consensus.json").read_text())


def projected(pid: str, times: float = 1.0) -> float:
    """His fixture projection in Crooked's points."""
    return times * scoring.points(next(r for r in PROJ if r["player_id"] == pid)["stats"], SC)


@pytest.fixture(scope="module")
def worlds(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("flex")
    return tmp, run(CFG_OFF, tmp / "off", tmp / "c1"), run(CFG_ON, tmp / "on", tmp / "c2")


def test_flex_changes_nothing_outside_its_own_folder_and_the_leagues_page(worlds):
    tmp, off, on = worlds
    assert files(tmp / "off") == files(tmp / "on")  # every SADL and shared file, run.json and frozen.json included
    assert [o.warnings for o in off] == [o.warnings for o in on]
    a, b = (files(tmp / w / "leagues" / "crooked" / "2026", skip_leagues=False) for w in ("off", "on"))
    added = sorted(set(b) - set(a))
    assert added == [f"week05/flex/{name}.json" for name in ("badges", "frozen", "sources/fp_flex",
                                                           "sources/sleeper_flex", "tiers_log")]  # fmt: skip
    changed = sorted(k for k in a if a[k] != b[k])
    assert changed == ["week05/consensus.json"]  # the league's page data gains the tab; its logs are untouched
    was, now = page_of(tmp / "off"), page_of(tmp / "on")
    assert sorted(now["positions"]) == ["DEF", "FLEX", "K"] and sorted(now["my_idps"]) == ["DEF", "FLEX", "K"]
    for part in ("positions", "my_idps"):
        assert {k: v for k, v in now[part].items() if k != "FLEX"} == was[part]
    assert {k: v for k, v in now["sources"].items() if v.get("group") != "flex"} == was["sources"]
    assert now["sigma_out"] == {**was["sigma_out"], "FLEX": 5.0} and now["warnings"] == was["warnings"]
    rest = ("positions", "my_idps", "sources", "sigma_out", "warnings", "flex")
    assert {k: v for k, v in now.items() if k not in rest} == {k: v for k, v in was.items() if k not in rest}
    assert all(o.leagues["crooked"]["flex"]["status"] == "rendered" for o in on)
    assert not any("flex" in o.leagues["crooked"] for o in off)  # opt-in: a league without `flex = true` is as before


def test_the_tab_shows_my_lineup_in_the_leagues_own_scoring(worlds):
    page = page_of(worlds[0] / "on")
    mine = page["my_idps"]["FLEX"]
    cards = {p["id"]: p for p in mine["players"]}
    assert set(cards) == set(MY_FLEX) and mine["count"] == 10 and mine["limit"] is None  # Henderson is on IR
    assert all(p["slot"] == "FLEX" and p["pos"] in ("RB", "WR", "TE") for p in cards.values())
    assert cards[KELCE]["unavailable"] == ["bye"] and cards[KELCE]["starts"] is None
    assert cards[LAPORTA]["starts"] == "TE"  # the other tight end steps in
    assert cards[HENDERSON]["reserve"] and cards[HENDERSON]["starts"] is None
    lineup = sorted(p["starts"] for p in cards.values() if p["starts"])
    assert lineup == ["FLEX", "RB", "RB", "TE", "WR", "WR", "WR"] and mine["open_slots"] == 0
    starters = [p for p in mine["players"] if p["starts"]]
    assert mine["players"][: len(starters)] == starters  # the lineup first, then the bench
    bench = [p["mu"] for p in mine["players"] if not p["starts"] and p["mu"] is not None and not p["unavailable"]]
    flex_starter = next(p for p in starters if p["starts"] == "FLEX")
    assert all(flex_starter["mu"] >= m for m in bench)  # nobody on the bench is projected above the FLEX
    # a number is the league's own points: Sleeper's line scored at half a point per reception, 60% of μ,
    # and the experts' rank mapped onto that scale, 40%
    for pid in (WILSON, MARKS, LAPORTA):
        sl, fp = cards[pid]["breakdown"]["parts"]
        assert (sl["source"], sl["share"], fp["source"], fp["share"]) == ("Sleeper", 0.6, "FantasyPros", 0.4)
        assert sl["pts"] == round(projected(pid), 2) and fp["rank"] and fp["list"] == "FLEX"
        assert abs(cards[pid]["mu"] - (0.6 * sl["pts"] + 0.4 * fp["pts"])) < 0.02
        assert cards[pid]["floor"] < cards[pid]["mu"] < cards[pid]["ceiling"]
    assert page["flex"]["rec"] == 0.5 and page["flex"]["experts"] == 26
    assert {n: s["status"] for n, s in page["sources"].items() if s.get("group") == "flex"} == {
        "sleeper_flex": "ok", "fp_flex": "ok"}  # fmt: skip


def test_the_waiver_list_is_the_unrostered_playable_players_and_nobody_is_pushed(worlds):
    page = page_of(worlds[0] / "on")
    listed = [p for t in page["positions"]["FLEX"]["tiers"] for p in t["players"]]
    ids = {p["id"] for p in listed}
    assert ids and ids.isdisjoint({*MY_FLEX, *THEIRS}) and TREMBLE not in ids  # rostered; on bye
    assert [p["mu"] for p in listed] == sorted((p["mu"] for p in listed), reverse=True)
    assert all(p["slot"] == "FLEX" and p["pos"] in ("RB", "WR", "TE") and p["breakdown"]["parts"] for p in listed)
    assert page["my_idps"]["FLEX"]["suggestions"] == []  # no available player beats a starter 60% of the time


def test_a_flex_player_is_frozen_at_kickoff_and_scored_in_league_points(worlds):
    tmp = worlds[0]
    cards = {p["id"]: p for p in page_of(tmp / "on")["my_idps"]["FLEX"]["players"]}
    # Sleeper doubled both projections after TB @ DAL kicked off: Tucker (TB) keeps his number, Corum (LAR) moves
    assert cards[TUCKER]["breakdown"]["parts"][0]["pts"] == round(projected(TUCKER), 2)
    assert cards[CORUM]["breakdown"]["parts"][0]["pts"] == round(projected(CORUM, 2.0), 2)
    assert cards[TUCKER]["result"] == {"pts": 17.0, "state": "final"}  # 8 + 6 rushing, 1 + 2 receiving
    assert cards[WILLIAMS]["result"]["state"] == "dnp" and "result" in cards[CORUM] and cards[CORUM]["result"] is None
    frozen = json.loads((tmp / "on" / "leagues" / "crooked" / "2026" / "week05" / "flex" / "frozen.json").read_text())
    assert abs(frozen["players"][TUCKER]["parts"]["sleeper_flex"] - projected(TUCKER)) < 0.001
    assert frozen["players"][TUCKER]["pos"] == "RB" and frozen["players"][TUCKER]["reasons"] == []


def test_a_waiver_player_who_would_start_is_a_start_suggestion(tmp_path):
    """Tyrone Tracy (RB, unrostered) projected three times as high would start: at RB, pushing a back to FLEX
    and the old FLEX out. The suggestion names the player who leaves the lineup, and is logged."""
    data = tmp_path / "data"
    run(CFG_ON, tmp_path / "plain", tmp_path / "c0", steps=((NOW, False),))
    before = {p["id"]: p for p in page_of(tmp_path / "plain")["my_idps"]["FLEX"]["players"]}
    out = run(CFG_ON, data, tmp_path / "c1", steps=((NOW, False),), times={TRACY: 3.0})
    assert out[0].leagues["crooked"]["flex"]["status"] == "rendered"
    mine = page_of(data)["my_idps"]["FLEX"]
    (s,) = mine["suggestions"]
    old_flex = next(pid for pid, p in before.items() if p["starts"] == "FLEX")
    assert (s["player"]["id"], s["badge"], s["over"], s["slot"]) == (TRACY, "START", old_flex, "RB")
    assert s["p"] >= 0.6 and s["action"] == "add" and mine["open_spots"] == 3  # room on the roster: no drop needed
    assert mine["names"][old_flex] == before[old_flex]["name"]
    log = json.loads((data / "leagues" / "crooked" / "2026" / "week05" / "flex" / "badges.json").read_text())
    assert [e["w"] for e in log["badges"].values()] == [TRACY]
    site = tmp_path / "site"
    build_all(data, site, CFG_ON)
    html = (site / "crooked" / "index.html").read_text()
    assert re.findall(r'id="tab-(\w+)"', html) == ["K", "DEF", "FLEX"]
    assert "Tyrone Tracy" in html and "Flex sources" in html and "whose place in your lineup he would take" in html


def test_the_sadl_site_is_the_same_with_flex_on(worlds, tmp_path):
    tmp = worlds[0]
    build_all(tmp / "off", tmp_path / "off", CFG_OFF)
    build_all(tmp / "on", tmp_path / "on", CFG_ON)
    for path in sorted((tmp_path / "off").rglob("*")):
        if path.is_file() and "crooked" not in path.relative_to(tmp_path / "off").parts:
            assert (tmp_path / "on" / path.relative_to(tmp_path / "off")).read_bytes() == path.read_bytes(), path.name
    crook = (tmp_path / "on" / "crooked" / "index.html").read_text()
    assert 'id="panel-FLEX"' in crook and "start at FLEX" in crook and "RB, WR and TE in one list" in crook
    assert '<label for="tab-FLEX">FLEX</label>' in crook  # Crooked has a FLEX spot: its tab keeps the name
    assert "FLEX" not in (tmp_path / "off" / "crooked" / "index.html").read_text()


def test_a_flex_failure_costs_the_flex_tab_alone(worlds, tmp_path, monkeypatch):
    def boom(*a, **kw):
        raise RuntimeError("flex page broke")

    monkeypatch.setattr(flex.page, "fragment", boom)
    out = run(CFG_ON, tmp_path / "data", tmp_path / "c")
    assert all(o.synced and o.leagues["crooked"]["status"] == "rendered" for o in out)
    assert out[0].leagues["crooked"]["flex"] == {"status": "failed", "reason": "RuntimeError: flex page broke"}
    assert page_of(tmp_path / "data") == page_of(worlds[0] / "off")  # the K and DEF page, exactly as without flex
    assert files(tmp_path / "data") == files(worlds[0] / "off")


def test_with_both_flex_sources_down_the_tab_is_empty_and_says_why(tmp_path):
    out = run(CFG_ON, tmp_path / "data", tmp_path / "c", steps=((NOW, False),), **{FLEX_ROUTE: 503, FP_URL: 503})
    info = out[0].leagues["crooked"]["flex"]
    assert info["status"] == "rendered" and info["players"] == 0
    page = page_of(tmp_path / "data")
    assert page["positions"]["FLEX"]["tiers"] == [] and page["my_idps"]["FLEX"]["suggestions"] == []
    assert all(p["mu"] is None for p in page["my_idps"]["FLEX"]["players"])  # "no projection", never 0
    said = " | ".join(page["warnings"])
    assert "Sleeper flex: failed (HTTP 503)" in said and "FantasyPros flex: blocked (HTTP 503)" in said
    assert "no flex source has usable rows" in said


def test_flex_costs_two_requests_a_sync_and_reads_my_lineup_from_the_sync(tmp_path):
    """One Sleeper projections request and one FantasyPros page; the league's matchups are not asked for twice.
    With my real lineup known, a player I start whose game has kicked off keeps his slot."""
    starters = ["q", TUCKER, MARKS, FLOWERS, WILSON, BOSTON, LAPORTA, WILLIAMS, MINE, "DET"]  # Corum on my bench
    matchup = {f"{V1}/league/{CLID}/matchups/5": [{"roster_id": 1, "starters": starters}]}
    clients = [FlexClient(flex_routes(i, **matchup)) for i in range(2)]
    plain = [FlexClient(flex_routes(i, **matchup)) for i in range(2)]
    for cfg, group, name in ((CFG_ON, clients, "on"), (CFG_OFF, plain, "off")):
        for client, (now, force) in zip(group, ((NOW, False), (TNF, True)), strict=True):
            run_sync(cfg, tmp_path / name, tmp_path / f"c-{name}", now, force=force, client=client, log=lambda m: None)
    for on, off in zip(clients, plain, strict=True):
        extra = sorted(on.calls)
        for url in off.calls:
            extra.remove(url)
        assert extra == [f"{API}/projections/nfl/2026/5?season_type=regular&position[]=RB&position[]=WR&position[]=TE",
                         "https://www.fantasypros.com/nfl/rankings/half-point-ppr-flex.php?week=5"]  # fmt: skip
    cards = {p["id"]: p for p in page_of(tmp_path / "on")["my_idps"]["FLEX"]["players"]}
    # Thursday's game has started: Tucker and Williams (in my lineup) keep their slots; Corum, doubled by now and
    # my best back on paper, takes the one RB slot still open, and Marks, whom I started there, goes to the bench
    assert (cards[TUCKER]["starts"], cards[WILLIAMS]["starts"]) == ("RB", "FLEX")
    assert cards[CORUM]["starts"] == "RB" and cards[MARKS]["starts"] is None


def test_a_player_ruled_out_since_the_players_db_was_read_is_not_started(tmp_path):
    """Sleeper's players DB, read once a day, still calls LaPorta questionable. Today's projections say he is out and
    have no number for him, but the experts' list still ranks him: on that alone he would start, Kelce being on bye."""
    routes = flex_routes()
    row = next(r for r in routes[FLEX_ROUTE] if r["player_id"] == LAPORTA)
    row["player"]["injury_status"], row["stats"] = "Out", {}
    routes[f"{V1}/players/nfl"][LAPORTA]["injury_status"] = "Questionable"
    run_sync(CFG_ON, tmp_path / "data", tmp_path / "c", NOW, client=FlexClient(routes), log=lambda m: None)
    laporta = {p["id"]: p for p in page_of(tmp_path / "data")["my_idps"]["FLEX"]["players"]}[LAPORTA]
    assert laporta["mu"] is not None and laporta["unavailable"] == ["Out"] and laporta["starts"] is None


def test_a_league_gets_the_tab_only_if_it_asks_and_starts_an_rb_wr_or_te():
    assert flex.wanted({"flex": True}, CROOKED) and not flex.wanted({}, CROOKED) and not flex.wanted(None, CROOKED)
    assert flex.wanted({"flex": True}, {"roster_positions": ["QB", "RB", "WR", "TE", "SUPER_FLEX", "K", "BN"]})  # SADL
    assert not flex.wanted({"flex": True}, {"roster_positions": ["QB", "SUPER_FLEX", "K", "DL", "LB", "DB", "BN"]})


def test_past_weeks_flex_lines_are_saved_twice_and_read_in_league_points(tmp_path):
    base = tmp_path / "leagues" / "crooked"
    wdir = base / "2026" / "week05"
    (wdir / "flex").mkdir(parents=True)
    (wdir / "flex" / "frozen.json").write_text(json.dumps({"players": {TUCKER: {}, CORUM: {}}}))
    assert flex_results(wdir, SC) == {pid: {"pts": None, "state": "unavailable"} for pid in (TUCKER, CORUM)}
    calls = []

    def stats(season, week):
        calls.append(week)
        return {TUCKER: TUCKER_LINE, "someone else": {"gp": 1.0}}, None

    sleeper = SimpleNamespace(stats=stats)
    at = lambda day, hour: datetime(2026, 10, day, hour, tzinfo=UTC)  # noqa: E731
    assert flex.refresh_actuals(base, sleeper, 2026, 6, SCHED, at(13, 3)) == []  # Monday's game not 4 h old yet
    assert flex.refresh_actuals(base, sleeper, 2026, 6, SCHED, at(13, 5)) == [5]
    assert flex.refresh_actuals(base, sleeper, 2026, 6, SCHED, at(15, 12)) == []  # corrections still open: wait
    assert flex.refresh_actuals(base, sleeper, 2026, 6, SCHED, at(17, 5)) == [5]  # closed (Oct 17, 04:15 UTC): final
    assert flex.refresh_actuals(base, sleeper, 2026, 7, SCHED, at(20, 5)) == [] and calls == [5, 5]
    saved = json.loads((wdir / "flex" / "actuals.json").read_text())
    assert saved["stats"] == {TUCKER: TUCKER_LINE}  # only the week's flex players are kept
    assert flex_results(wdir, SC) == {TUCKER: {"pts": 17.0, "state": "final"}}  # Corum: no line, so "did not play"
