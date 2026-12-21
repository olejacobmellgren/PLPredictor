"""How good are the predictions?"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, Path(__file__).resolve().parents[1].as_posix())
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import ui

from src import challenger as CH
from src import config as C
from src import db
from src import history as H
from src import perf as P

ui.setup("Model performance")
st.title("Model performance")
st.caption("Hit rate, log loss and the number of matches are always shown together, because a hit rate on a few matches means very little.")
with st.expander("What do these mean?"):
    st.markdown(f"- **Hit rate**: {ui.TIP_HIT}\n- **Log loss**: {ui.TIP_LL}\n- Football is noisy: even the bookmakers only pick the right result about 53% of the time.")
try:
    matches, preds, _ = ui.load_frames()
except Exception:
    ui.empty_state("No database yet. Run `python -m src.import_history`, then reload."); st.stop()


@st.cache_data(show_spinner=False)
def comparators(ids: tuple):
    f = pd.read_csv(C.DATA_PROCESSED / "features.csv", low_memory=False); o = pd.read_csv(C.DATA_PROCESSED / "odds.csv")
    return P.elo_only_and_bookmaker(list(ids), f, o)


src, sc = ui.pick_source(matches, preds)
if sc.empty:
    st.stop()
seasons = sorted(sc.season.unique(), reverse=True)
chosen = st.multiselect("Seasons (starting year)", seasons, default=seasons if src == "live" else [s for s in seasons if s <= 2025][:3] or seasons[:1], key="p_seasons")
sc = sc[sc.season.isin(chosen)] if chosen else sc
if sc.empty:
    st.stop()
M = P.metrics(sc)
st.subheader("Headline")
ui.metric_row(M)
lo, hi = P.wilson(int(sc.hit.sum()), len(sc))
st.caption(f"With {len(sc)} matches the true hit rate is likely between {lo:.0%} and {hi:.0%} (95% range).")
if src == "live" and len(sc) < C.MIN_LIVE_MATCHES:
    st.warning(f"**Too early to judge.** Only {len(sc)} live matches have finished (the minimum is {C.MIN_LIVE_MATCHES}). The numbers below are shown for completeness, not as evidence.")

# ------------------------------------------------------------------ comparison
st.subheader("Against simple alternatives")
comps = comparators(tuple(sc.match_id))
tbl, n_common = P.compare_models(sc, comps)
if n_common == 0:
    st.caption("No comparison is possible: the comparison data does not cover these matches.")
else:
    show = pd.DataFrame({"Model": tbl.Model, "Matches (n)": tbl.n, "Hit rate": tbl.hit_rate.map(lambda x: ui.pct(x, 1)), "Log loss (lower is better)": tbl.log_loss.map(lambda x: "n/a" if pd.isna(x) else f"{x:.3f}")})
    st.dataframe(show, hide_index=True, width="stretch")
    st.caption(f"All rows use exactly the same {n_common} matches ({len(sc) - n_common} excluded because odds were missing). Bookmaker odds are only a benchmark; the model never sees them. "
               "'Always home' has no log loss because it claims 100% certainty. Differences of a few thousandths in log loss are within noise.")

# ------------------------------------------------------------------ rolling
st.subheader("Over time")
win = st.slider("Rolling window (matches)", 20, 200, 50, 10, key="p_win")
ro = P.rolling(sc, win)
if len(ro) < 2:
    st.caption(f"Not enough matches for a rolling view with a window of {win}.")
else:
    c1, c2 = st.columns(2)
    for col, key, title, fmt in ((c1, "hit_rate", "Hit rate", ".0%"), (c2, "log_loss", "Log loss (lower is better)", ".2f")):
        fig = go.Figure(go.Scatter(x=ro.match_date, y=ro[key], mode="lines", line=dict(color=ui.HOME_C)))
        fig.update_layout(title=f"{title}, last {win} matches", height=260, margin=dict(l=0, r=0, t=40, b=0), yaxis_tickformat=fmt if key == "hit_rate" else None)
        col.plotly_chart(fig, width="stretch")

# ------------------------------------------------------------------ calibration
st.subheader("Are the percentages honest?")
cal = P.calibration(sc)
fig = go.Figure(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", line=dict(dash="dash", color="#9AA0A6"), name="Perfect"))
fig.add_trace(go.Scatter(x=cal.stated, y=cal.observed, mode="lines+markers", marker=dict(size=np.clip(cal.n ** 0.5, 5, 22), color=ui.HOME_C), line=dict(color=ui.HOME_C), name="Model",
                         customdata=cal.n, hovertemplate="Stated %{x:.0%}<br>Happened %{y:.0%}<br>%{customdata} predictions<extra></extra>"))
fig.update_layout(height=340, margin=dict(l=0, r=0, t=10, b=0), xaxis=dict(title="Chance the model gave", tickformat=".0%", range=[0, 1]), yaxis=dict(title="How often it happened", tickformat=".0%", range=[0, 1]),
                  legend=dict(orientation="h", y=-0.25))
st.plotly_chart(fig, width="stretch")
st.caption("Points on the dashed line mean 'when the model said 30%, it happened about 30% of the time'. Bigger dots = more predictions. Each match contributes three points (home, draw, away); sparse bins at the ends are noisy.")

# ------------------------------------------------------------------ confusion
st.subheader("What it predicted vs what happened")
cm = P.confusion(sc)
lab = {"H": "Home win", "D": "Draw", "A": "Away win"}
fig = go.Figure(go.Heatmap(z=cm.values, x=[lab[c] for c in cm.columns], y=[lab[i] for i in cm.index], text=cm.values, texttemplate="%{text}", colorscale="Blues", showscale=False))
fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), xaxis_title="What happened", yaxis=dict(title="Predicted", autorange="reversed"))
st.plotly_chart(fig, width="stretch")
bp = P.by_predicted(sc)
if (bp.n == 0).any():
    st.caption("Never picking a draw is normal: a draw is rarely the single most likely outcome even though about 1 in 4 matches ends level. The model still gives draws a probability (look at the calibration chart).")
st.dataframe(bp.assign(**{"Hit rate": bp["Hit rate"].map(ui.pct), "Average chance given": bp["Average chance given"].map(ui.pct), "Log loss": bp["Log loss"].map(lambda x: "–" if pd.isna(x) else f"{x:.3f}")}), hide_index=True, width="stretch")

# ------------------------------------------------------------------ early vs lineup
st.subheader("Early vs lineups confirmed")
if src == "live":
    ev = P.early_vs_lineup(preds, matches)
    if ev.empty:
        st.caption("No finished match has both an early and a lineup prediction yet, so the two cannot be compared.")
    else:
        rows = []
        for k in ("early", "lineup"):
            x = ev[k].rename(columns={"result": "result"}); x = x.assign(result=ev["early"].result)
            rows.append({"Prediction": {"early": "Early", "lineup": "Lineups confirmed"}[k], **P.metrics(x)})
        r = pd.DataFrame(rows)
        st.dataframe(pd.DataFrame({"Prediction": r.Prediction, "Matches (n)": r.n, "Hit rate": r.hit_rate.map(lambda x: ui.pct(x, 1)), "Log loss": r.log_loss.map(lambda x: f"{x:.3f}")}), hide_index=True, width="stretch")
        st.caption("Only matches that have both. In the earlier test, lineup information did not improve the probabilities, so small differences here are expected to be noise.")
else:
    st.caption("Backtests have no lineup versions, so this comparison only exists for live predictions.")

# ------------------------------------------------------------------ challenger
st.subheader("Deployed model vs challenger")
with db.session() as _con:
    h2h = CH.head_to_head(_con)
st.caption("A second model (earlier seasons plus this one, older matches counting less) predicts the same matches as the deployed model. Both are judged only on finished matches "
           "that each predicted before kickoff, using the last prediction before kickoff. The challenger's settings were frozen on 21 Dec 2026, so only matches predicted after that count.")
if h2h["n"] == 0:
    st.info("No finished match has a prediction from both models yet. The challenger runs with **Update now** and is judged once its matches have been played.")
else:
    st.dataframe(pd.DataFrame({"Model": ["Deployed", "Challenger"], "Matches (n)": [h2h["n"]] * 2, "Hit rate": [ui.pct(h2h["deployed_hit"], 1), ui.pct(h2h["challenger_hit"], 1)],
                               "Log loss (lower is better)": [f"{h2h['deployed_ll']:.3f}", f"{h2h['challenger_ll']:.3f}"]}), hide_index=True, width="stretch")
    lead = "challenger" if h2h["diff"] > 0 else "deployed model"
    st.caption(f"Log loss difference (deployed minus challenger, positive = challenger better): {h2h['diff']:+.4f}, 95% range {h2h['lo']:+.4f} to {h2h['hi']:+.4f} (bootstrap over matches). "
               f"Currently ahead: {lead}.")
    if h2h["n"] < C.MIN_LIVE_MATCHES:
        st.warning(f"**Too early to judge.** Only {h2h['n']} matches (the minimum is {C.MIN_LIVE_MATCHES}). Treat a winner as real only when the 95% range excludes zero.")
    elif h2h["lo"] <= 0 <= h2h["hi"]:
        st.caption("The 95% range includes zero: no evidence yet that either model is better.")

# ------------------------------------------------------------------ by team
st.subheader("By team")
bt = P.by_team(sc)
st.dataframe(pd.DataFrame({"Team": bt.Team, "Matches (n)": bt.n, "Hit rate": bt["Hit rate"].map(ui.pct), "Log loss": bt["Log loss"].map(lambda x: f"{x:.3f}"),
                           "Note": np.where(bt.small, f"⚠ small sample (< {C.TEAM_MIN_MATCHES})", "")}), hide_index=True, width="stretch", height=380)
st.caption(f"Teams with fewer than {C.TEAM_MIN_MATCHES} matches are flagged: their numbers swing a lot by chance.")
ui.footer()
