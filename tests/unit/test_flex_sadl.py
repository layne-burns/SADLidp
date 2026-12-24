"""SADL's own FLEX tab (D27, added 2026-12-24), end to end and offline: the primary league asks for it with
`[league] flex = true`. The page gains the tab and nothing else changes; the numbers are in SADL's points,
tight-end bonus included; a quarterback in the superflex keeps it; both leagues share one Sleeper request; a flex
failure costs the tab alone. The players are test_flex_league.py's (real week-16 lines, relabelled as week 5)."""

import copy
import json
import re
import shutil
from pathlib import Path

import pytest
from test_flex_league import (
    BOSTON,
    CFG_ON,
    CORUM,
    FLOWERS,
    FP_URL,
    KELCE,
    LAPORTA,
    MY_FLEX,
    PAGE,
    PROJ,
    TUCKER,
    TUCKER_LINE,
    WILLIAMS,  # fmt: skip
    WILSON,
    FlexClient,
    flex_routes,
)
from test_leagues import CFG_ONE, files
from test_sync_site import LEAGUE, LID, NOW, ROSTERS

from sadlidp import flex, scoring
from sadlidp.config import load_config
from sadlidp.replay import replay_week
from sadlidp.site.build import build_all
from sadlidp.sleeper import API, V1
from sadlidp.sync import run_sync

SWING = load_config(Path(__file__).parents[2] / "config" / "sadl.toml")["league"]["flex_swing"]
CFG_SADL = {**CFG_ONE, "league": {**CFG_ONE["league"], "flex": True, "flex_swing": SWING}}
CFG_BOTH = {**CFG_SADL, "leagues": CFG_ON["leagues"]}
SC = LEAGUE["scoring_settings"]
PPR_URL = "https://www.fantasypros.com/nfl/rankings/ppr-flex.php"
QB = {"position": "QB", "fantasy_positions": ["QB"], "status": "Active", "active": True, "injury_status": None}
#            QB    RB      RB        WR       WR      TE       SUPER_FLEX K  DL  LB  DB
LINEUP = ["qb1", TUCKER, WILLIAMS, FLOWERS, WILSON, LAPORTA, "qb2", "0", "0", "0", "0"]


def sadl_routes(starters=LINEUP, qb2_team="BUF", **over) -> dict:
    """The two-league flex world where I also roster its RBs, WRs and TEs, and two quarterbacks, in SADL."""
    r = flex_routes()
    r[f"{V1}/players/nfl"].update(qb1={**QB, "team": "BUF"}, qb2={**QB, "team": qb2_team})
    rosters = copy.deepcopy(ROSTERS)
    rosters[0]["players"] = [*rosters[0]["players"], *MY_FLEX, "qb1", "qb2"]
    r[f"{V1}/league/{LID}/rosters"] = rosters
    r[f"{V1}/league/{LID}/matchups/5"] = [{"roster_id": rosters[0]["roster_id"], "starters": starters}]
    r[PPR_URL] = PAGE.replace('"scoring": "HALF"', '"scoring": "PPR"')
    r.update(over)
    return r


def sync(cfg, data: Path, **kw) -> tuple[dict, FlexClient]:
    client = FlexClient(sadl_routes(**kw))
    assert run_sync(cfg, data, data.parent / f"c-{data.name}", NOW, client=client, log=lambda m: None).synced
    return json.loads((data / "2026" / "week05" / "consensus.json").read_text()), client


