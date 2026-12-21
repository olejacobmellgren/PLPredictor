"""A second, experimental model run side by side with the deployed one (python -m src.challenger), to see which does better on live matches.

The challenger is the 'blend' strength model from src.season_blend: ridge Poisson attack / defence / home-edge ratings fitted on the last four seasons plus
this one, older matches counting less (half-life one year). Settings are frozen in config.py. It is refitted from finished matches in the database at every
run, so it uses nothing the deployed model does not also know. It never changes the deployed model's predictions: its rows go in their own append-only table
and are only read by compare(). Like the deployed model, a prediction counts only if it was made before kickoff, and the LAST one before kickoff is the official one."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C
from . import db
from . import history as H
from .season_blend import fit, predict

VERSION = f"{C.CHALLENGER_VERSION}(lookback={C.CHALLENGER_LOOKBACK_SEASONS},half_life={C.CHALLENGER_HALF_LIFE_DAYS},penalty={C.CHALLENGER_PENALTY})"


def run(con, now: str | None = None) -> dict:
    """Predict the next round with the challenger and append the rows. Returns a small summary."""
    now = now or db.now_iso()
    m = db.read(con, "SELECT * FROM matches")
    fin = m[(m.status == "finished") & m.result.notna()]
    if fin.empty:
        return {"stored": 0, "note": "no finished matches"}
    season = int(fin.season.max())
    hist = fin[fin.season >= season - C.CHALLENGER_LOOKBACK_SEASONS]
    sched = m[(m.status == "scheduled") & m.kickoff_utc.notna() & (m.kickoff_utc > now)].sort_values(["kickoff_utc", "match_id"])
    if sched.empty:
        return {"stored": 0, "note": "no upcoming matches"}
    gw = sched.gameweek.iloc[0]                                              # same rule as predict --next-round: the next gameweek
    fx = (sched[sched.gameweek == gw] if pd.notna(gw) else sched.head(10)).copy()
    teams = sorted(set(hist.home) | set(hist.away) | set(fx.home) | set(fx.away))
    model = fit(hist, teams, pd.Timestamp(now).tz_localize(None).normalize(), C.CHALLENGER_HALF_LIFE_DAYS, C.CHALLENGER_PENALTY)
    P = predict(model, fx, teams)
    n = 0
    for r, p in zip(fx.itertuples(), P):
        n += con.execute("INSERT INTO challenger_predictions(match_id,created_utc,kickoff_utc,p_home,p_draw,p_away,model_version) VALUES (?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                         (r.match_id, now, r.kickoff_utc, *map(float, p), VERSION)).rowcount
    db.set_meta(con, "last_challenger_run", now)
    return {"stored": n, "matches": len(fx), "trained_on": len(hist)}


def official(con) -> pd.DataFrame:
    """The challenger's official prediction per match: the last one created before kickoff."""
    c = db.read(con, "SELECT * FROM challenger_predictions ORDER BY match_id, created_utc, id")
    return c[c.created_utc < c.kickoff_utc].groupby("match_id", as_index=False).tail(1).reset_index(drop=True) if len(c) else c


def head_to_head(con, boot: int = 10_000, seed: int = C.SEED) -> dict:
    """Deployed vs challenger on the finished matches where BOTH have an official live prediction. diff = deployed log loss - challenger log loss
    (positive = the challenger is better), with a 95% bootstrap interval over matches."""
    m = db.read(con, "SELECT * FROM matches"); preds = db.read(con, "SELECT * FROM predictions")
    dep = H.score(H.official_predictions(preds, m, "live"), m)
    ch = H.score(official(con).assign(source="live"), m) if len(official(con)) else pd.DataFrame()
    if dep.empty or ch.empty:
        return {"n": 0}
    j = dep[["match_id", "log_loss", "hit"]].merge(ch[["match_id", "log_loss", "hit"]], on="match_id", suffixes=("_dep", "_ch"))
    if j.empty:
        return {"n": 0}
    d = (j.log_loss_dep - j.log_loss_ch).values
    rng = np.random.default_rng(seed)
    bs = rng.choice(d, size=(boot, len(d))).mean(1) if len(d) > 1 else np.array([d.mean()])
    return {"n": len(j), "deployed_ll": float(j.log_loss_dep.mean()), "challenger_ll": float(j.log_loss_ch.mean()), "deployed_hit": float(j.hit_dep.mean()), "challenger_hit": float(j.hit_ch.mean()),
            "diff": float(d.mean()), "lo": float(np.percentile(bs, 2.5)), "hi": float(np.percentile(bs, 97.5)), "model_version": VERSION}


def main() -> None:
    with db.session() as con:
        print(run(con))


if __name__ == "__main__":
    main()
