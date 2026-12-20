"""Performance maths for the dashboard (pure functions; no web access)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C
from . import history as H

OUT = ["H", "D", "A"]


def metrics(df: pd.DataFrame) -> dict:
    """Hit rate, log loss and n, always together. df needs p_home, p_draw, p_away and result (H/D/A)."""
    if df.empty:
        return {"n": 0, "hit_rate": None, "log_loss": None}
    P = df[["p_home", "p_draw", "p_away"]].values
    idx = df.result.map({"H": 0, "D": 1, "A": 2}).values
    return {"n": len(df), "hit_rate": float((P.argmax(1) == idx).mean()), "log_loss": float(-np.log(np.clip(P[np.arange(len(df)), idx], 1e-12, 1)).mean())}


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% interval for a hit rate: shows how little a small sample proves."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def rolling(scored: pd.DataFrame, window: int = 50) -> pd.DataFrame:
    s = scored.sort_values(["match_date", "match_id"]).reset_index(drop=True)
    return pd.DataFrame({"match_date": s.match_date, "hit_rate": s.hit.astype(float).rolling(window).mean(), "log_loss": s.log_loss.rolling(window).mean()}).dropna()


def calibration(scored: pd.DataFrame, bins: int = 10) -> pd.DataFrame:
    """Reliability table: every outcome probability of every match, grouped into bins; compare average stated chance with how often it happened."""
    rows = []
    for k, col in enumerate(["p_home", "p_draw", "p_away"]):
        rows.append(pd.DataFrame({"p": scored[col].values, "happened": (scored.result.values == OUT[k]).astype(float)}))
    d = pd.concat(rows); d["bin"] = np.minimum((d.p * bins).astype(int), bins - 1)
    g = d.groupby("bin").agg(stated=("p", "mean"), observed=("happened", "mean"), n=("p", "size")).reset_index()
    return g


def confusion(scored: pd.DataFrame) -> pd.DataFrame:
    return pd.crosstab(scored.predicted, scored.result).reindex(index=OUT, columns=OUT, fill_value=0)


def by_predicted(scored: pd.DataFrame) -> pd.DataFrame:
    out = []
    for o in OUT:
        s = scored[scored.predicted == o]
        out.append({"Predicted": {"H": "Home win", "D": "Draw", "A": "Away win"}[o], "n": len(s), "Hit rate": s.hit.mean() if len(s) else np.nan,
                    "Average chance given": s.top_prob.mean() if len(s) else np.nan, "Log loss": s.log_loss.mean() if len(s) else np.nan})
    return pd.DataFrame(out)


def by_team(scored: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for t in sorted(set(scored.home) | set(scored.away)):
        s = scored[(scored.home == t) | (scored.away == t)]
        rows.append({"Team": t, "n": len(s), "Hit rate": s.hit.mean(), "Log loss": s.log_loss.mean(), "small": len(s) < C.TEAM_MIN_MATCHES})
    return pd.DataFrame(rows).sort_values("n", ascending=False)


def early_vs_lineup(preds: pd.DataFrame, matches: pd.DataFrame) -> pd.DataFrame:
    """Finished matches that have BOTH a live early and a live lineup prediction made before kickoff: last of each, side by side."""
    m = matches[matches.status == "finished"][["match_id", "kickoff_utc", "result", "home", "away"]].rename(columns={"kickoff_utc": "match_ko"})
    p = preds[(preds.source == "live")].merge(m, on="match_id")
    p = p[p.match_ko.notna() & (p.created_utc < p.match_ko)].sort_values(["match_id", "created_utc", "id"])
    e = p[p["mode"] == "early"].groupby("match_id").tail(1).set_index("match_id"); l = p[p["mode"] == "lineup"].groupby("match_id").tail(1).set_index("match_id")
    both = e.index.intersection(l.index)
    return pd.concat({"early": e.loc[both], "lineup": l.loc[both]}, axis=1) if len(both) else pd.DataFrame()


def elo_only_and_bookmaker(match_ids: list[str], features: pd.DataFrame, odds: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Comparison probabilities for the given matches. Elo-only is refitted for each season on EARLIER seasons only (no leakage).
    Bookmaker = odds with the margin removed (benchmark only, never a model input). Matches without odds are simply absent."""
    from .models import EloOnly
    f = features.set_index("match_id")
    ids = [i for i in match_ids if i in f.index]
    X = f.loc[ids]
    res = {}
    parts = []
    hist = features[features.finished & features.y.notna() & (features.season >= C.MIN_TRAIN_SEASON)]
    for s, g in X.groupby("season"):
        tr = hist[hist.season < s]
        if len(tr) < 500:
            continue
        P = EloOnly().fit(tr).predict_proba(g)
        parts.append(pd.DataFrame(P, index=g.index, columns=["p_home", "p_draw", "p_away"]))
    if parts:
        res["Elo only"] = pd.concat(parts)
    o = odds.assign(match_id=odds.season.astype(str) + "|" + odds.home + "|" + odds.away).dropna(subset=["prob_h"]).set_index("match_id")
    o = o[~o.index.duplicated()].reindex(ids).dropna(subset=["prob_h"])
    if len(o):
        res["Bookmaker odds"] = o.rename(columns={"prob_h": "p_home", "prob_d": "p_draw", "prob_a": "p_away"})[["p_home", "p_draw", "p_away"]]
    return res


def compare_models(scored: pd.DataFrame, comps: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, int]:
    """All models on exactly the same matches (those every comparator covers). Returns (table, n_common)."""
    ids = set(scored.match_id)
    for c in comps.values():
        ids &= set(c.index)
    s = scored[scored.match_id.isin(ids)]
    rows = [{"Model": "This model", **metrics(s)}]
    for name, c in comps.items():
        d = s[["match_id", "result"]].merge(c.reset_index().rename(columns={"index": "match_id"}), on="match_id")
        rows.append({"Model": name, **metrics(d)})
    if len(s):
        rows.append({"Model": "Always predict a home win", "n": len(s), "hit_rate": float((s.result == "H").mean()), "log_loss": None})
    return pd.DataFrame(rows), len(ids)
