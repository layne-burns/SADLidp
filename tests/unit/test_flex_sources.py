"""The flex sources and numbers (D27) on trimmed real responses (2026 week 16, saved 2026-12-24): the two
adapters, the league's own scoring against Sleeper's official points, and the swing model."""

import json
from datetime import UTC, datetime
from types import SimpleNamespace

from test_sync_site import CFG, FIXTURES, FakeClient

from sadlidp import scoring
from sadlidp.flex.board import SWING_DEFAULT, swing_of, swing_settings
from sadlidp.positions import FLEX, PAGE_SLOTS, SLOTS, flex_position, group_of
from sadlidp.sources import fp_flex, registry, sleeper_flex
from sadlidp.sources.base import FetchContext
from sadlidp.sources.fp_ecr import parse_ecr

PROJ = json.loads((FIXTURES / "sleeper_flex_projections_week16_trimmed.json").read_text())
PAGE = (FIXTURES / "fp_flex_week16_trimmed.html").read_text()
TRUTH = json.loads((FIXTURES / "flex_week15_ground_truth.json").read_text())
CROOKED_SC = json.loads((FIXTURES / "sleeper_league_crooked.json").read_text())["scoring_settings"]
NOW = datetime(2026, 12, 24, 19, 0, tzinfo=UTC)
URL = "https://www.fantasypros.com/nfl/rankings/half-point-ppr-flex.php"


def players() -> dict:
    """Sleeper's players DB for the fixture: each projected player as Sleeper describes him."""
    return {r["player_id"]: {"full_name": f"{r['player']['first_name']} {r['player']['last_name']}",
                             "first_name": r["player"]["first_name"], "last_name": r["player"]["last_name"],
                             "position": r["player"]["position"], "fantasy_positions": r["player"]["fantasy_positions"],
                             "team": r["team"], "status": "Active", "active": True} for r in PROJ}  # fmt: skip


def ctx(routes=None, payload=PROJ, rec=0.5) -> FetchContext:
    answer = (payload, None) if payload is not None else (None, "HTTP 503")
    sleeper = SimpleNamespace(flex_projections=lambda season, week: answer)
    return FetchContext(FakeClient(routes or {URL: PAGE}), sleeper, 2026, 16, NOW, players(), {**CFG, "rec": rec})


def test_flex_is_a_page_slot_but_not_a_shared_slot():
    assert FLEX not in SLOTS and PAGE_SLOTS == (*SLOTS, FLEX)  # the shared consensus never sees it
    assert group_of(FLEX) == "flex" and registry.names_for("flex") == ("sleeper_flex", "fp_flex")
    assert registry.group_of_source("fp_flex") == "flex" and "fp_flex" not in registry.labels()
    assert flex_position({"position": "WR", "fantasy_positions": ["WR"]}) == "WR"
    assert flex_position({"position": "QB", "fantasy_positions": ["QB"]}) is None
    assert flex_position({"position": "DB", "fantasy_positions": ["DB", "WR"]}) == "WR"  # a two-way player


def test_sleeper_flex_keeps_real_rows_and_never_scores_a_placeholder_as_zero():
    res = sleeper_flex.fetch(ctx())
    real = [r for r in PROJ if r["stats"].get("gp") and r["opponent"]]
    assert res.ok and len(res.rows) == len(real) == 27 and len(res.no_projection_ids) == 3
    assert res.no_projection_ids.isdisjoint(res.rows) and res.universe == {FLEX: {"complete": False, "depth": None}}
    row = res.rows["9506"]  # Sean Tucker, RB TB
    assert row["pos"] == "RB" and row["team"] == "TB" and row["opponent"] == "ATL"
    assert not any(k.startswith(("pts_", "adp_")) for k in row["stats"])  # scored later, in the league's settings
    assert abs(scoring.points(row["stats"], CROOKED_SC) - 16.42) < 0.02  # the number the page shows for Sleeper


