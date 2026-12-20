"""Starting-XI value (H3) and newly-missing key players (H6) from the existing player-history state (src/teamnews.PlayerState). Same leakage rules as teamnews.py:
player values come from strictly earlier dates; availability uses the snapshot of the latest round that ended before kickoff (row N-1, GW1 never used, 2025/26 GW1 discarded);
the match's own lineup is read for H3 and for H6's lineup mode only. 2026/27 is filtered out before anything is built."""
from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd

from .. import config as C
from .. import teamnews as TN
from .. import teamnews_data as TD

LAST5 = 5


def build(feats, players, pms, xi_df, snaps) -> pd.DataFrame:
    f = feats.sort_values(["date", "home"]).reset_index(drop=True); f = f[f.season >= 2024]
    pos_by_code = players.sort_values("season").drop_duplicates("player_code", keep="last").set_index("player_code")["pos"].to_dict()
    pid2pc = {(r.season, r.player_id): r.player_code for r in players.itertuples()}
    snap = {}
    for (s, g), grp in snaps.groupby(["season", "gw"]):
        snap[(s, int(g))] = {int(pid2pc[(s, p)]): w for p, w in zip(grp.player_id, grp.unavail) if (s, p) in pid2pc}
    k = f.dropna(subset=["gameweek"]).copy(); k["kickoff_utc"] = pd.to_datetime(k["kickoff_utc"], utc=True)
    round_end = (k.groupby(["season", "gameweek"])["kickoff_utc"].max() + pd.Timedelta(hours=C.TN_ROUND_BUFFER_HOURS)).to_dict()
    xi_map = {(r.match_id, r.side): r.xi for r in xi_df.itertuples()}
    by_match = {mid: g for mid, g in pms.groupby("match_id")}
    st = TN.PlayerState(pos_by_code)

    def vals(pc):
        pos = pos_by_code.get(pc, "UNK"); att, dfn = st.rates(pc, pos)
        return att, (0.0 if pos == "GK" else dfn - st.prior(pos)[1])

    rows = []
    for date, day in f.groupby("date", sort=True):
        for r in day.itertuples(index=False):
            ko = pd.to_datetime(r.kickoff_utc, utc=True)
            usable = [g for (s, g), e in round_end.items() if s == r.season and g >= 2 and e < ko and (s, g) in snap]
            W = snap.get((r.season, max(usable))) if usable else None
            row = {"match_id": r.match_id}
            if len(st.tm[r.home]) >= C.TN_MIN_TEAM_MATCHES and len(st.tm[r.away]) >= C.TN_MIN_TEAM_MATCHES:
                xh, xa = xi_map.get((r.match_id, "home")), xi_map.get((r.match_id, "away"))
                side = {}
                for sd, team, xi in (("h", r.home, xh), ("a", r.away, xa)):
                    if xi is not None:                                       # H3: mean value of the confirmed XI
                        v = np.array([vals(pc) for pc in xi]); side[f"xi_att_{sd}"], side[f"xi_def_{sd}"] = v[:, 0].mean(), v[:, 1].mean()
                    if W is not None or xi is not None:                      # H6: key players of the last 5 XIs who are absent
                        hist = st.tm[team][-LAST5:]
                        pcs = set().union(*[m["starters"] for m in hist])
                        ma = md = 0.0
                        for pc in pcs:
                            w = np.mean([m["minutes"].get(pc, 0) / 90.0 for m in hist]); w = min(w, 1.0)
                            absent = (0.0 if pc in set(xi) else 1.0) if xi is not None else float((W or {}).get(pc, 0.0))
                            if absent:
                                a_, d_ = vals(pc); ma += w * absent * a_; md += w * absent * d_
                        side[f"miss_att_{sd}"], side[f"miss_def_{sd}"] = ma, md
                for sd in ("h", "a"):
                    pass
                if "xi_att_h" in side and "xi_att_a" in side:
                    row["xi_att_d"], row["xi_def_d"] = side["xi_att_h"] - side["xi_att_a"], side["xi_def_h"] - side["xi_def_a"]
                if "miss_att_h" in side and "miss_att_a" in side:
                    row["miss_att_d"], row["miss_def_d"] = side["miss_att_h"] - side["miss_att_a"], side["miss_def_h"] - side["miss_def_a"]
            rows.append(row)
        for r in day.itertuples(index=False):
            g = by_match.get(r.match_id)
            if g is not None and bool(r.finished):
                for side_, team in (("home", r.home), ("away", r.away)):
                    st.add_match(date, team, g[g.side == side_])
    return pd.DataFrame(rows).reindex(columns=["match_id", "xi_att_d", "xi_def_d", "miss_att_d", "miss_def_d"])


@lru_cache(maxsize=1)
def table() -> pd.DataFrame:
    feats = pd.read_csv(C.DATA_PROCESSED / "features.csv", parse_dates=["date"], low_memory=False)
    feats = feats[feats.season < C.FINAL_TEST_SEASON]
    players = TD.load_players(); players = players[players.season < C.FINAL_TEST_SEASON]
    log: dict = {}
    pms = TD.load_player_match_stats(feats, players, log)
    xi = TD.starting_xis(pms, players, log)
    snaps = TD.load_snapshots(); snaps = snaps[snaps.season < C.FINAL_TEST_SEASON]
    return build(feats, players, pms, xi, snaps)
