"""Season simulation from a model that blends earlier seasons with this one (python -m src.season_blend). An experiment, not part of the deployed model.

Same attack / defence / home-edge Poisson model as src.season_only, but fitted on the last few seasons TOGETHER with this one. Every match is weighted by how
old it is (half-life in days), so earlier seasons act as the prior and this season's results gradually take over. A team with no earlier matches (promoted)
is pulled toward an average team by the ridge penalty. Half-life and penalty are chosen by walking through this season in date order
(fit on everything before a chunk of matches, score the chunk)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import PoissonRegressor

from . import config as C
from . import dash_data as D
from . import db
from .models import outcome_probs, score_matrices
from .season_only import _design

HALF_LIVES = (90, 180, 365, 730)
ALPHAS = (0.03, 0.1, 0.3, 1.0)
LOOKBACK_SEASONS = 4


def fit(hist: pd.DataFrame, teams: list[str], ref: pd.Timestamp, half_life: float, alpha: float) -> PoissonRegressor:
    age = (ref - pd.to_datetime(hist.match_date)).dt.days.clip(lower=0).values
    w = 0.5 ** (age / half_life)
    X = _design(hist.home, hist.away, teams)
    y = np.concatenate([hist.home_goals.values, hist.away_goals.values]).astype(float)
    return PoissonRegressor(alpha=alpha, max_iter=1000).fit(X, y, sample_weight=np.concatenate([w, w]))


def predict(model, fixtures: pd.DataFrame, teams: list[str]) -> np.ndarray:
    k = len(fixtures); lam = model.predict(_design(fixtures.home, fixtures.away, teams))
    return outcome_probs(score_matrices(lam[:k], lam[k:], 0.0))


def _ll(p: np.ndarray, res) -> list[float]:
    idx = {"H": 0, "D": 1, "A": 2}
    return [-np.log(max(p[i, idx[r]], 1e-9)) for i, r in enumerate(res)]


def walk_forward(past: pd.DataFrame, cur: pd.DataFrame, teams, hl, alpha, first=60, step=20) -> tuple[float, np.ndarray]:
    cur = cur.sort_values(["match_date", "match_id"]).reset_index(drop=True); ll = []
    for s in range(first, len(cur), step):
        te = cur.iloc[s:s + step]
        hist = pd.concat([past, cur.iloc[:s]])
        m = fit(hist, teams, pd.Timestamp(te.match_date.iloc[0]), hl, alpha)
        ll += _ll(predict(m, te, teams), te.result)
    return float(np.mean(ll)), np.array(ll)


def main() -> None:
    with db.session() as con:
        matches = db.read(con, "SELECT * FROM matches")
        bt = db.read(con, "SELECT match_id,p_home,p_draw,p_away FROM predictions WHERE source='backtest' AND mode='early'")
    season = int(matches[matches.status == "finished"].season.max())
    fin = matches[matches.status == "finished"]
    cur_all = matches[matches.season == season]
    cur = fin[fin.season == season].copy()
    past = fin[(fin.season < season) & (fin.season >= season - LOOKBACK_SEASONS)].copy()
    rem = cur_all[cur_all.status != "finished"].sort_values(["match_date", "match_id"]).copy()
    teams = sorted(set(past.home) | set(past.away) | set(cur_all.home) | set(cur_all.away))
    print(f"season {season}: {len(cur)} finished, {len(rem)} to play; earlier seasons used: {sorted(past.season.unique())} ({len(past)} matches)")

    print("\nwalk-forward log loss on this season's matches (lower is better):")
    res = {}
    for hl in HALF_LIVES:
        for a in ALPHAS:
            res[(hl, a)], _ = walk_forward(past, cur, teams, hl, a)
    for (hl, a), v in sorted(res.items(), key=lambda kv: kv[1])[:6]:
        print(f"  half-life {hl:>3} days, penalty {a:<5}  {v[0] if isinstance(v, tuple) else v:.4f}")
    (hl, a) = min(res, key=res.get)
    ll_blend, arr = walk_forward(past, cur, teams, hl, a)
    n = len(arr)
    curs = cur.sort_values(["match_date", "match_id"]).reset_index(drop=True).iloc[60:60 + n]
    b = curs.merge(bt, on="match_id", how="inner")
    if len(b):
        dep = float(np.mean(_ll(b[["p_home", "p_draw", "p_away"]].values, b.result)))
        sub = float(np.mean(arr[[i for i, m in enumerate(curs.match_id) if m in set(b.match_id)]]))
        print(f"\n  chosen: half-life {hl}, penalty {a}: {ll_blend:.4f} on {n} matches")
        print(f"  same matches: blend {sub:.4f} vs deployed backtest {dep:.4f} ({len(b)} matches; the backtest was trained on earlier seasons only)")
    print("  (the grid has 16 settings tried on these same matches, so the best number is somewhat optimistic)")

    model = fit(pd.concat([past, cur]), teams, pd.Timestamp.now().normalize(), hl, a)
    tab = D.standings(matches, season)
    sim = D.simulate_season(tab, rem, predict(model, rem, teams)).set_index("Team")

    from . import predict as P
    deployed, _ = P.load_model()
    f = pd.read_csv(C.DATA_PROCESSED / "features.csv", low_memory=False)
    nf = f[(f.season == season) & (~f.finished)].sort_values(["date", "match_id"])
    base = D.simulate_season(tab, nf, deployed.predict_proba(nf)).set_index("Team")

    from . import season_only as SO
    so = SO.fit(cur, sorted(set(cur_all.home) | set(cur_all.away)), 0.1)
    only = D.simulate_season(tab, rem, SO.predict(so, rem, sorted(set(cur_all.home) | set(cur_all.away)))).set_index("Team")

    print(f"\n{'Team':<15}{'xPts':>5}{'Title':>7}{'Top4':>6}{'Rel':>5}  |{'xPts':>5}{'Title':>7}{'Top4':>6}{'Rel':>5}  |{'xPts':>5}{'Title':>7}{'Top4':>6}{'Rel':>5}")
    print(f"{'':<15}{'--- blend ---':^23}  |{'-- deployed --':^23}  |{'- season only -':^23}")
    for t in sim.sort_values("Expected points", ascending=False).index:
        row = f"{t:<15}"
        for d in (sim, base, only):
            r = d.loc[t]; row += f"{r['Expected points']:>5.0f}{r.Title:>7.0f}{r['Top 4']:>6.0f}{r.Relegation:>5.0f}  |"
        print(row.rstrip("|"))


if __name__ == "__main__":
    main()
