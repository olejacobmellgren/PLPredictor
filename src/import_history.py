"""Fill the dashboard database. Usage: python -m src.import_history   (safe to run any number of times)

1. matches: facts from the processed tables (results, kickoff, postponed status).
2. live predictions: existing prediction CSVs from reports/predictions/ (both file formats). Only rows created BEFORE kickoff are accepted as live.
3. backtests: walk-forward predictions for finished matches (trained only on earlier seasons), labelled `backtest`.
Nothing is ever overwritten: predictions are append-only and duplicates are skipped."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from . import config as C
from . import db
from .features import load_inputs

BT_FROM, BT_TO = 2019, 2026


def match_frame() -> pd.DataFrame:
    f = pd.read_csv(C.DATA_PROCESSED / "features.csv", parse_dates=["date"], low_memory=False)
    m = pd.read_csv(C.DATA_PROCESSED / "matches.csv", usecols=["season", "home", "away", "result", "result_verified"])
    f = f.merge(m, on=["season", "home", "away"], how="left")
    f["kickoff_utc"] = pd.to_datetime(f["kickoff_utc"], utc=True, errors="coerce", format="ISO8601")
    f["result_verified"] = f["result_verified"].fillna(True)
    return f


def model_version(kind: str = "live", trained: str | None = None, season: int | None = None) -> str:
    ch = json.loads((C.MODELS_DIR / "main_model_meta.json").read_text())["choices"]
    base = f"LogReg(C={ch['logreg_C']})+Poisson-DC(alpha={ch['poisson_alpha']})"
    return f"{base} trained {trained}" if kind == "live" else f"{base} walk-forward, trained on seasons before {C.season_label(season)}"


def _mode(s: str) -> str:
    return "lineup" if str(s).startswith("lineup") else "early"


def import_live(con, mf: pd.DataFrame) -> dict:
    rep = {"read": 0, "added": 0, "already_there": 0, "rejected": [], "unmatched": []}
    ko = {(r.home, r.away): [] for r in mf[~mf.finished].itertuples()}
    for r in mf[~mf.finished].itertuples():
        ko[(r.home, r.away)].append((r.kickoff_utc, r.match_id))
    rows = []
    for p in sorted((C.REPORTS_DIR / "predictions").glob("predictions_*.csv")) + [C.REPORTS_DIR / "predictions" / "prediction_log.csv"]:
        if not p.exists():
            continue
        d = pd.read_csv(p)
        if "match_id" in d:                               # new format
            for r in d.itertuples():
                rows.append(dict(match_id=r.match_id, created=r.predicted_at_utc, mode=_mode(r.mode), probs=(r.p_home, r.p_draw, r.p_away), cutoff=r.data_cutoff,
                                 trained=r.model_trained_at, reasons=None, absences=None, conf=getattr(r, "confidence", None), src=p.name))
        else:                                             # old format: no match_id -> next fixture of that pairing after the prediction time
            for rd in d.to_dict("records"):
                created = pd.Timestamp(rd["predicted_at_utc"])
                cands = sorted([(k, mid) for k, mid in ko.get((rd["Home"], rd["Away"]), []) if pd.notna(k) and k > created])
                if not cands:
                    rep["unmatched"].append(f"{p.name}: {rd['Home']} v {rd['Away']} (no scheduled fixture after {created:%H:%M}Z, e.g. a hypothetical pairing)"); continue
                rows.append(dict(match_id=cands[0][1], created=created, mode=_mode(rd["Mode"]), probs=(rd["Home win"], rd["Draw"], rd["Away win"]), cutoff=rd["data_cutoff"],
                                 trained=rd["model_trained_at"], reasons=rd.get("Main reasons"), absences=rd.get("Key absences"), conf=None, src=p.name))
    kmap = {r["match_id"]: r["kickoff_utc"] for r in con.execute("SELECT match_id, kickoff_utc FROM matches")}
    for r in rows:
        rep["read"] += 1
        r["reasons"] = None if pd.isna(r["reasons"]) else r["reasons"]; r["absences"] = None if pd.isna(r["absences"]) else r["absences"]
        try:
            ok = db.add_prediction(con, match_id=r["match_id"], created_utc=r["created"], kickoff_utc=kmap.get(r["match_id"]), mode=r["mode"], probs=r["probs"],
                                   model_version=model_version("live", r["trained"]), source="live", data_cutoff=r["cutoff"], main_reasons=r["reasons"],
                                   key_absences=r["absences"], lineup_confidence=None if pd.isna(r["conf"]) else r["conf"])
            rep["added" if ok else "already_there"] += 1
        except db.PredictionRejected as e:
            rep["rejected"].append(str(e))
    return rep


def backtest_frame() -> pd.DataFrame:
    """Walk-forward probabilities of the frozen main model: each season predicted by a model trained only on earlier seasons."""
    from .evaluation import load_modelling_data, walk_forward
    from .final_test import frozen_choices, make_main
    wf = pd.read_csv(C.REPORTS_DIR / "walkforward_predictions.csv")
    wf = wf[wf.model == "Average (LogReg+Poisson)"][["match_id", "season", "pH", "pD", "pA"]]
    ft = pd.read_csv(C.REPORTS_DIR / "final_test_predictions.csv")
    ft = ft.assign(season=C.FINAL_TEST_SEASON)[["match_id", "season", "p_H", "p_D", "p_A"]].set_axis(["match_id", "season", "pH", "pD", "pA"], axis=1)
    df = load_modelling_data()
    s25 = walk_forward(lambda: make_main(frozen_choices()), df, [C.SELECTION_SEASON])[["match_id", "season", "pH", "pD", "pA"]]   # existing code; no deployed model is touched
    return pd.concat([wf, s25, ft], ignore_index=True)


def import_backtests(con) -> dict:
    bt = backtest_frame()
    rep = {"read": len(bt), "added": 0, "already_there": 0, "missing_match": 0}
    known = {r[0]: r[1] for r in con.execute("SELECT match_id, kickoff_utc FROM matches")}
    have = {(r[0], r[1]) for r in con.execute("SELECT match_id, model_version FROM predictions WHERE source='backtest'")}
    now = db.now_iso()
    for r in bt.itertuples():
        if r.match_id not in known:
            rep["missing_match"] += 1; continue
        mv = model_version("backtest", season=int(r.season))
        if (r.match_id, mv) in have:
            rep["already_there"] += 1; continue
        p = np.array([r.pH, r.pD, r.pA], float); p = p / p.sum()
        rep["added"] += db.add_prediction(con, match_id=r.match_id, created_utc=now, kickoff_utc=known[r.match_id], mode="early", probs=p, model_version=mv, source="backtest")
    return rep


def sync_only() -> dict:
    """Refresh match facts (new results, kickoff changes, postponements) without touching predictions."""
    with db.session() as con:
        mc = db.sync_matches(con, match_frame())
        db.set_meta(con, "last_results_sync", db.now_iso())
    return mc


def main() -> None:
    import sys
    if "--sync-only" in sys.argv:
        print("matches:", sync_only()); return
    mf = match_frame()
    with db.session() as con:
        mc = db.sync_matches(con, mf)
        print("matches:", mc)
        db.set_meta(con, "last_results_sync", db.now_iso())
        live = import_live(con, mf)
        print(f"live predictions: read {live['read']}, added {live['added']}, already there {live['already_there']}, rejected {len(live['rejected'])}, unmatched {len(live['unmatched'])}")
        for x in live["rejected"]:
            print("  REJECTED:", x)
        for x in live["unmatched"]:
            print("  SKIPPED:", x)
        bt = import_backtests(con)
        print("backtests:", bt)
        db.set_meta(con, "last_import", db.now_iso())
        print("\n--- database summary ---")
        print(db.read(con, "SELECT status, COUNT(*) n, MIN(match_date) first, MAX(match_date) last FROM matches GROUP BY status").to_string(index=False))
        print(db.read(con, "SELECT source, mode, COUNT(*) n, COUNT(DISTINCT match_id) matches, MIN(created_utc) first_created, MAX(created_utc) last_created FROM predictions GROUP BY source, mode").to_string(index=False))
        print(db.read(con, "SELECT m.season, COUNT(DISTINCT p.match_id) backtest_matches FROM predictions p JOIN matches m USING(match_id) WHERE p.source='backtest' GROUP BY m.season").T.to_string(header=False))


if __name__ == "__main__":
    main()
