"""Team-news features (early and lineup modes). LEAKAGE RULES, enforced by tests/test_teamnews.py:
  * player value / usual role use only player-match rows from strictly EARLIER dates;
  * availability uses the snapshot of round N-1 (row gw=N was recorded AFTER round N), or the latest snapshot whose round
    ended before kickoff; GW1 snapshots are never used; 2025/26 GW1 is discarded at load time;
  * EARLY features never read the match's own lineup; LINEUP features read the confirmed XI only.
build -> data/processed/teamnews.csv"""
from __future__ import annotations

from collections import defaultdict

import numpy as np
import pandas as pd

from . import config as C
from . import teamnews_data as TD

EARLY_COLS = ["tn_d_miss_share", "tn_d_miss_att", "tn_d_miss_def", "tn_h_gk_out", "tn_a_gk_out"]
LINEUP_COLS = ["tn_d_xi_att", "tn_d_xi_def", "tn_h_changes", "tn_a_changes"]
INFO_COLS = ["tn_snapshot_gw", "tn_early_ok", "tn_lineup_ok"]


class PlayerState:
    """Running player/team history, updated only after a date's matches are finished."""

    def __init__(self, pos_by_code: dict[int, str]):
        self.pl = defaultdict(list)       # player_code -> [(date, minutes, att, defn, gp, started)]
        self.tm = defaultdict(list)       # team -> [{'date','minutes':{pc:min},'starters':set}]
        self.pos_by_code = pos_by_code
        self.sums = defaultdict(lambda: [0.0, 0.0, 0.0])   # pos -> [att, defn, nineties]

    def prior(self, pos: str) -> tuple[float, float]:
        a, d, n = self.sums[pos]
        if n < 40:
            return C.TN_PRIORS_ATT[pos], C.TN_PRIORS_DEF[pos]
        return a / n, d / n

    def rates(self, pc: int, pos: str) -> tuple[float, float]:
        """Minutes-weighted per-90 attack (xG+xA) and defensive-action rates, shrunk to the position average."""
        h = self.pl[pc][-30:]
        pa, pdf = self.prior(pos)
        n90 = sum(r[1] for r in h) / 90.0
        m = C.TN_VALUE_SHRINK_M
        return ((sum(r[2] for r in h) + m * pa) / (n90 + m), (sum(r[3] for r in h) + m * pdf) / (n90 + m))

    def add_match(self, date, team, rows: pd.DataFrame):
        mins = {int(r.player_code): float(r.minutes_played) for r in rows.itertuples() if r.minutes_played > 0}
        self.tm[team].append({"date": date, "minutes": mins, "starters": {int(r.player_code) for r in rows.itertuples() if r.started}})
        for r in rows.itertuples():
            pos = r.pos if r.pos in C.TN_PRIORS_ATT else self.pos_by_code.get(int(r.player_code), "UNK")
            self.pl[int(r.player_code)].append((date, float(r.minutes_played or 0), float(r.att), float(r.defn), float(r.goals_prevented or 0), bool(r.started)))
            if r.minutes_played > 0:
                s = self.sums[pos]; s[0] += r.att; s[1] += r.defn; s[2] += r.minutes_played / 90.0

    # ---- derived views ------------------------------------------------------------------
    def team_view(self, team: str, W: dict[int, float]) -> dict | None:
        hist = self.tm[team][-20:]
        if len(self.tm[team]) < C.TN_MIN_TEAM_MATCHES:
            return None
        recent = hist[-C.TN_RECENT:]
        roster = set().union(*[set(m["minutes"]) for m in hist[-C.TN_USUAL_WINDOW:]])
        players = {}
        for pc in roster:
            pos = self.pos_by_code.get(pc, "UNK")
            att, dfn = self.rates(pc, pos)
            idx = [i for i, m in enumerate(hist) if m["minutes"].get(pc, 0) > 0]
            if idx:
                win = hist[max(0, idx[-1] + 1 - C.TN_USUAL_WINDOW): idx[-1] + 1]      # 10 matches ending at his last appearance
                start_rate = sum(pc in m["starters"] for m in win) / len(win)
                usual_min = np.mean([m["minutes"].get(pc, 0) for m in win]) / 90.0
            else:
                start_rate = usual_min = 0.0
            players[pc] = dict(pos=pos, att=att, dfn=dfn, dfn_rel=dfn - self.prior(pos)[1], start_rate=start_rate, usual_min=usual_min,
                               rec_min=sum(m["minutes"].get(pc, 0) for m in recent), u=float(W.get(pc, 0.0)))
        return {"players": players, "last_starters": hist[-1]["starters"]}

    @staticmethod
    def expected_xi(view: dict) -> list[int]:
        """Best XI by recent start rate among the available: one GK + ten outfield players."""
        P = view["players"]
        score = {pc: p["start_rate"] * (1 - p["u"]) for pc, p in P.items() if p["u"] < 0.75}
        gks = sorted([pc for pc in score if P[pc]["pos"] == "GK"], key=lambda k: -score[k])[:1]
        out = sorted([pc for pc in score if P[pc]["pos"] != "GK"], key=lambda k: -score[k])[: 11 - len(gks)]
        return gks + out


def early_features(view: dict) -> dict:
    P = view["players"]
    tot = sum(p["rec_min"] for p in P.values()) or 1.0
    miss_share = sum(p["u"] * p["rec_min"] for p in P.values()) / tot
    miss_att = sum(p["u"] * p["usual_min"] * p["att"] for p in P.values())
    miss_def = sum(p["u"] * p["usual_min"] * p["dfn_rel"] for p in P.values() if p["pos"] != "GK")
    gks = [pc for pc, p in P.items() if p["pos"] == "GK" and p["rec_min"] > 0]
    gk_out = P[max(gks, key=lambda k: P[k]["rec_min"])]["u"] if gks else 0.0
    return dict(miss_share=miss_share, miss_att=miss_att, miss_def=miss_def, gk_out=gk_out)