def test_sleeper_flex_reports_a_response_it_cannot_use():
    assert sleeper_flex.fetch(ctx(payload=None)).status == "failed"
    assert sleeper_flex.fetch(ctx(payload={"x": 1})).status == "parse_error"
    assert sleeper_flex.fetch(ctx(payload=[r for r in PROJ if not r["stats"].get("gp")])).status == "suspect"
    last = [{**r, "week": 15} for r in PROJ]
    res = sleeper_flex.fetch(ctx(payload=last))
    assert res.status == "not_yet_published" and res.week == 15 and not res.rows


def test_the_league_scoring_reproduces_sleepers_official_points():
    """Real week-15 lines of rostered Crooked players (a lost fumble, a 2-point catch, rushing and receiving
    touchdowns among them): Σ coefficient × stat equals the points Sleeper itself gave them in this league."""
    assert len(TRUTH) == 6
    for t in TRUTH:
        assert abs(scoring.points(t["stats"], CROOKED_SC) - t["official_points"]) < 0.005, t["name"]


def test_fp_flex_reads_the_page_nearest_the_leagues_scoring():
    assert [fp_flex.page_for(x) for x in (0, 0.25, 0.5, 1.0, None, "x")] == [
        "flex", "flex", "half-point-ppr-flex", "ppr-flex", "half-point-ppr-flex", "half-point-ppr-flex"]  # fmt: skip
    c = ctx(routes={"https://www.fantasypros.com/nfl/rankings/ppr-flex.php": PAGE}, rec=1.0)
    assert fp_flex.fetch(c).ok and len(c.client.calls) == 1 and "ppr-flex.php?week=16" in c.client.calls[0]


def test_fp_flex_matches_by_name_and_team_and_lists_whoever_it_cannot_match():
    c = ctx()
    res = fp_flex.fetch(c)
    listed = [p for p in parse_ecr(PAGE)["players"]]
    assert res.ok and len(c.client.calls) == 1  # one page, one request
    assert len(res.rows) == len(listed) - 1 == 27 and res.universe == {FLEX: {"complete": False, "depth": len(listed)}}
    unmatched = res.report["match"]["unmatched"]
    assert [u["name"] for u in unmatched] == ["Bam Knight"]  # listed in the report, never dropped silently
    tucker = res.rows["9506"]
    assert tucker["ranks"] == {FLEX: 15} and tucker["pos"] == "RB" and tucker["team"] == "TB"
    assert res.lists[FLEX]["9506"] == 15 and res.report["lists"][FLEX]["experts"] == 26
    assert res.published_at == datetime.fromtimestamp(parse_ecr(PAGE)["last_updated_ts"], UTC).isoformat()
    assert res.published_at.startswith("2026-12-24T18:37")  # 20 minutes before this test's clock


def test_fp_flex_reports_a_page_it_cannot_use():
    assert fp_flex.fetch(ctx(routes={URL: 503})).status == "blocked"
    assert fp_flex.fetch(ctx(routes={URL: "<html>no data</html>"})).status == "parse_error"
    last = PAGE.replace('"week": "16"', '"week": "15"').replace('"week": 16', '"week": 15')
    res = fp_flex.fetch(ctx(routes={URL: last}))
    assert res.status == "not_yet_published" and res.week == 15 and not res.rows
    nobody = FetchContext(FakeClient({URL: PAGE}), None, 2026, 16, NOW, {}, {**CFG, "rec": 0.5})
    assert fp_flex.fetch(nobody).status == "suspect"  # a list none of whose rows is a known player is not a week


def test_swing_grows_with_the_projection_and_reads_its_settings():
    coef = swing_settings(CFG)
    assert coef == swing_settings({}) == SWING_DEFAULT | {"lo": -0.84, "hi": 0.73}  # the config states the defaults
    s = [swing_of(mu, "RB", coef) for mu in (0, 4, 8, 12, 16)]
    assert s == sorted(s) and abs(s[0] - 1.96**0.5) < 1e-9 and abs(s[2] - 5.94) < 0.01  # sqrt(a + b·μ)
    assert swing_of(-3.0, "WR", coef) == swing_of(0.0, "WR", coef)  # a negative projection swings like zero
    own = swing_settings({"flex": {"lo": -1.0, "swing": {"a": {"TE": 2.0}}}})
    assert own["a"] == {"RB": 1.96, "WR": 2.82, "TE": 2.0} and own["lo"] == -1.0 and own["hi"] == 0.73
