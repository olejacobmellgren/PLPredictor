"""Elo engine with parameters, per-fold tuning, walk-forward runner, bootstrap and verdicts. Long design only uses seasons < 2026."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .. import config as C

OUT_DIR = C.ROOT / "reports" / "hypotheses"


# ------------------------------------------------------------------------------------------- data
def load_long() -> pd.DataFrame:
    """Finished matches 2000/01-2025/26. 2026/27 is never loaded here (final-test rule)."""
    m = pd.read_csv(C.DATA_PROCESSED / "matches.csv", low_memory=False, parse_dates=["date"])
    m = m[m.finished.astype(bool) & (m.season < C.FINAL_TEST_SEASON)].copy()
    m["hg"], m["ag"] = m.home_goals.astype(int), m.away_goals.astype(int)
    m["y"] = np.where(m.hg > m.ag, 0, np.where(m.hg == m.ag, 1, 2))
    m = m.rename(columns={"home_shots": "hs", "away_shots": "as_", "home_sot": "hst", "away_sot": "ast"})
    m = m[["match_id", "season", "date", "home", "away", "hg", "ag", "y", "hs", "as_", "hst", "ast", "referee", "gameweek"]].sort_values(["date", "home"]).reset_index(drop=True)
    assert m.season.max() < C.FINAL_TEST_SEASON
    return add_rounds(m)


def add_rounds(m: pd.DataFrame) -> pd.DataFrame:
    """round_id for the bootstrap: real gameweek where it exists (2024/25+), else blocks of HYP_BLOCK consecutive matches in date order."""
    m = m.copy()
    pos = m.groupby("season").cumcount()
    blk = pos // C.HYP_BLOCK + 1
    m["block"] = blk
    gw = m.gameweek if "gameweek" in m else pd.Series(np.nan, index=m.index)
    m["round_id"] = m.season.astype(str) + "-" + np.where(gw.notna(), gw.fillna(0).astype(int).astype(str), blk.astype(str))
    return m


# ------------------------------------------------------------------------------------------- Elo
@dataclass(frozen=True)
class EloParams:
    K: float
    hfa: float
    keep: float
    prior: float


REF = EloParams(C.ELO_K, C.ELO_HFA, C.ELO_SEASON_KEEP, C.ELO_PROMOTED)


def _exp(d, hfa):
    return 1.0 / (1.0 + 10.0 ** (-(d + hfa) / 400.0))


def run_elo(m: pd.DataFrame, p: EloParams, learned: bool = False, fade: int = C.HYP_FADE_N) -> pd.DataFrame:
    """Pre-match ratings for every row of `m` (sorted by date, reset index), using only earlier matches.
    learned=False reproduces the existing engine. learned=True is hypothesis 7 (learned promoted prior fading over `fade` matches)."""
    n = len(m)
    uh, ua, ex = np.empty(n), np.empty(n), np.empty(n)
    R: dict[str, float] = {}
    played: dict[str, int] = defaultdict(int)
    season_teams = {int(s): set(g.home) | set(g.away) for s, g in m.groupby("season")}
    prev, last = set(), None
    promoted_now: set[str] = set()
    fade_set: set[str] = set()
    end_vals: list[float] = []
    P_now = p.prior
    hs, as_, hg, ag, seas = m.home.values, m.away.values, m.hg.values, m.ag.values, m.season.values
    for _, idx in m.groupby("date", sort=True).indices.items():
        idx = np.sort(idx)
        s = int(seas[idx[0]])
        if s != last:
            if last is not None and learned:
                end_vals += [R[t] for t in promoted_now if t in R]
            teams = season_teams[s]
            for t in list(R):
                R[t] = p.keep * R[t] + (1 - p.keep) * C.ELO_INIT
            promoted_now = set() if last is None else teams - prev
            P_now = float(np.mean(end_vals)) if (learned and end_vals) else p.prior
            for t in teams:
                if t not in R:
                    R[t] = C.ELO_INIT if last is None else P_now
                elif t in promoted_now:
                    R[t] = 0.5 * R[t] + 0.5 * P_now
            played = defaultdict(int)
            fade_set = set(promoted_now) if (learned and last is not None) else set()
            prev, last = teams, s

        def used(t):
            if t in fade_set and played[t] < fade:
                w = played[t] / fade
                return (1 - w) * P_now + w * R[t]
            return R[t]

        for i in idx:
            uh[i], ua[i] = used(hs[i]), used(as_[i])
            ex[i] = _exp(uh[i] - ua[i], p.hfa)
        for i in idx:
            h, a = hs[i], as_[i]
            e = _exp(R[h] - R[a], p.hfa)
            sh = 1.0 if hg[i] > ag[i] else 0.5 if hg[i] == ag[i] else 0.0
            gd = abs(hg[i] - ag[i])
            mult = 1.0 if gd <= 1 else 1.5 if gd == 2 else (11 + gd) / 8.0
            delta = p.K * mult * (sh - e)
            R[h] += delta; R[a] -= delta
            played[h] += 1; played[a] += 1
    return pd.DataFrame({"elo_h": uh, "elo_a": ua, "E": ex}, index=m.index)


def _pipe(c):
    return make_pipeline(StandardScaler(), LogisticRegression(C=c, max_iter=3000))


def _ll(P, y):
    return float(-np.log(np.clip(P[np.arange(len(y)), y], 1e-12, 1)).mean())


def tune_elo(m: pd.DataFrame, S: int) -> tuple[EloParams, float]:
    """Choose Elo parameters for fold S using ONLY seasons < S: minimise pooled log loss (seasons >= MIN_TRAIN) of a logistic regression on the pre-match rating difference."""
    tr = m[m.season < S].reset_index(drop=True)
    mask = (tr.season >= C.MIN_TRAIN_SEASON).values
    y = tr.y.values[mask]
    g = C.HYP_ELO_GRID
    cur = {"K": REF.K, "hfa": REF.hfa, "keep": REF.keep, "prior": REF.prior}

    def score(d):
        p = EloParams(float(d["K"]), float(d["hfa"]), float(d["keep"]), float(d["prior"]))
        r = run_elo(tr, p)
        x = (r.elo_h - r.elo_a).values[mask].reshape(-1, 1)
        mdl = LogisticRegression(C=1e4, max_iter=2000).fit(x, y)
        return _ll(mdl.predict_proba(x), y)

    best_ll = score(cur)
    for _ in range(C.HYP_ELO_PASSES):                   # coordinate descent: stop when a full pass changes nothing
        changed = False
        for name in ("K", "hfa", "keep", "prior"):
            for v in g[name]:
                if v == cur[name]:
                    continue
                ll = score({**cur, name: v})
                if ll < best_ll - 1e-9:
                    best_ll, cur, changed = ll, {**cur, name: v}, True
        if not changed:
            break
    return EloParams(float(cur["K"]), float(cur["hfa"]), float(cur["keep"]), float(cur["prior"])), best_ll


# ------------------------------------------------------------------------------------------ context
class Ctx:
    """Holds the matches and per-fold Elo frames. fast=True skips tuning and uses the reference Elo (for leakage tests)."""

    def __init__(self, m: pd.DataFrame | None = None, fast: bool = False, use_cache: bool = True):
        self.m = load_long() if m is None else m.sort_values(["date", "home"]).reset_index(drop=True)
        self.fast, self.use_cache = fast, use_cache
        self._params: dict[int, EloParams] = {}
        self._frames: dict[int, pd.DataFrame] = {}
        self._glob: dict = {}
        self.params_file = OUT_DIR / "elo_params.csv"

    def params(self, S: int) -> EloParams:
        if S in self._params:
            return self._params[S]
        if self.fast:
            p = REF
        else:
            cached = pd.read_csv(self.params_file).set_index("fold") if (self.use_cache and self.params_file.exists()) else None
            if cached is not None and S in cached.index:
                r = cached.loc[S]; p = EloParams(float(r.K), float(r.hfa), float(r.keep), float(r.prior))
            else:
                p, _ = tune_elo(self.m, S)
                self._save_params(S, p)
        self._params[S] = p
        return p

    def _save_params(self, S: int, p: EloParams) -> None:
        sub = self.m[self.m.season <= S].reset_index(drop=True)
        v = sub[sub.season == S]
        tr = sub[(sub.season < S)]
        def val_ll(pp):
            r = run_elo(sub, pp); d = (r.elo_h - r.elo_a)
            trm = (sub.season >= C.MIN_TRAIN_SEASON) & (sub.season < S)
            mdl = LogisticRegression(C=1e4, max_iter=2000).fit(d[trm].values.reshape(-1, 1), sub.y[trm])
            vm = sub.season == S
            return _ll(mdl.predict_proba(d[vm].values.reshape(-1, 1)), sub.y[vm].values)
        row = {"fold": S, "K": p.K, "hfa": p.hfa, "keep": p.keep, "prior": p.prior, "val_ll_tuned": val_ll(p), "val_ll_reference": val_ll(REF)}
        row["tuned_minus_reference"] = row["val_ll_tuned"] - row["val_ll_reference"]
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        old = pd.read_csv(self.params_file) if self.params_file.exists() else pd.DataFrame()
        pd.concat([old[old.fold != S] if len(old) else old, pd.DataFrame([row])]).sort_values("fold").to_csv(self.params_file, index=False)

    def frame(self, S: int) -> pd.DataFrame:
        """All matches of seasons <= S with the baseline Elo columns (tuned on seasons < S only)."""
        if S not in self._frames:
            F = self.m[self.m.season <= S].reset_index(drop=True)
            r = run_elo(F, self.params(S))
            F = F.join(r)
            F["elo_diff"] = F.elo_h - F.elo_a
            s_h = np.where(F.y == 0, 1.0, np.where(F.y == 1, 0.5, 0.0))
            F["res_h"] = s_h - F.E                                  # actual minus Elo-expected home score (uses only past ratings)
            self._frames[S] = F
        return self._frames[S].copy()

    def cached(self, key, fn):
        if key not in self._glob:
            self._glob[key] = fn()
        return self._glob[key]


# ------------------------------------------------------------------------------------- fit / predict
def choose_C(tr: pd.DataFrame, cols: list[str], S: int) -> float:
    inner_tr, inner_va = tr[tr.season < S - 2], tr[tr.season >= S - 2]
    best, bl = C.HYP_C_GRID[0], 9.0
    for c in C.HYP_C_GRID:
        mdl = _pipe(c).fit(inner_tr[cols].values, inner_tr.y.values)
        ll = _ll(mdl.predict_proba(inner_va[cols].values), inner_va.y.values)
        if ll < bl:
            best, bl = c, ll
    return best


def fit_lr(tr, te, cols, S, half_life=None):
    c = choose_C(tr, cols, S)
    if half_life:
        w = 0.5 ** ((S - 1 - tr.season.values) / half_life)             # newest training season has weight 1
        mdl = _pipe(c).fit(tr[cols].values, tr.y.values, logisticregression__sample_weight=w)
    else:
        mdl = _pipe(c).fit(tr[cols].values, tr.y.values)
    coef = mdl.steps[1][1].coef_                                          # on standardised inputs
    return mdl.predict_proba(te[cols].values), {col: float(coef[0, j] - coef[2, j]) for j, col in enumerate(cols)}


def fit_xgb(tr, te, cols, S):
    from xgboost import XGBClassifier
    kw = dict(learning_rate=0.05, max_depth=2, subsample=0.8, colsample_bytree=0.8, random_state=C.HYP_SEED, n_jobs=2, objective="multi:softprob", eval_metric="mlogloss", verbosity=0)
    a, b = tr[tr.season < S - 1], tr[tr.season == S - 1]
    es = XGBClassifier(n_estimators=400, early_stopping_rounds=30, **kw).fit(a[cols].values, a.y.values, eval_set=[(b[cols].values, b.y.values)], verbose=False)
    n = int(es.best_iteration) + 1
    return XGBClassifier(n_estimators=n, **kw).fit(tr[cols].values, tr.y.values).predict_proba(te[cols].values)


def rps(P, y):
    cum_p = np.cumsum(P, axis=1)[:, :2]
    cum_y = np.cumsum(np.eye(3)[y], axis=1)[:, :2]
    return 0.5 * ((cum_p - cum_y) ** 2).sum(1)


def run_spec(spec, ctx: Ctx, seasons=None, with_xgb: bool = True, verbose: bool = True) -> tuple[pd.DataFrame, dict]:
    """Walk-forward over validation seasons. Returns per-match results and per-fold diagnostics."""
    seasons = seasons or C.HYP_VAL_SEASONS
    rows, diag = [], []
    allcols = sorted(set(spec.base_cols) | set(spec.cand_cols))
    for S in seasons:
        F = spec.extend(ctx, S, ctx.frame(S))
        F = F.dropna(subset=allcols)                                     # identical matches for both models
        tr = F[(F.season >= C.MIN_TRAIN_SEASON) & (F.season < S)]
        te = F[F.season == S]
        Pb, _ = fit_lr(tr, te, spec.base_cols, S)
        Pc, coef = fit_lr(tr, te, spec.cand_cols, S, half_life=spec.weight_half_life)
        y = te.y.values
        r = pd.DataFrame({"match_id": te.match_id.values, "season": S, "round_id": te.round_id.values, "ll_b": -np.log(Pb[np.arange(len(y)), y]), "ll_c": -np.log(Pc[np.arange(len(y)), y]),
                          "rps_b": rps(Pb, y), "rps_c": rps(Pc, y)})
        if with_xgb and spec.xgb:
            Xb, Xc = fit_xgb(tr, te, spec.base_cols, S), fit_xgb(tr, te, spec.cand_cols, S)
            r["xll_b"] = -np.log(np.clip(Xb[np.arange(len(y)), y], 1e-12, 1)); r["xll_c"] = -np.log(np.clip(Xc[np.arange(len(y)), y], 1e-12, 1))
        for label, col in spec.subsets.items():
            r[f"sub_{label}"] = te[col].values.astype(bool)
        rows.append(r)
        p = ctx.params(S)
        diag.append({"fold": S, "n": len(te), "coef": coef, "elo": [p.K, p.hfa, p.keep, p.prior]})
        if verbose:
            print(f"  fold {S}: n={len(te)}  d(logloss)={r.ll_c.mean() - r.ll_b.mean():+.4f}", flush=True)
    return pd.concat(rows, ignore_index=True), {"folds": diag}


# ------------------------------------------------------------------------------------- statistics
def bootstrap_diff(d: np.ndarray, rounds: np.ndarray, B: int = C.HYP_BOOT, seed: int = C.HYP_SEED) -> dict:
    """Paired bootstrap of the mean difference, resampling whole rounds."""
    u, inv = np.unique(rounds, return_inverse=True)
    s = np.bincount(inv, weights=d); c = np.bincount(inv).astype(float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(u), size=(B, len(u)))
    means = s[idx].sum(1) / c[idx].sum(1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    p = max(2 * min((means >= 0).mean(), (means <= 0).mean()), 1.0 / B)
    se = float(means.std(ddof=1))
    return {"mean": float(d.mean()), "lo": float(lo), "hi": float(hi), "p": float(min(p, 1.0)), "se": se, "sde": 2.8 * se}


def summarize(res: pd.DataFrame, a: str = "ll_c", b: str = "ll_b") -> dict:
    d = (res[a] - res[b]).values
    out = bootstrap_diff(d, res.round_id.values)
    per = res.assign(d=d).groupby("season").d.mean()
    out.update({"n": len(res), "seasons": int(len(per)), "seasons_improved": int((per < 0).sum()), "ll_base": float(res[b].mean()), "ll_cand": float(res[a].mean())})
    return out


def verdict(s: dict, bh_pass: bool, long: bool = True) -> tuple[str, str]:
    """(verdict, label). Order: Harmful, Supported, No useful effect, Inconclusive (+ descriptive label)."""
    lo, hi = s["lo"], s["hi"]
    if lo > 0:
        return "Harmful", ""
    share_ok = (not long) or (s["seasons_improved"] / max(s["seasons"], 1) >= C.HYP_SEASON_SHARE)
    if hi < 0 and bh_pass and share_ok:
        return "Supported", ""
    if lo > -C.HYP_MARGIN_NONE:
        return "No useful effect", ""
    return "Inconclusive", "large gain ruled out" if lo > -C.HYP_MARGIN_LARGE else ""


def benjamini_hochberg(pvals: dict[str, float], q: float = C.HYP_BH_Q) -> dict[str, bool]:
    items = sorted(pvals.items(), key=lambda kv: kv[1]); m = len(items)
    k = 0
    for i, (_, p) in enumerate(items, 1):
        if p <= q * i / m:
            k = i
    ok = {name for name, _ in items[:k]}
    return {name: name in ok for name in pvals}
