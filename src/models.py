"""Models share one interface: fit(train_df) and predict_proba(df) -> (n, 3) array in order H, D, A."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from scipy.stats import poisson
from sklearn.linear_model import LogisticRegression, PoissonRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import config as C
from .features import CORE_FEATURE_COLS

warnings.filterwarnings("ignore", category=FutureWarning, module="sklearn")   # LogisticRegression(C=...) naming churn

COMPACT_COLS = ["elo_diff_hfa", "d_ewm_pts", "d_gd10", "d_sot10", "d_sota10", "d_vpts10", "d_season_ppg", "d_rest",
                "h2h_gd", "h_promoted", "a_promoted", "att_vs_def_h", "att_vs_def_a", "league_home_adv"]


class ClassRates:
    """Baseline: historical outcome rates from the training seasons."""
    name = "Outcome rates"
    degenerate = False

    def fit(self, df):
        self.p = np.bincount(df.y, minlength=3) / len(df)
        return self

    def predict_proba(self, df):
        return np.tile(self.p, (len(df), 1))


class AlwaysHome:
    """Baseline: always predicts a home win. Probabilities are degenerate, so only accuracy is meaningful."""
    name = "Always home win"
    degenerate = True

    def fit(self, df):
        return self

    def predict_proba(self, df):
        return np.tile([1.0, 0.0, 0.0], (len(df), 1))


class LogReg:
    degenerate = False

    def __init__(self, cols, C_=0.03, name=None):
        self.cols, self.C_ = list(cols), C_
        self.name = name or f"LogReg(C={C_})"

    def fit(self, df):
        self.m = make_pipeline(StandardScaler(), LogisticRegression(C=self.C_, max_iter=3000))
        self.m.fit(df[self.cols].values, df.y.values)
        return self

    def predict_proba(self, df):
        return self.m.predict_proba(df[self.cols].values)


class EloOnly(LogReg):
    def __init__(self):
        super().__init__(["elo_diff_hfa"], C_=10.0, name="Elo only")


# ---------------------------------------------------------------------------------- Poisson + DC
_OWN = ["gf10", "ga10", "ewm_gf", "ewm_ga", "sot10", "sota10", "conv10", "cs10", "season_ppg", "promoted"]


def _poisson_design(df: pd.DataFrame, home: bool) -> np.ndarray:
    own, opp = ("h", "a") if home else ("a", "h")
    cols = [df[f"{own}_{k}"].values for k in _OWN] + [df[f"{opp}_{k}"].values for k in _OWN]
    cols.append(df[f"{own}_vgf10"].values); cols.append(df[f"{opp}_vga10"].values)
    cols.append(df[f"{own}_elo"].values - df[f"{opp}_elo"].values + (C.ELO_HFA if home else 0.0))
    cols.append(df[f"{own}_rest"].values - df[f"{opp}_rest"].values)
    cols.append(np.full(len(df), 1.0 if home else 0.0))
    return np.column_stack(cols)


def dc_tau(i, j, lh, la, rho):
    t = np.ones_like(lh)
    t = np.where((i == 0) & (j == 0), 1 - lh * la * rho, t)
    t = np.where((i == 0) & (j == 1), 1 + lh * rho, t)
    t = np.where((i == 1) & (j == 0), 1 + la * rho, t)
    t = np.where((i == 1) & (j == 1), 1 - rho, t)
    return t


def score_matrices(lh: np.ndarray, la: np.ndarray, rho: float, G: int = C.POISSON_MAX_GOALS) -> np.ndarray:
    """(n, G+1, G+1) probabilities of each scoreline (home goals, away goals), Dixon-Coles corrected."""
    g = np.arange(G + 1)
    ph = poisson.pmf(g[None, :], lh[:, None]); pa = poisson.pmf(g[None, :], la[:, None])
    P = ph[:, :, None] * pa[:, None, :]
    I, J = np.meshgrid(g, g, indexing="ij")
    P = P * dc_tau(I[None], J[None], lh[:, None, None], la[:, None, None], rho)
    return P / P.sum(axis=(1, 2), keepdims=True)


def outcome_probs(P: np.ndarray) -> np.ndarray:
    G = P.shape[1]
    iu, il = np.triu_indices(G, 1), np.tril_indices(G, -1)
    away = P[:, iu[0], iu[1]].sum(1)      # home goals < away goals
    home = P[:, il[0], il[1]].sum(1)
    draw = np.trace(P, axis1=1, axis2=2)
    return np.column_stack([home, draw, away])


class PoissonDC:
    """Feature-based Poisson regression for home and away goals + Dixon-Coles low-score correction.
    One shared coefficient set for 'own team scoring against opponent' (home flag + Elo-HFA capture venue)."""
    degenerate = False

    def __init__(self, alpha=30.0, use_dc=True):
        self.alpha, self.use_dc = alpha, use_dc
        self.name = f"Poisson{'+DC' if use_dc else ''}(alpha={alpha})"

    def _lams(self, df):
        return (np.clip(self.m.predict(_poisson_design(df, True)), 0.05, 8),
                np.clip(self.m.predict(_poisson_design(df, False)), 0.05, 8))

    def fit(self, df):
        X = np.vstack([_poisson_design(df, True), _poisson_design(df, False)])
        y = np.r_[df.home_goals.values, df.away_goals.values]
        self.m = make_pipeline(StandardScaler(), PoissonRegressor(alpha=self.alpha / len(y) * 2, max_iter=2000))
        self.m.fit(X, y)
        self.rho = 0.0
        if self.use_dc:
            lh, la = self._lams(df)
            i, j = df.home_goals.values.astype(int), df.away_goals.values.astype(int)

            def nll(rho):
                tau = dc_tau(i, j, lh, la, rho)
                return -(np.log(np.clip(tau, 1e-9, None))).sum()          # only tau depends on rho
            self.rho = float(minimize_scalar(nll, bounds=(-0.25, 0.25), method="bounded").x)
        return self

    def predict_proba(self, df):
        lh, la = self._lams(df)
        return outcome_probs(score_matrices(lh, la, self.rho))

    def expected_goals(self, df):
        return self._lams(df)


class Average:
    """Simple average of the probabilities of already-configured models."""
    degenerate = False

    def __init__(self, members, name="Average"):
        self.members, self.name = members, name

    def fit(self, df):
        for m in self.members:
            m.fit(df)
        return self

    def predict_proba(self, df):
        return np.mean([m.predict_proba(df) for m in self.members], axis=0)


class XGB:
    """XGBoost multi:softprob, shallow trees, strong regularisation. Early stopping uses the MOST RECENT training
    season as validation (later data than the rows it learns from); the final model is then refit on all training
    rows with the number of rounds found."""
    degenerate = False

    def __init__(self, cols=None, max_depth=2, min_child_weight=20, reg_lambda=10.0, eta=0.03, name=None, max_rounds=600):
        self.cols = list(cols) if cols is not None else list(CORE_FEATURE_COLS)
        self.max_depth, self.mcw, self.lam, self.eta, self.max_rounds = max_depth, min_child_weight, reg_lambda, eta, max_rounds
        self.name = name or f"XGB(d={max_depth},mcw={min_child_weight},lam={reg_lambda})"

    def _make(self, n, early=None):
        import xgboost as xgb
        return xgb.XGBClassifier(objective="multi:softprob", n_estimators=n, learning_rate=self.eta, max_depth=self.max_depth,
                                 min_child_weight=self.mcw, reg_lambda=self.lam, subsample=0.8, colsample_bytree=0.5,
                                 gamma=0.0, tree_method="hist", random_state=C.SEED, n_jobs=4, eval_metric="mlogloss",
                                 early_stopping_rounds=early)

    def fit(self, df):
        last = df.season.max()
        tr, va = df[df.season < last], df[df.season == last]
        m = self._make(self.max_rounds, early=40)
        m.fit(tr[self.cols].values, tr.y.values, eval_set=[(va[self.cols].values, va.y.values)], verbose=False)
        self.best_rounds = int(m.best_iteration) + 1
        self.m = self._make(self.best_rounds)
        self.m.fit(df[self.cols].values, df.y.values, verbose=False)
        return self

    def predict_proba(self, df):
        return self.m.predict_proba(df[self.cols].values)

    def importance(self):
        return dict(zip(self.cols, self.m.feature_importances_))
