"""Season simulation from a model that sees ONLY the current season (python -m src.season_only). An experiment, not part of the deployed model.

Team strengths (attack, defence, home edge) are fitted with a ridge-penalised Poisson regression on this season's finished matches alone:
no earlier seasons, no Elo, no features from history. The penalty is picked by walking through this season in date order (fit on the matches
so far, score the next ones). The same Monte Carlo as the Table page then plays the remaining fixtures."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import PoissonRegressor

from . import config as C
from . import dash_data as D
from . import db
from .models import outcome_probs, score_matrices

ALPHAS = (0.03, 0.1, 0.3, 1, 3, 10, 30, 100)


def _design(home: pd.Series, away: pd.Series, teams: list[str]) -> np.ndarray:
    ix = {t: i for i, t in enumerate(teams)}; n = len(teams); k = len(home)
    xh = np.zeros((k, 2 * n + 1)); xa = np.zeros((k, 2 * n + 1))
    for r, (h, a) in enumerate(zip(home, away)):
        xh[r, ix[h]] = 1; xh[r, n + ix[a]] = 1; xh[r, -1] = 1          # home attack, away defence, home edge
        xa[r, ix[a]] = 1; xa[r, n + ix[h]] = 1                          # away attack, home defence
    return np.vstack([xh, xa])


def fit(played: pd.DataFrame, teams: list[str], alpha: float) -> PoissonRegressor:
    X = _design(played.home, played.away, teams)
    y = np.concatenate([played.home_goals.values, played.away_goals.values]).astype(float)
    return PoissonRegressor(alpha=alpha, max_iter=1000).fit(X, y)


def predict(model: PoissonRegressor, fixtures: pd.DataFrame, teams: list[str]) -> np.ndarray:
    k = len(fixtures); lam = model.predict(_design(fixtures.home, fixtures.away, teams))
    return outcome_probs(score_matrices(lam[:k], lam[k:], 0.0))


def walk_forward(played: pd.DataFrame, teams: list[str], alpha: float, first: int = 60, step: int = 20) -> tuple[float, int]:
    """Mean log loss, fitting on matches so far and scoring the next `step`; n = matches scored."""
    played = played.sort_values(["match_date", "match_id"]).reset_index(drop=True)
    idx = {"H": 0, "D": 1, "A": 2}; ll = []
    for s in range(first, len(played), step):
        te = played.iloc[s:s + step]
        p = predict(fit(played.iloc[:s], teams, alpha), te, teams)
        ll += [-np.log(max(p[i, idx[r]], 1e-9)) for i, r in enumerate(te.result)]
    return float(np.mean(ll)), len(ll)


def rates_baseline(played: pd.DataFrame, first: int = 60, step: int = 20) -> float:
    played = played.sort_values(["match_date", "match_id"]).reset_index(drop=True); ll = []
    for s in range(first, len(played), step):
        rate = played.iloc[:s].result.value_counts(normalize=True)
        ll += [-np.log(max(rate.get(r, 0), 1e-9)) for r in played.iloc[s:s + step].result]
    return float(np.mean(ll))


def main() -> None:
    with db.session() as con:
        matches = db.read(con, "SELECT * FROM matches")
    season = int(matches[matches.status == "finished"].season.max())
    cur = matches[matches.season == season]
    played = cur[cur.status == "finished"].copy()
    rem = cur[cur.status != "finished"].sort_values(["match_date", "match_id"]).copy()
    teams = sorted(set(cur.home) | set(cur.away))
    print(f"season {season}: {len(played)} finished matches, {len(rem)} to play, {len(teams)} teams")

    print("\nwalk-forward log loss inside this season (lower is better):")
    print(f"  outcome rates so far      {rates_baseline(played):.4f}")
    res = {a: walk_forward(played, teams, a) for a in ALPHAS}
    for a, (ll, n) in res.items():
        print(f"  strengths, penalty {a:<6}   {ll:.4f}   (n={n})")
    best = min(res, key=lambda a: res[a][0])
    print(f"  -> penalty {best} used below")

    model = fit(played, teams, best)
    probs = predict(model, rem, teams)
    tab = D.standings(matches, season)
    sim = D.simulate_season(tab, rem, probs)

    from . import predict as P
    deployed, _ = P.load_model()
    import pandas as pd_
    f = pd_.read_csv(C.DATA_PROCESSED / "features.csv", low_memory=False)
    nf = f[(f.season == season) & (~f.finished)].sort_values(["date", "match_id"])
    base = D.simulate_season(tab, nf, deployed.predict_proba(nf)).set_index("Team")

    out = sim.set_index("Team")[["Expected points", "Title", "Top 4", "Relegation"]].join(
        base[["Expected points", "Title", "Top 4", "Relegation"]], lsuffix=" (this season only)", rsuffix=" (deployed)")
    out = out.sort_values("Expected points (this season only)", ascending=False).round(0)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 20)
    print("\n" + out.to_string())


if __name__ == "__main__":
    main()
