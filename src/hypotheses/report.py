"""Assemble reports/hypotheses.md, hypotheses.csv and hypotheses.png from the per-hypothesis result files."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from .. import config as C
from . import core
from .registry import REGISTRY

ALL = [("1", "Elo difference beats league position and points"), ("2a", "Shots predict better than past goals"), ("2b", "xG adds more than shots"), ("3", "Starting XI quality adds to Elo"),
       ("4", "Home advantage changes over time"), ("4w", "  variant of 4: recent seasons weighted more (descriptive, outside the correction)"), ("5", "Squad value adds to Elo"), ("6", "Newly missing key players hurt"), ("7", "Promoted teams need their own starting rating"),
       ("8", "Teams with something to play for do better late on"), ("9", "Short rest hurts"), ("10", "Distance helps home team; derbies reduce home advantage"),
       ("11", "Some referees increase home advantage"), ("12", "FA Cup elimination affects league results"), ("13", "A new manager improves results"),
       ("14", "Streaks matter beyond strength"), ("15", "Possession predicts wins once strength is known"), ("16", "Head-to-head matters beyond strength")]
WAITING = {"2b": "short design not run yet", "3": "short design not run yet", "6": "short design not run yet", "15": "short design not run yet"}


def _direction(spec, diag) -> str:
    if not spec.key_dirs:
        return "n/a"
    signs = []
    for col, exp in spec.key_dirs.items():
        c = np.mean([f["coef"][col] for f in diag["folds"] if col in f["coef"]])
        signs.append(np.sign(c) == exp)
    return "yes" if all(signs) else "no" if not any(signs) else f"mixed ({sum(signs)}/{len(signs)} as expected)"


def build_report() -> None:
    rows, extra = [], []
    summ = {}
    for hid, spec in REGISTRY.items():
        f = core.OUT_DIR / f"results_h{hid}.csv"
        if not f.exists():
            continue
        res = pd.read_csv(f)
        diag = json.loads((core.OUT_DIR / f"diag_h{hid}.json").read_text())
        s = core.summarize(res); s["rps_delta"] = float((res.rps_c - res.rps_b).mean())
        if "xll_c" in res:
            x = core.summarize(res, "xll_c", "xll_b"); s["xgb_mean"], s["xgb_lo"], s["xgb_hi"] = x["mean"], x["lo"], x["hi"]
        s["direction"] = _direction(spec, diag)
        s["subsets"] = {c[4:]: core.bootstrap_diff((res[res[c]].ll_c - res[res[c]].ll_b).values, res[res[c]].round_id.values) | {"n": int(res[c].sum())} for c in res.columns if c.startswith("sub_") and res[c].sum() > 50}
        summ[hid] = s
    bh = core.benjamini_hochberg({h: s["p"] for h, s in summ.items() if not REGISTRY[h].desc_only})
    for h in summ:
        bh.setdefault(h, False)
    recs = []
    for hid, title in ALL:
        if hid in summ:
            s = summ[hid]; short = REGISTRY[hid].window == "short"; v, lab = core.verdict(s, bh[hid], not short)
            if REGISTRY[hid].retest_note: v += " - re-test, not blind"
            if REGISTRY[hid].desc_only: v, lab = "Descriptive variant (no verdict)", ""
            flag = " ⚠ investigate leakage" if abs(s["mean"]) > C.HYP_LEAK_JUMP else ""
            recs.append({"id": hid, "hypothesis": title, "matches": s["n"], "delta_logloss": s["mean"], "ci_lo": s["lo"], "ci_hi": s["hi"], "seasons_improved": "–" if short else f"{s['seasons_improved']}/{s['seasons']}",
                         "direction_as_expected": s["direction"], "smallest_detectable_effect": s["sde"], "p": s["p"], "bh_significant": bh[hid], "design": REGISTRY[hid].window, "verdict": v + (f" ({lab})" if lab else "") + flag,
                         "delta_rps": s["rps_delta"], "xgb_delta": s.get("xgb_mean"), "xgb_lo": s.get("xgb_lo"), "xgb_hi": s.get("xgb_hi")})
        else:
            recs.append({"id": hid, "hypothesis": title, "verdict": f"Not tested yet ({WAITING.get(hid, 'no source')})"})
    df = pd.DataFrame(recs)
    df.to_csv(C.ROOT / "reports" / "hypotheses.csv", index=False)

    L = ["# Hypothesis results", "", "Design, decisions and definitions: `reports/hypothesis_plan.md`. Log loss change = candidate minus baseline (negative = better). Interval = paired bootstrap over whole rounds (10,000 resamples). "
         "Benjamini-Hochberg at 10% across all tested hypotheses (descriptive variants excluded). 2026/27 is not used anywhere in this file. Design: long = 16 folds 2010/11-2025/26 (6,080 matches); short = 570 matches, walk-forward by gameweek 2024/25 GW20-2025/26 (2b, 3, 6, 15); medium = 12 folds 2014/15-2025/26 (4,560 matches) on top of the long model probabilities, for hypotheses that need Transfermarkt data (2012/13 onward).", "",
         "| # | Hypothesis | Matches | Log loss change | 95% interval | Seasons improved | Direction as expected? | Smallest detectable effect | Verdict | Design |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in recs:
        if "matches" in r and not pd.isna(r.get("matches")):
            L.append(f"| {r['id']} | {r['hypothesis']} | {r['matches']:,} | {r['delta_logloss']:+.4f} | [{r['ci_lo']:+.4f}, {r['ci_hi']:+.4f}] | {r['seasons_improved']} | {r['direction_as_expected']} | {r['smallest_detectable_effect']:.4f} | {r['verdict']} | {r['design']} |")
        else:
            L.append(f"| {r['id']} | {r['hypothesis']} | – | – | – | – | – | – | {r['verdict']} | – |")
    L += ["", "## Details per tested hypothesis", "", "| # | Baseline | Added | RPS change | XGBoost log loss change [95%] | Agrees with LogReg? | p (two-sided) | BH-significant |", "|---|---|---|---|---|---|---|---|"]
    for hid, s in summ.items():
        sp = REGISTRY[hid]
        if "xgb_mean" in s:
            agree = "yes" if (np.sign(s["xgb_mean"]) == np.sign(s["mean"])) and ((s["xgb_hi"] < 0) == (s["hi"] < 0)) and ((s["xgb_lo"] > 0) == (s["lo"] > 0)) else "NO: differs"
            xg = f"{s['xgb_mean']:+.4f} [{s['xgb_lo']:+.4f}, {s['xgb_hi']:+.4f}]"
        else:
            agree, xg = "n/a", "–"
        L.append(f"| {hid} | {sp.baseline_text} | {sp.feature_text} | {s['rps_delta']:+.5f} | {xg} | {agree} | {s['p']:.4f} | {'yes' if bh[hid] else 'no'} |")
    sub = [(hid, k, v) for hid, s in summ.items() for k, v in s["subsets"].items()]
    if sub:
        L += ["", "### Descriptive subsets (not used for verdicts)", "", "| # | Subset | Matches | Log loss change | 95% interval |", "|---|---|---|---|---|"]
        for hid, k, v in sub:
            L.append(f"| {hid} | {k} | {v['n']} | {v['mean']:+.4f} | [{v['lo']:+.4f}, {v['hi']:+.4f}] |")
    rt = [(hid, REGISTRY[hid].retest_note) for hid in summ if REGISTRY[hid].retest_note]
    if rt:
        L += ["", "## Re-tests (short design, 2024/25 gameweek 20 to 2025/26): not blind", "", "These four use the same 2024/25-2025/26 matches I examined in earlier experiments, so a repeat is not independent confirmation. Earlier result next to the new one:", ""]
        L += [f"- **{hid}** ({summ[hid]['n']} matches, new result {summ[hid]['mean']:+.4f} [{summ[hid]['lo']:+.4f}, {summ[hid]['hi']:+.4f}]). {t}" for hid, t in rt]
    ep = core.OUT_DIR / "elo_params.csv"
    if ep.exists():
        e = pd.read_csv(ep)
        L += ["", "## Elo re-estimation (baseline for every long test)", "", "Parameters per fold, chosen only from earlier seasons. `tuned_minus_reference` = validation log loss of the tuned Elo minus the reference (20, 65, 0.75, 1410) on that season; negative = tuned is better.", "",
              e.round(4).to_markdown(index=False), "", f"Mean tuned minus reference over folds: {e.tuned_minus_reference.mean():+.4f}; folds where tuned was better: {(e.tuned_minus_reference < 0).sum()}/{len(e)}."]
    (C.ROOT / "reports" / "hypotheses.md").write_text("\n".join(L) + "\n")

    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t = df[df.matches.notna()] if "matches" in df else df.iloc[0:0]
    fig, ax = plt.subplots(figsize=(8, 0.5 * max(len(t), 1) + 1.5))
    for i, r in enumerate(t.itertuples()):
        ax.errorbar(r.delta_logloss, i, xerr=[[r.delta_logloss - r.ci_lo], [r.ci_hi - r.delta_logloss]], fmt="o", color="#2F6FDE", capsize=3)
    ax.axvline(0, color="k", lw=0.8); ax.axvline(-C.HYP_MARGIN_NONE, color="#999", ls=":", lw=0.8)
    ax.set_yticks(range(len(t))); ax.set_yticklabels([f"{r.id}: {r.hypothesis[:42]}" for r in t.itertuples()]); ax.invert_yaxis()
    ax.set_xlabel("Change in log loss (negative = better), 95% interval"); fig.tight_layout(); fig.savefig(C.ROOT / "reports" / "hypotheses.png", dpi=130)
    print("wrote reports/hypotheses.md, hypotheses.csv, hypotheses.png")