@pytest.fixture(scope="module")
def worlds(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("sadlflex")
    return tmp, sync(CFG_ONE, tmp / "off")[0], sync(CFG_SADL, tmp / "on")[0]


def mine(page: dict) -> dict[str, dict]:
    return {p["id"]: p for p in page["my_idps"]["FLEX"]["players"]}


def test_sadls_page_gains_the_tab_and_every_other_number_stays(worlds):
    tmp, was, now = worlds
    off, on = files(tmp / "off"), files(tmp / "on")
    assert {k for k in off if off[k] != on[k]} == {"2026/week05/consensus.json"}
    assert all(k.startswith("2026/week05/flex/") for k in set(on) - set(off))
    for part in ("positions", "my_idps"):
        assert "FLEX" not in was[part] and {k: v for k, v in now[part].items() if k != "FLEX"} == was[part]
    assert {k: v for k, v in now["sources"].items() if v.get("group") != "flex"} == was["sources"]


def test_the_numbers_are_sadls_points_with_the_tight_end_bonus(worlds):
    page = worlds[2]
    te = next(r["stats"] for r in PROJ if r["player_id"] == LAPORTA)
    parts = {p["source"]: p for p in mine(page)[LAPORTA]["breakdown"]["parts"]}
    assert parts["Sleeper"]["pts"] == pytest.approx(scoring.points(te, SC), abs=0.01)
    assert scoring.points(te, SC) - scoring.points(te, {**SC, "bonus_rec_te": 0}) == pytest.approx(0.5 * te["rec"])
    assert page["flex"]["rec"] == 1.0 and page["flex"]["swing"]["a"] == SWING["a"]  # SADL's own range numbers


def test_a_rank_is_read_without_the_bonus_which_is_then_added_back(worlds, tmp_path):
    """The experts' list knows nothing of SADL's bonus: with it, each tight end's rank is worth exactly his own
    projected bonus more than without it, and no RB or WR moves."""
    plain = {**LEAGUE, "scoring_settings": {**SC, "bonus_rec_te": 0.0}}
    sync(CFG_SADL, tmp_path / "plain", **{f"{V1}/league/{LID}": plain})
    a, b = (json.loads((d / "2026/week05/flex/frozen.json").read_text())["players"]
            for d in (tmp_path / "plain", worlds[0] / "on"))  # fmt: skip
    rec = {r["player_id"]: r["stats"].get("rec", 0) for r in PROJ}
    ranked = [pid for pid in a if "fp_flex" in a[pid]["parts"]]
    assert {a[pid]["pos"] for pid in ranked} == {"RB", "WR", "TE"}
    for pid in ranked:
        bonus = 0.5 * rec[pid] if a[pid]["pos"] == "TE" and "sleeper_flex" in a[pid]["parts"] else 0.0
        assert b[pid]["parts"]["fp_flex"] - a[pid]["parts"]["fp_flex"] == pytest.approx(bonus, abs=0.002), pid


def test_a_quarterback_in_the_superflex_keeps_it(worlds, tmp_path):
    starts = {pid: p["starts"] for pid, p in mine(worlds[2]).items() if p["starts"]}
    assert sorted(starts.values()) == ["RB", "RB", "TE", "WR", "WR"] and starts[LAPORTA] == "TE"
    assert starts.get(KELCE) is None and worlds[2]["flex"]["super_flex"] == "QB"  # Kelce is on bye
    site = tmp_path / "site"
    build_all(worlds[0] / "on", site, CFG_SADL)
    html = (site / "index.html").read_text()
    assert 'id="panel-FLEX"' in html and "Your superflex is left out" in html


def test_sadl_has_no_flex_spot_so_its_tab_is_called_rb_wr_te(worlds, tmp_path):
    build_all(worlds[0] / "on", tmp_path, CFG_SADL)
    html = (tmp_path / "index.html").read_text()
    assert worlds[2]["flex"]["label"] == "RB/WR/TE" and '<label for="tab-FLEX">RB/WR/TE</label>' in html
    text = re.sub(r"<[^>]+>", " ", re.sub(r"<style.*?</style>", " ", html, flags=re.S))
    # the one FLEX left is FantasyPros' own list, in a player's breakdown ("FLEX rank #31")
    assert "RB/WR/TE sources" in text and not re.search(r"flex(?! rank #)", text.replace("superflex", ""), re.I)
    assert "Travis Kelce (TE) is on bye." in text  # a heads-up names the player's own position


def test_a_superflex_without_a_quarterback_who_can_play_is_a_flex(tmp_path):
    with_receiver = [*LINEUP[:6], BOSTON, *LINEUP[7:]]
    for name, kw in (("receiver", {"starters": with_receiver}), ("bye", {"qb2_team": "KC"})):
        page, _ = sync(CFG_SADL, tmp_path / name, **kw)
        starts = sorted(p["starts"] for p in mine(page).values() if p["starts"])
        assert starts == ["RB", "RB", "SUPERFLEX", "TE", "WR", "WR"] and page["flex"]["super_flex"] == "FLEX", name


def test_both_leagues_share_one_sleeper_request(tmp_path):
    _, client = sync(CFG_BOTH, tmp_path / "both")
    asked = [u for u in client.calls if "position[]=RB" in u or "-flex.php" in u]
    assert sorted(u.split("?")[0] for u in asked) == [f"{API}/projections/nfl/2026/5", FP_URL, PPR_URL]
    crooked = json.loads((tmp_path / "both/leagues/crooked/2026/week05/consensus.json").read_text())
    assert crooked["flex"]["rec"] == 0.5 and "super_flex" not in crooked["flex"]
    assert mine(crooked)[CORUM]["mu"] < mine(json.loads(
        (tmp_path / "both/2026/week05/consensus.json").read_text()))[CORUM]["mu"]  # fmt: skip


def test_a_past_weeks_page_scores_the_flex_players_in_sadls_points(worlds, tmp_path):
    data, site = tmp_path / "data", tmp_path / "site"
    shutil.copytree(worlds[0] / "on", data)
    wk = data / "2026" / "week05"
    defender = worlds[2]["positions"]["DB"]["tiers"][0]["players"][0]["id"]

    def save(path, stats):
        path.write_text(json.dumps({"week": 5, "captured_at": "2026-10-20T12:00:00+00:00", "stats": stats}))

    def past() -> dict:
        build_all(data, site, CFG_SADL)
        page = json.loads((site / "data-2026-05.json").read_text())
        db = next(p for p in page["positions"]["DB"]["tiers"][0]["players"] if p["id"] == defender)
        return {**{pid: p["result"] for pid, p in mine(page).items()}, defender: db["result"]}

    save(wk / "actuals.json", {defender: {"gp": 1.0, "idp_tkl_solo": 4.0}})
    frozen = json.loads((wk / "flex" / "frozen.json").read_text())
    frozen["players"][defender] = {}  # a two-way player: the flex tab lists him too
    (wk / "flex" / "frozen.json").write_text(json.dumps(frozen))
    (data / "2026" / "week06").mkdir()
    (data / "2026" / "week06" / "consensus.json").write_text(json.dumps({**worlds[2], "week": 6}))
    before = past()  # the flex results aren't saved yet: said so, and SADL's own line for the defender stands
    assert before[TUCKER]["state"] == "unavailable" and before[defender]["state"] == "final"
    save(wk / "flex" / "actuals.json", {TUCKER: TUCKER_LINE})
    after = past()
    assert after[TUCKER] == {"pts": pytest.approx(scoring.points(TUCKER_LINE, SC)), "state": "final"}
    assert after[WILSON]["state"] == "dnp" and after[defender] == before[defender]


def test_a_failure_costs_sadls_tab_alone(worlds, tmp_path, monkeypatch):
    monkeypatch.setattr(flex.page, "fragment", lambda *a, **kw: 1 / 0)
    page, _ = sync(CFG_SADL, tmp_path / "broken")
    assert page == worlds[1]  # the page as it is without the tab


def test_a_rebuilt_week_asks_for_no_flex(worlds, tmp_path):
    data = tmp_path / "data"
    sync(CFG_ONE, data)
    out = replay_week(CFG_SADL, data, 2026, 5, [], FlexClient(sadl_routes()).routes[f"{V1}/players/nfl"],
                      log=lambda m: None)  # fmt: skip
    page = json.loads(out.read_text())
    assert "FLEX" not in page["positions"] and not any("flex" in w.lower() for w in page["warnings"])
