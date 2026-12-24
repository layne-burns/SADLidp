"""A league's own flex consensus (SPEC.md D27): every RB, WR and TE in that league's scoring.

The same steps as the shared sync (§3 to §6), for one league: read each flex source, freeze its rows at each
player's kickoff, score the projections with the league's settings, turn the ranks into points on the
projection's scale (rankmap.py), blend them (consensus.py), and give each player his game-to-game swing. All
files are written under the league's week folder, in `flex/`: the shared consensus and every other league's
files are never touched.

The swing is not the IDP one. An IDP's swing comes from his projected stat mix; for an RB, WR or TE the size
of the projection itself says most of it: on Sleeper's 2024 and 2025 archives the spread of (actual −
projected) grows from about 2.5 points for a player projected under 3 to about 9 for one projected 16 or
more, and

    swing² = a_pos + b_pos · μ

fitted on one season gives 0.97 to 1.09 of the real spread on the other, and 0.89 to 1.10 on 2026 with
nothing refitted (`docs/research/flex.md`). The floor and ceiling are μ + lo·swing and μ + hi·swing, lo and
hi the 20th and 80th percentiles of (actual − projected)/swing on 2024–25; 2026 landed 20.5% below, 59.4%
inside and 20.1% above.
"""

from __future__ import annotations

import math
import traceback
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from .. import scoring, storage
from ..backfill import source_cfg
from ..consensus import consensus
from ..matching import load_nicknames, load_overrides
from ..pool import PlayerStatus
from ..positions import FLEX, FLEX_POSITIONS, flex_position
from ..rankmap import rank_values
from ..sources.base import SUSPECT, AdapterResult, FetchContext
from ..sources.fp_flex import flex_matcher
from ..sources.registry import DECLARED, FLEX_SOURCES

SWING_DEFAULT = {"a": {"RB": 1.96, "WR": 2.82, "TE": 1.39}, "b": {"RB": 4.16, "WR": 4.21, "TE": 4.01},
                 "lo": -0.84, "hi": 0.73}  # fmt: skip
FROZEN_KEYS = ("mu", "sigma", "min", "max", "n_sources", "eff", "parts", "ranks", "swing", "floor", "ceiling")


@dataclass
class Board:
    """One league's flex numbers for a week, and what they were made from."""

    players: dict[str, dict]  # the flex-eligible players (Sleeper's records), by id
    pos: dict[str, str]  # id -> RB, WR or TE
    cons: dict[str, dict] = field(default_factory=dict)  # id -> μ, σ, swing, floor, ceiling, eff, parts, ranks
    values: dict[str, dict[str, float]] = field(default_factory=dict)  # source -> id -> league points
    groups: dict[str, str] = field(default_factory=dict)  # source -> "projection" or "rank"
    source_rows: dict[str, dict] = field(default_factory=dict)
    rank_detail: dict[str, dict] = field(default_factory=dict)
    placeholders: dict[str, set] = field(default_factory=dict)
    sources: dict[str, dict] = field(default_factory=dict)  # source -> its run entry (the page footer)
    frozen: dict[str, dict] = field(default_factory=dict)  # id -> his record at his last sync before kickoff
    swing: dict = field(default_factory=dict)  # the swing settings in force
    warnings: list[str] = field(default_factory=list)


def swing_settings(cfg: dict) -> dict:
    """`[flex.swing]` (a and b per position) and `[flex]` lo and hi, over the fitted defaults."""
    table = cfg.get("flex") or {}
    s = table.get("swing") or {}
    return {
        "a": {p: float((s.get("a") or {}).get(p, SWING_DEFAULT["a"][p])) for p in FLEX_POSITIONS},
        "b": {p: float((s.get("b") or {}).get(p, SWING_DEFAULT["b"][p])) for p in FLEX_POSITIONS},
        "lo": float(table.get("lo", SWING_DEFAULT["lo"])),
        "hi": float(table.get("hi", SWING_DEFAULT["hi"])),
    }


def swing_of(mu: float, pos: str, coef: dict) -> float:
    """A flex player's game-to-game swing, in points: sqrt(a_pos + b_pos · μ)."""
    return math.sqrt(max(0.0, coef["a"][pos] + coef["b"][pos] * max(mu, 0.0)))


