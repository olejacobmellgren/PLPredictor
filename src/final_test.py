"""ONE-SHOT final test on finished 2026/27 matches. Usage: python -m src.final_test

All choices are frozen first (models/frozen_choices.json) and the run writes models/final_test_done.json; a second run is refused,
because re-running after looking at the numbers would turn the test set into a tuning set."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys

import numpy as np
import pandas as pd

from . import config as C
from .evaluate import PCOLS, md_table
from .evaluation import (bootstrap_mean_ci, ece, load_modelling_data, paired_diff_ci, per_match_log_loss, plot_calibration, plot_confusion,
                         summarize)
from .features import CORE_FEATURE_COLS
from .models import AlwaysHome, Average, ClassRates, EloOnly, LogReg, PoissonDC

LOCK = C.MODELS_DIR / "final_test_done.json"


def frozen_choices() -> dict:
    p3 = json.loads((C.MODELS_DIR / "stage3_chosen_params.json").read_text())
    sel = json.loads((C.MODELS_DIR / "selection.json").read_text())
    xg = json.loads((C.MODELS_DIR / "xg_experiment.json").read_text())
    tn = json.loads((C.MODELS_DIR / "teamnews_decision.json").read_text())
    return {"main_model": sel["main_model"], "logreg_C": p3["logreg_C"], "poisson_alpha": p3["poisson_alpha"], "logreg_features": "core (69)",
            "xgboost_used": False, "calibration_used": sel["calibration_used"], "possession_xg_in_model": xg["keep_possession_xg"],
            "team_news_in_probabilities": bool(tn["early_team_news_in_probabilities"] or tn["lineup_team_news_in_probabilities"]),
            "train_seasons": f"{C.MIN_TRAIN_SEASON}-{C.SELECTION_SEASON}", "seed": C.SEED}


def make_main(ch: dict):
    return Average([LogReg(CORE_FEATURE_COLS, ch["logreg_C"]), PoissonDC(ch["poisson_alpha"])], "Main model (LogReg+Poisson avg)")


def main() -> None:
    ap = argparse.ArgumentParser(); ap.add_argument("--force", action="store_true", help="NOT recommended: breaks the one-shot rule")
    a = ap.parse_args()
    if LOCK.exists() and not a.force:
        print(f"REFUSED: the final test was already run ({LOCK.read_text()[:120]}...). Re-running it would tune on the test set."); sys.exit(1)
    ch = frozen_choices()
    df = load_modelling_data(include_final=True)
    train = df[(df.season >= C.MIN_TRAIN_SEASON) & (df.season < C.FINAL_TEST_SEASON)]
    te = df[df.season == C.FINAL_TEST_SEASON].copy()
    cutoff = str(te.date.max().date())
    ch["data_cutoff"] = cutoff; ch["frozen_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"); ch["n_test_matches"] = int(len(te))
    (C.MODELS_DIR / "frozen_choices.json").write_text(json.dumps(ch, indent=1))
    print("FROZEN CHOICES:", json.dumps(ch))
    ver = pd.read_csv(C.DATA_PROCESSED / "matches.csv")[["season", "home", "away", "result_verified"]]
    te = te.merge(ver, on=["season", "home", "away"], how="left")
    y = te.y.values
    models = {"Always home win": AlwaysHome(), "Outcome rates": ClassRates(), "Elo only": EloOnly(), "Main model": make_main(ch)}
    P = {}
    for k, m in models.items():
        m.fit(train); P[k] = m.predict_proba(te)
    has_bm = te[["bm_h", "bm_d", "bm_a"]].notna().all(axis=1).values
    P["Bookmaker (margin removed)"] = te[["bm_h", "bm_d", "bm_a"]].values

    def table(mask: np.ndarray, models_: list[str]) -> pd.DataFrame:
        rows = []
        for k in models_:
            p, yy = P[k][mask], y[mask]
            s = summarize(p, yy, degenerate=(k == "Always home win"))
            lo = hi = np.nan
            if k != "Always home win":
                _, lo, hi = bootstrap_mean_ci(per_match_log_loss(p, yy))
            rows.append({"model": k, **s, "ll_95%_CI": "—" if np.isnan(lo) else f"[{lo:.4f}, {hi:.4f}]", "ECE": np.nan if k == "Always home win" else ece(p, yy)})
        return pd.DataFrame(rows)

    allm = np.ones(len(te), bool)
    t_all = table(allm, ["Always home win", "Outcome rates", "Elo only", "Main model"])
    t_bm = table(has_bm, ["Always home win", "Outcome rates", "Elo only", "Main model", "Bookmaker (margin removed)"])
    vm = te.result_verified.fillna(False).astype(bool).values
    t_ver = table(vm & has_bm, ["Elo only", "Main model", "Bookmaker (margin removed)"])
    print(f"\nFINAL TEST 2026/27: {len(te)} finished matches (data cutoff {cutoff}); {int((~vm).sum())} results unverified (FPL only)")
    print("\nALL FINISHED MATCHES\n" + t_all.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
    print(f"\nIDENTICAL MATCHES WITH BOOKMAKER ODDS ({int(has_bm.sum())})\n" + t_bm.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
    print(f"\nVERIFIED RESULTS ONLY, with odds ({int((vm & has_bm).sum())})\n" + t_ver.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
    ll = {k: per_match_log_loss(P[k], y) for k in P if k != "Always home win"}
    dif = []
    for a_, b_, m_ in [("Main model", "Outcome rates", allm), ("Main model", "Elo only", allm), ("Main model", "Bookmaker (margin removed)", has_bm), ("Elo only", "Bookmaker (margin removed)", has_bm)]:
        d, lo, hi = paired_diff_ci(ll[a_][m_], ll[b_][m_])
        dif.append({"A − B": f"{a_} − {b_}", "n": int(m_.sum()), "Δ log loss": d, "95% CI": f"[{lo:+.4f}, {hi:+.4f}]", "verdict": "A better" if hi < 0 else "B better" if lo > 0 else "not distinguishable"})
    dt_ = pd.DataFrame(dif); print("\nPAIRED DIFFERENCES (negative = A better)\n" + dt_.to_string(index=False, float_format=lambda v: f"{v:+.4f}"))
    cm = plot_confusion(P["Main model"], y, C.REPORTS_DIR / "confusion_final_2026_27.png", "Main model, 2026/27")
    plot_calibration({k: P[k] for k in ("Outcome rates", "Elo only", "Main model")}, y, C.REPORTS_DIR / "calibration_final_2026_27.png", f"Calibration, final test 2026/27 ({len(te)} matches)")
    print("\nCONFUSION (rows actual H/D/A, cols predicted):\n", cm)
    acc = float((P["Main model"].argmax(1) == y).mean())
    print(f"\nreality check: accuracy {acc:.3f} (home-always {float((y == 0).mean()):.3f}); {'ABOVE 60% - investigate leakage' if acc > 0.60 else 'above the usual 53-56% range: check for leakage' if acc > 0.57 else 'in the usual 53-56% range' if acc >= 0.53 else 'below the usual 53-56% range (small sample, hard season)'}")
    pd.DataFrame({"match_id": te.match_id, "date": te.date, "home": te.home, "away": te.away, "y": y, **{f"p_{c}": P["Main model"][:, i] for i, c in enumerate(C.CLASSES)}}).to_csv(C.REPORTS_DIR / "final_test_predictions.csv", index=False)
    (C.REPORTS_DIR / "final_test_2026_27.md").write_text("# Final test 2026/27 (one shot)\n\n```json\n" + json.dumps(ch, indent=1) + "\n```\n\n## All finished matches\n" + md_table(t_all) +
                                                         "\n\n## Identical matches with odds\n" + md_table(t_bm) + "\n\n## Verified results only\n" + md_table(t_ver) + "\n\n## Paired differences\n" + md_table(dt_) + "\n")
    LOCK.write_text(json.dumps({"run_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "n": int(len(te)), "data_cutoff": cutoff}))


if __name__ == "__main__":
    main()
