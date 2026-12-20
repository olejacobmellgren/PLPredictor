"""Pure functions for the track record. No Streamlit, no I/O: everything here is unit-tested."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C

OSLO = "Europe/Oslo"
OUTCOMES = ["H", "D", "A"]


def top_outcome(ph: float, pd_: float, pa: float) -> str:
    """Outcome with the highest probability. Exact ties resolve H, then D, then A (deterministic)."""
    return OUTCOMES[int(np.argmax([ph, pd_, pa]))]


def is_hit(ph: float, pd_: float, pa: float, result: str) -> bool:
    return top_outcome(ph, pd_, pa) == result


def prob_of(ph: float, pd_: float, pa: float, outcome: str) -> float:
    return {"H": ph, "D": pd_, "A": pa}[outcome]


def log_loss_one(ph, pd_, pa, result) -> float:
    return float(-np.log(max(prob_of(ph, pd_, pa, result), 1e-12)))


def label_for(top_prob: float) -> str:
    if top_prob >= C.LABEL_CLEAR:
        return "Clear favourite"
    if top_prob >= C.LABEL_LEANING:
        return "Leaning"
    return "Too close to call"


def round_percentages(probs) -> list[int]:
    """Whole-number percentages that always add up to 100 (largest-remainder method)."""
    x = np.asarray(probs, dtype=float) * 100
    x = x / x.sum() * 100
    base = np.floor(x).astype(int)
    short = 100 - base.sum()
    order = np.argsort(-(x - base), kind="stable")
    base[order[:short]] += 1
    return base.tolist()


def to_oslo(ts_utc) -> pd.Timestamp:
    t = pd.Timestamp(ts_utc)
    t = t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")
    return t.tz_convert(OSLO)


def fmt_oslo(ts_utc, fmt="%a %d %b %H:%M") -> str:
    return "" if ts_utc is None or pd.isna(ts_utc) else to_oslo(ts_utc).strftime(fmt)


def official_predictions(preds: pd.DataFrame, matches: pd.DataFrame, source: str = "live") -> pd.DataFrame:
    """The official prediction per match = the LAST prediction of that source created BEFORE the match's (current) kickoff.
    Predictions created at/after kickoff are excluded. Matches without a kickoff time cannot have an official live prediction.
    Earlier predictions stay in the table; they are not returned here."""
    p = preds[preds.source == source].merge(matches[["match_id", "kickoff_utc", "status"]].rename(columns={"kickoff_utc": "match_kickoff_utc"}), on="match_id", how="inner")
    if source == "live":
        p = p[p.match_kickoff_utc.notna() & (p.created_utc < p.match_kickoff_utc)]
    p = p.sort_values(["match_id", "created_utc", "id"])
    return p.groupby("match_id", as_index=False).tail(1).reset_index(drop=True)


def score(official: pd.DataFrame, matches: pd.DataFrame) -> pd.DataFrame:
    """Attach results to official predictions. Only FINISHED matches are scored: postponed/scheduled matches are never scored."""
    m = matches[(matches.status == "finished") & matches.result.notna()][["match_id", "home", "away", "season", "gameweek", "match_date", "home_goals", "away_goals", "result", "result_verified"]]
    d = official.merge(m, on="match_id", how="inner")
    if d.empty:
        return d.assign(hit=pd.Series(dtype=bool), p_actual=pd.Series(dtype=float), log_loss=pd.Series(dtype=float), predicted=pd.Series(dtype=str))
    P = d[["p_home", "p_draw", "p_away"]].values
    idx = d.result.map({"H": 0, "D": 1, "A": 2}).values
    d["predicted"] = [OUTCOMES[i] for i in P.argmax(axis=1)]
    d["hit"] = d["predicted"] == d["result"]
    d["p_actual"] = P[np.arange(len(d)), idx]
    d["log_loss"] = -np.log(np.clip(d["p_actual"].values, 1e-12, 1))
    d["top_prob"] = P.max(axis=1)
    return d


def headline(scored: pd.DataFrame) -> dict:
    """Hit rate, log loss and n, always together. Callers must pass ONE source (live or backtest), never a mix."""
    if scored.empty:
        return {"n": 0, "hit_rate": None, "log_loss": None}
    return {"n": int(len(scored)), "hit_rate": float(scored.hit.mean()), "log_loss": float(scored.log_loss.mean())}


def assert_single_source(df: pd.DataFrame) -> None:
    if "source" in df and df["source"].nunique() > 1:
        raise ValueError("live and backtest predictions must never be combined in one headline number")


def change_since_early(match_preds: pd.DataFrame) -> dict | None:
    """Change in whole percentage points between the FIRST and the LAST live prediction of a match. None if only one exists."""
    p = match_preds.sort_values(["created_utc", "id"])
    if len(p) < 2:
        return None
    a, b = p.iloc[0], p.iloc[-1]
    ra, rb = round_percentages([a.p_home, a.p_draw, a.p_away]), round_percentages([b.p_home, b.p_draw, b.p_away])
    return {"home": rb[0] - ra[0], "draw": rb[1] - ra[1], "away": rb[2] - ra[2]}
