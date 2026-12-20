"""Metrics, bootstrap confidence intervals, walk-forward driver, calibration plots."""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, f1_score

from . import config as C

EPS = 1e-12


# ---------------------------------------------------------------------------------------- data
def load_modelling_data(include_final: bool = False) -> pd.DataFrame:
    """Finished matches with features, plus bookmaker probabilities (benchmark columns, prefix bm_).
    Finished 2026/27 matches are HIDDEN unless include_final=True (the one-shot final test)."""
    f = pd.read_csv(C.DATA_PROCESSED / "features.csv", parse_dates=["date"], low_memory=False)
    f = f[f.finished].copy()
    if not include_final:
        f = f[f.season < C.FINAL_TEST_SEASON]
    o = pd.read_csv(C.DATA_PROCESSED / "odds.csv")[["season", "home", "away", "prob_h", "prob_d", "prob_a"]]
    o = o.rename(columns={"prob_h": "bm_h", "prob_d": "bm_d", "prob_a": "bm_a"})
    f = f.merge(o, on=["season", "home", "away"], how="left")
    f["y"] = f["y"].astype(int)
    return f.sort_values(["date", "home"]).reset_index(drop=True)


# -------------------------------------------------------------------------------------- metrics
def _onehot(y: np.ndarray) -> np.ndarray:
    return np.eye(3)[np.asarray(y, dtype=int)]


def per_match_log_loss(p: np.ndarray, y: np.ndarray) -> np.ndarray:
    return -np.log(np.clip(p[np.arange(len(y)), y], EPS, 1.0))


def per_match_brier(p: np.ndarray, y: np.ndarray) -> np.ndarray:
    return ((p - _onehot(y)) ** 2).sum(axis=1)             # sum over the 3 classes (not divided by 3)


def per_match_rps(p: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Ranked probability score for ordered outcomes H < D < A (lower is better)."""
    cp, co = np.cumsum(p, axis=1)[:, :2], np.cumsum(_onehot(y), axis=1)[:, :2]
    return ((cp - co) ** 2).sum(axis=1) / 2.0


def summarize(p: np.ndarray, y: np.ndarray, degenerate: bool = False) -> dict:
    pred = p.argmax(axis=1)
    return {"log_loss": np.nan if degenerate else per_match_log_loss(p, y).mean(),
            "rps": np.nan if degenerate else per_match_rps(p, y).mean(),
            "brier": np.nan if degenerate else per_match_brier(p, y).mean(),
            "accuracy": float((pred == y).mean()),
            "macro_f1": float(f1_score(y, pred, average="macro", labels=[0, 1, 2], zero_division=0)),
            "draw_pred_share": float((pred == 1).mean())}


def bootstrap_mean_ci(x: np.ndarray, n: int = C.BOOTSTRAP_N, seed: int = C.SEED, alpha: float = 0.05):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), (n, len(x)))
    means = x[idx].mean(axis=1)
    return float(x.mean()), float(np.quantile(means, alpha / 2)), float(np.quantile(means, 1 - alpha / 2))


def paired_diff_ci(loss_a: np.ndarray, loss_b: np.ndarray, **kw):
    """CI for mean(loss_a - loss_b). Negative = model A better. Resamples MATCHES jointly (paired)."""
    return bootstrap_mean_ci(np.asarray(loss_a) - np.asarray(loss_b), **kw)


def calibration_table(p: np.ndarray, y: np.ndarray, cls: int, bins: int = 8) -> pd.DataFrame:
    q = np.unique(np.quantile(p[:, cls], np.linspace(0, 1, bins + 1)))
    b = np.clip(np.digitize(p[:, cls], q[1:-1]), 0, len(q) - 2)
    t = pd.DataFrame({"bin": b, "p": p[:, cls], "obs": (y == cls).astype(float)})
    g = t.groupby("bin").agg(mean_pred=("p", "mean"), obs_rate=("obs", "mean"), n=("p", "size"))
    return g.reset_index(drop=True)


def ece(p: np.ndarray, y: np.ndarray) -> float:
    """Mean over classes of the count-weighted |mean predicted - observed| across quantile bins."""
    out = []
    for c in range(3):
        t = calibration_table(p, y, c)
        out.append((t.n * (t.mean_pred - t.obs_rate).abs()).sum() / t.n.sum())
    return float(np.mean(out))


def plot_calibration(preds: dict[str, np.ndarray], y: np.ndarray, path, title: str = "") -> None:
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.4))
    for c, ax in enumerate(axes):
        ax.plot([0, 1], [0, 1], "k--", lw=1, label="perfect")
        for name, p in preds.items():
            t = calibration_table(p, y, c)
            ax.plot(t.mean_pred, t.obs_rate, "o-", ms=4, lw=1.3, label=name)
        ax.set_title(f"{['Home win', 'Draw', 'Away win'][c]}"); ax.set_xlabel("predicted probability"); ax.set_ylabel("observed frequency")
        ax.grid(alpha=.3)
    axes[0].legend(fontsize=8)
    fig.suptitle(title); fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


def plot_confusion(p: np.ndarray, y: np.ndarray, path, title: str = "") -> np.ndarray:
    cm = confusion_matrix(y, p.argmax(1), labels=[0, 1, 2])
    fig, ax = plt.subplots(figsize=(4.4, 4))
    ax.imshow(cm, cmap="Blues")
    for i in range(3):
        for j in range(3):
            ax.text(j, i, cm[i, j], ha="center", va="center", color="black" if cm[i, j] < cm.max() * .6 else "white")
    ax.set_xticks(range(3), ["H", "D", "A"]); ax.set_yticks(range(3), ["H", "D", "A"])
    ax.set_xlabel("predicted"); ax.set_ylabel("actual"); ax.set_title(title, fontsize=9)
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)
    return cm


# --------------------------------------------------------------------------------- walk-forward
def walk_forward(make_model, df: pd.DataFrame, test_seasons, train_min: int = C.MIN_TRAIN_SEASON) -> pd.DataFrame:
    """For each test season S: fit on seasons [train_min, S-1], predict S. Rows of df are already built
    chronologically (rolling features/Elo update after every match date), so in-season updates are inherent."""
    out = []
    for s in test_seasons:
        tr = df[(df.season >= train_min) & (df.season < s)]
        te = df[df.season == s]
        assert tr.date.max() < te.date.min(), "training data must precede the test season"
        m = make_model()
        m.fit(tr)
        p = m.predict_proba(te)
        assert np.allclose(p.sum(axis=1), 1.0, atol=1e-6) and (p >= 0).all()
        out.append(pd.DataFrame({"match_id": te.match_id.values, "season": s, "y": te.y.values,
                                 "pH": p[:, 0], "pD": p[:, 1], "pA": p[:, 2]}))
    return pd.concat(out, ignore_index=True)