def lineup_features(state: PlayerState, view: dict, xi: list[int]) -> dict:
    P = view["players"]
    exp = state.expected_xi(view)

    def agg(codes):
        a = d = 0.0
        for pc in codes:
            pos = state.pos_by_code.get(pc, "UNK")
            if pc in P:
                att, dfn_rel = P[pc]["att"], P[pc]["dfn_rel"]
            else:
                att, dfn = state.rates(pc, pos); dfn_rel = dfn - state.prior(pos)[1]
            a += att
            d += dfn_rel if pos != "GK" else 0.0
        return a, d

    (ax, dx), (ae, de) = agg(xi), agg(exp)
    return dict(xi_att=ax - ae, xi_def=dx - de, changes=float(len(set(xi) - view["last_starters"])))


def build_team_news(feats, players, pms, xi_df, snaps, log=None) -> pd.DataFrame:
    """feats: features.csv rows (all matches). Returns one row per match with tn_* columns (NaN where unknown)."""
    f = feats.sort_values(["date", "home"]).reset_index(drop=True)
    f = f[f.season >= 2024]
    pos_by_code = players.sort_values("season").drop_duplicates("player_code", keep="last").set_index("player_code")["pos"].to_dict()
    pid2pc = {(r.season, r.player_id): r.player_code for r in players.itertuples()}
    snap = {}
    for (s, g), grp in snaps.groupby(["season", "gw"]):
        snap[(s, int(g))] = {int(pid2pc[(s, p)]): w for p, w in zip(grp.player_id, grp.unavail) if (s, p) in pid2pc}
    # round end times (UTC) from the fixture list
    k = f.dropna(subset=["gameweek"]).copy(); k["kickoff_utc"] = pd.to_datetime(k["kickoff_utc"], utc=True)
    round_end = (k.groupby(["season", "gameweek"])["kickoff_utc"].max() + pd.Timedelta(hours=C.TN_ROUND_BUFFER_HOURS)).to_dict()
    xi_map = {(r.match_id, r.side): r.xi for r in xi_df.itertuples()}
    by_match = {mid: g for mid, g in pms.groupby("match_id")}
    st = PlayerState(pos_by_code)
    rows = []
    for date, day in f.groupby("date", sort=True):
        # 1. features for the day, from state BEFORE this date
        for r in day.itertuples(index=False):
            ko = pd.to_datetime(r.kickoff_utc, utc=True)
            usable = [g for (s, g), e in round_end.items() if s == r.season and g >= 2 and e < ko and (s, g) in snap]
            gsnap = max(usable) if usable else None
            W = snap.get((r.season, gsnap)) if gsnap else None
            row = {"match_id": r.match_id, "tn_snapshot_gw": gsnap if gsnap else np.nan, "tn_early_ok": False, "tn_lineup_ok": False}
            if W is not None:
                vh, va = st.team_view(r.home, W), st.team_view(r.away, W)
                if vh and va:
                    eh, ea = early_features(vh), early_features(va)
                    row.update(tn_d_miss_share=eh["miss_share"] - ea["miss_share"], tn_d_miss_att=eh["miss_att"] - ea["miss_att"],
                               tn_d_miss_def=eh["miss_def"] - ea["miss_def"], tn_h_gk_out=eh["gk_out"], tn_a_gk_out=ea["gk_out"], tn_early_ok=True)
                    xh, xa = xi_map.get((r.match_id, "home")), xi_map.get((r.match_id, "away"))
                    if xh is not None and xa is not None:
                        lh, la = lineup_features(st, vh, xh), lineup_features(st, va, xa)
                        row.update(tn_d_xi_att=lh["xi_att"] - la["xi_att"], tn_d_xi_def=lh["xi_def"] - la["xi_def"],
                                   tn_h_changes=lh["changes"], tn_a_changes=la["changes"], tn_lineup_ok=True)
            rows.append(row)
        # 2. then fold this date's player rows into the state
        for r in day.itertuples(index=False):
            g = by_match.get(r.match_id)
            if g is not None and bool(r.finished):
                for side, team in (("home", r.home), ("away", r.away)):
                    st.add_match(date, team, g[g.side == side])
    out = pd.DataFrame(rows).reindex(columns=["match_id"] + INFO_COLS + EARLY_COLS + LINEUP_COLS)
    return out


def main() -> None:
    import json
    feats = pd.read_csv(C.DATA_PROCESSED / "features.csv", parse_dates=["date"], low_memory=False)
    players = TD.load_players(); log: dict = {}
    pms = TD.load_player_match_stats(feats, players, log)
    xi = TD.starting_xis(pms, players, log)
    snaps = TD.load_snapshots()
    tn = build_team_news(feats, players, pms, xi, snaps, log)
    tn.to_csv(C.DATA_PROCESSED / "teamnews.csv", index=False)
    (C.DATA_PROCESSED / "teamnews_log.json").write_text(json.dumps(log, indent=1, default=str))
    m = tn.merge(feats[["match_id", "season", "finished"]], on="match_id")
    print("matches with early features / lineup features, by season (finished matches):")
    print(m[m.finished].groupby("season").agg(matches=("match_id", "size"), early=("tn_early_ok", "sum"), lineup=("tn_lineup_ok", "sum")).to_string())
    print("XI check (team-sides without exactly 11 starters):", json.dumps(log["xi_check"]))
    print("failing:", log["xi_failures"])


if __name__ == "__main__":
    main()