def _fetch(module, kind: str, ctx: FetchContext, log: Callable[[str], None]) -> AdapterResult:
    try:
        return module.fetch(ctx)
    except Exception as e:  # a broken adapter is a failed source, never a failed sync (SPEC §7)
        log(traceback.format_exc())
        return AdapterResult(name=module.NAME, kind=kind, status="failed", week=ctx.week,
                             fetched_at=ctx.now.isoformat(), error=f"{type(e).__name__} in fetch")  # fmt: skip


def build(fdir: Path, sc: dict, cfg: dict, *, client, sleeper, season: int, week: int, now: datetime,
          players: dict, status_of: Callable[[str], PlayerStatus], crosswalk: dict | None = None,
          log: Callable[[str], None] = print) -> Board:  # fmt: skip
    """Read, freeze, score and blend the flex sources for one league and week. `fdir` = the league's
    `week<NN>/flex` folder; `sc` = the league's own scoring_settings; `players` = Sleeper's whole players DB;
    `status_of(pid)` = his status this week (kickoff, locked, injury)."""
    from ..sync import observed_after, projection_means  # sync.py imports this package: resolved at call time

    eligible = {pid: p for pid, p in players.items() if flex_position(p)}
    board = Board(eligible, {pid: flex_position(p) for pid, p in eligible.items()}, swing=swing_settings(cfg))
    root = Path(cfg.get("_root", "config"))
    matcher = flex_matcher(eligible, crosswalk=crosswalk, overrides=load_overrides(root / "player_overrides.toml"),
                           nicknames=load_nicknames(root / "aliases" / "nicknames.json"))  # fmt: skip
    src_cfg = cfg.get("sources") or {}
    max_age = timedelta(hours=float(src_cfg.get("max_source_age_h", 96)))
    shrink = float(src_cfg.get("shrink_guard", 0.6))

    def kickoff_of(pid: str) -> datetime | None:
        return status_of(pid).kickoff

    # SADL pays its tight ends an extra half point a catch, which no expert list knows about (used at the ranks below)
    bonus_sc = {k: v for k, v in sc.items() if k.startswith("bonus_rec_")}
    bonuses: dict[str, dict[str, float]] = {}
    rank_sources: dict[str, tuple] = {}
    for name, (module, kind) in FLEX_SOURCES.items():
        table = src_cfg.get(name) or {}
        if not table.get("enabled", True):
            continue
        label = f"{DECLARED[name][2]} flex"
        path = fdir / "sources" / f"{name}.json"
        existing = storage.load_source(path)
        own_cfg = {**source_cfg(cfg, name), "rec": sc.get("rec")}  # the league's points per reception: fp_flex's page
        ctx = FetchContext(client, sleeper, season, week, now, eligible, own_cfg, matcher, None, kickoff_of=kickoff_of)
        res = _fetch(module, kind, ctx, log)
        before = len(existing.get("rows") or {})
        if res.ok and before and len(res.rows) < shrink * before:  # SPEC §7: a shrunken fetch isn't merged
            res.status, res.error = SUSPECT, f"{len(res.rows)} rows against {before} before"
        info = {**res.summary(), "label": DECLARED[name][2], "published_at": res.published_at,
                "report": res.report, "group": "flex"}  # fmt: skip
        if res.ok:
            rows, counts = storage.merge_rows(existing.get("rows", {}), res.rows, now, kickoff_of,
                                              bool(table.get("late_rows")))  # fmt: skip
            storage.save_source(path, res, rows)
            info.update(merge=counts, last_success=res.fetched_at)
        else:
            rows = existing.get("rows", {})
            info["last_success"] = existing.get("last_success")
            why = {"not_yet_published": f"week {week} not posted yet",
                   SUSPECT: "this fetch looked incomplete and was skipped"}.get(res.status, res.status)  # fmt: skip
            why += f" ({res.error})" if res.error else ""
            board.warnings.append(f"{label}: {why}" + ("; using earlier rows" if rows else ""))
        info["rows_used"] = len(rows)
        board.sources[name] = info
        last = info.get("last_success")
        if not last or now - datetime.fromisoformat(last) > max_age:
            if rows:
                board.warnings.append(f"{label}: rows older than {max_age}; left out of the flex numbers")
            info["stale"] = True
            continue
        board.groups[name] = kind
        board.source_rows[name] = rows
        stored = storage.load_source(path)
        since = observed_after(stored, res.published_at)
        info["observed_after"] = since.isoformat() if since else None
        if kind == "rank":  # mapped to points once the projection is known (§6.4)
            rank_sources[name] = (rows, stored.get("universe") or {}, since, stored.get("lists") or {})
            continue
        board.values[name] = {pid: scoring.points(r.get("stats") or {}, sc) for pid, r in rows.items()
                              if pid in eligible}  # fmt: skip
        bonuses[name] = {pid: scoring.points(rows[pid].get("stats") or {}, bonus_sc) for pid in board.values[name]}
        board.placeholders[name] = set(stored.get("no_projection_ids") or [])

    # Ranks become points on the projections' scale without the league's catch bonus, and each player's own projected
    # bonus is added back. Left in, it would give SADL's tight ends about half a point too little (D27).
    bonus = projection_means(bonuses, board.groups)
    p_means = {pid: v - bonus[pid] for pid, v in projection_means(board.values, board.groups).items()}
    m_censor = int((cfg.get("censor") or {}).get("M", 10))
    for name, (rows, universe, since, members) in rank_sources.items():

        def observed(pid: str, since=since) -> bool:
            st = status_of(pid)
            return (st.kickoff is not None and bool(eligible.get(pid, {}).get("active"))
                    and (not st.locked if since is None else st.kickoff > since))  # fmt: skip

        ranked = {pid: r for pid, r in rows.items() if pid in eligible}
        mapped, board.rank_detail[name] = rank_values(ranked, p_means, lambda pid: FLEX, universe, observed, m_censor,
                                                      members)  # fmt: skip
        board.values[name] = {pid: v + bonus.get(pid, 0.0) for pid, v in mapped.items()}
        censored = sum(1 for d in board.rank_detail[name].values() if d.get("censored"))
        board.sources[name].update(censored=censored, mapped=len(board.values[name]) - censored)
    if not any(board.values.values()):
        board.warnings.append("no flex source has usable rows for this week yet; the flex tiers are empty until one "
                              "does")  # fmt: skip

    # one list for RB, WR and TE: one σ scale, the prior split and equal weights until accuracy is measured (D27)
    ids = {pid for vals in board.values.values() for pid in vals}
    board.cons = consensus(board.values, board.groups, dict.fromkeys(ids, FLEX), cfg)
    late = {pid for rows in board.source_rows.values() for pid, r in rows.items() if r.get("late")}
    for pid, c in board.cons.items():
        s = swing_of(c["mu"], board.pos[pid], board.swing)
        c.update(swing=round(s, 2), floor=round(max(0.0, c["mu"] + board.swing["lo"] * s), 1),
                 ceiling=round(c["mu"] + board.swing["hi"] * s, 1))  # fmt: skip
        if pid in late:
            c["late"] = True  # projection first captured after his kickoff (SPEC §6.5)

    # the frozen record: each player's numbers at his last sync before kickoff; a locked player keeps them
    records = {
        pid: {"mu": round(c["mu"], 4), "sigma": round(c["sigma"], 4), "min": c["min"], "max": c["max"],
              "n_sources": c["n_sources"], "eff": c.get("eff") or {}, "pos": board.pos[pid],
              **{k: c[k] for k in ("swing", "floor", "ceiling")},
              "parts": {name: round(v[pid], 3) for name, v in board.values.items() if pid in v},
              "ranks": {name: d[pid] for name, d in board.rank_detail.items() if pid in d},
              "reasons": list(status_of(pid).reasons), "flags": list(status_of(pid).flags)}
        for pid, c in board.cons.items()
    }  # fmt: skip
    path = fdir / "frozen.json"
    board.frozen, _ = storage.merge_rows((storage.read_json(path) or {}).get("players", {}), records, now, kickoff_of)
    for pid, rec in board.frozen.items():
        stored = rec.get("kickoff")
        if pid in eligible and (status_of(pid).locked or (stored and datetime.fromisoformat(stored) <= now)):
            board.cons[pid] = {k: rec.get(k) for k in FROZEN_KEYS}
    storage.write_json(path, {"schema_version": 1, "players": board.frozen})
    return board
