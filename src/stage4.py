"""Stage 4: score the improved-model candidates on the 16 walk-forward folds 2010/11-2025/26 (2026/27 never loaded). Rules: reports/hypothesis_plan.md section 10.
Run: python -m src.stage4 -> reports/stage4_candidates.md, reports/stage4_predictions.csv"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from . import config as C
from .evaluation import load_modelling_data, walk_forward
from .features import CORE_FEATURE_COLS
from .hypotheses import core, h02a
from .hypotheses.util import ewm_features
from .models import Average, LogReg, PoissonDC

SEASONS = C.HYP_VAL_SEASONS
SH8 = h02a.SHOTS


def old_model():
    p3 = json.loads((C.MODELS_DIR / "stage3_chosen_params.json").read_text())
    return Average([LogReg(CORE_FEATURE_COLS, p3["logreg_C"]), PoissonDC(p3["poisson_alpha"])], "Old"), p3


def predictions() -> pd.DataFrame:
    ctx = core.Ctx(); df = load_modelling_data()
    E = ewm_features(ctx.m)[["match_id"] + SH8]; df = df.merge(E, on="match_id", how="left")
    mk, p3 = old_model()
    out = {}
    out["Old"] = walk_forward(lambda: old_model()[0], df, SEASONS).set_index("match_id")
    out["B"] = walk_forward(lambda: Average([LogReg(CORE_FEATURE_COLS + SH8, p3["logreg_C"]), PoissonDC(p3["poisson_alpha"])], "B"), df.dropna(subset=SH8), SEASONS).set_index("match_id")
    rows_a, rows_e = [], []
    for S in SEASONS:
        F = h02a.SPEC.extend(ctx, S, ctx.frame(S)).dropna(subset=h02a.SPEC.cand_cols)
        tr, te = F[(F.season >= C.MIN_TRAIN_SEASON) & (F.season < S)], F[F.season == S]
        for cols, rows in ((h02a.SPEC.cand_cols, rows_a), (["elo_diff"], rows_e)):
            P, _ = core.fit_lr(tr, te, cols, S)
            rows.append(pd.DataFrame({"match_id": te.match_id.values, "season": S, "y": te.y.values, "pH": P[:, 0], "pD": P[:, 1], "pA": P[:, 2]}))
    out["A"] = pd.concat(rows_a).set_index("match_id"); out["E"] = pd.concat(rows_e).set_index("match_id")
    ids = sorted(set.intersection(*[set(v.index) for v in out.values()]))
    out = {k: v.loc[ids] for k, v in out.items()}
    avg = out["Old"].copy(); avg[["pH", "pD", "pA"]] = (out["Old"][["pH", "pD", "pA"]].values + out["A"][["pH", "pD", "pA"]].values) / 2
    out["Avg(Old,A)"] = avg
    rid = ctx.m.set_index("match_id").round_id
    res = pd.concat([v.assign(model=k) for k, v in out.items()]).reset_index()
    res["round_id"] = res.match_id.map(rid)
    P = res[["pH", "pD", "pA"]].values; y = res.y.values.astype(int)
    res["ll"] = -np.log(np.clip(P[np.arange(len(y)), y], 1e-12, 1)); res["rps"] = core.rps(P, y); res["acc"] = (P.argmax(1) == y).astype(float)
    return res


def main() -> None:
    res = predictions(); res.to_csv(C.ROOT / "reports" / "stage4_predictions.csv", index=False)
    order = ["Old", "B", "A", "Avg(Old,A)", "E"]
    piv = res.pivot(index="match_id", columns="model", values="ll")
    L = ["# Stage 4: candidate models on the 16 walk-forward folds 2010/11-2025/26", "", f"{len(piv)} matches, identical for every model; each season predicted from seasons 2002/03 .. S-1 only; 2026/27 not loaded. Rules fixed before scoring: `reports/hypothesis_plan.md` section 10.", "",
         "| model | log loss | RPS | accuracy | log loss 2025/26 only | vs Old: change [95% interval] | seasons better than Old |", "|---|---|---|---|---|---|---|"]
    rid = res.drop_duplicates("match_id").set_index("match_id").round_id; seas = res.drop_duplicates("match_id").set_index("match_id").season
    summ = {}
    for m in order:
        x = res[res.model == m]; d = (piv[m] - piv["Old"]).loc[piv.index]
        b = core.bootstrap_diff(d.values, rid.loc[piv.index].values); per = d.groupby(seas.loc[piv.index]).mean()
        summ[m] = dict(ll=x.ll.mean(), rps=x.rps.mean(), acc=x.acc.mean(), ll25=x[x.season == 2025].ll.mean(), **b, better=int((per < 0).sum()), n_seasons=len(per))
        L.append(f"| {m} | {x.ll.mean():.4f} | {x.rps.mean():.4f} | {x.acc.mean():.3f} | {x[x.season == 2025].ll.mean():.4f} | " + ("reference" if m == "Old" else f"{b['mean']:+.4f} [{b['lo']:+.4f}, {b['hi']:+.4f}]") + f" | {'–' if m == 'Old' else str(summ[m]['better']) + '/' + str(len(per))} |")
    cands = {k: summ[k] for k in ("Old", "B", "A", "Avg(Old,A)")}
    best = min(cands, key=lambda k: cands[k]["ll"])
    s = summ[best]; ok = best != "Old" and s["hi"] < 0 and s["better"] / s["n_seasons"] >= C.HYP_SEASON_SHARE
    L += ["", f"**Lowest pooled log loss among {{Old, B, A, Avg(Old,A)}}: {best}** ({s['ll']:.4f}). Rule: it replaces Old only if its interval vs Old is entirely below 0 and at least 60% of seasons improve. "
          + (f"Result: **{best} qualifies.**" if ok else "Result: **no candidate qualifies; the old model stays.**")]
    L += ["", "Per season log loss:", "", "| season | " + " | ".join(order) + " |", "|---|" + "---|" * len(order)]
    for s_ in SEASONS:
        L.append(f"| {s_}/{(s_ + 1) % 100:02d} | " + " | ".join(f"{res[(res.model == m) & (res.season == s_)].ll.mean():.4f}" for m in order) + " |")
    (C.ROOT / "reports" / "stage4_candidates.md").write_text("\n".join(L) + "\n"); print("\n".join(L)); json.dump({"best": best, "qualifies": bool(ok)}, open(C.ROOT / "reports" / "hypotheses" / "stage4_choice.json", "w"))


if __name__ == "__main__":
    main()
