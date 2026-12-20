"""Finished matches against what was predicted."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, Path(__file__).resolve().parents[1].as_posix())
import pandas as pd
import streamlit as st
import ui

from src import history as H

ui.setup("Results")
st.title("Results")
st.caption("Each finished match with the prediction made before kickoff. **Hit** means the most likely outcome happened. Always read the probability too: a miss at 40% is very different from a miss at 80%.")
try:
    matches, preds, _ = ui.load_frames()
except Exception:
    ui.empty_state("No database yet. Run `python -m src.import_history`, then reload."); st.stop()

src, sc = ui.pick_source(matches, preds)
if sc.empty:
    st.stop()
sc = sc.copy()
sc["mode_label"] = sc["mode"].map({"early": "Early", "lineup": "Lineups confirmed"})
with st.expander("Filters", expanded=False):
    c1, c2, c3 = st.columns(3)
    seasons = sorted(sc.season.unique(), reverse=True)
    season = c1.multiselect("Season (starting year)", seasons, default=seasons[:1], key="r_season")
    teams = c2.multiselect("Team", sorted(set(sc.home) | set(sc.away)), key="r_team")
    rounds = c3.multiselect("Round", sorted(sc.gameweek.dropna().astype(int).unique()), key="r_round")
    c4, c5 = st.columns(2)
    hm = c4.radio("Hit or miss", ["All", "Hit", "Miss"], horizontal=True, key="r_hm")
    modes = c5.multiselect("Mode", ["Early", "Lineups confirmed"], key="r_mode")
d = sc
if season:
    d = d[d.season.isin(season)]
if teams:
    d = d[d.home.isin(teams) | d.away.isin(teams)]
if rounds:
    d = d[d.gameweek.isin(rounds)]
if hm != "All":
    d = d[d.hit == (hm == "Hit")]
if modes:
    d = d[d.mode_label.isin(modes)]
if d.empty:
    st.warning("No matches match these filters."); st.stop()
d = d.sort_values(["match_date", "match_id"], ascending=False)

ui.metric_row({"n": len(d), "hit_rate": d.hit.mean(), "log_loss": d.log_loss.mean()}, " (shown)")
if src == "live" and len(d) < 50:
    st.caption("Too early to judge: fewer than 50 live matches.")

name = {"H": "Home win", "D": "Draw", "A": "Away win"}
tbl = pd.DataFrame({
    "Date": d.match_date, "Round": d.gameweek.map(lambda x: "" if pd.isna(x) else int(x)), "Match": d.home + " v " + d.away,
    "Score": d.home_goals.astype(int).astype(str) + "–" + d.away_goals.astype(int).astype(str),
    "Predicted": [f"{name[o]} {round(max(a, b, c) * 100)}%" for o, a, b, c in zip(d.predicted, d.p_home, d.p_draw, d.p_away)],
    "Chance given to what happened": (d.p_actual * 100).round(0).astype(int).astype(str) + "%",
    "Hit / Miss": d.hit.map({True: "✔ Hit", False: "✘ Miss"}), "Mode": d.mode_label if src == "live" else "—"})
st.dataframe(tbl, hide_index=True, width="stretch", height=420)
st.download_button("Download these rows as CSV", tbl.assign(Source=src, Home_prob=d.p_home.round(4).values, Draw_prob=d.p_draw.round(4).values, Away_prob=d.p_away.round(4).values,
                   Actual=d.result.values).to_csv(index=False).encode(), file_name=f"results_{src}.csv", mime="text/csv")

st.subheader("Biggest surprises")
st.caption("The finished matches (in the filter above) where the model gave the actual result the lowest chance.")
s = d.nsmallest(10, "p_actual")
for r in s.itertuples():
    st.markdown(f'<div class="small"><b>{ui.esc(r.home)} {int(r.home_goals)}–{int(r.away_goals)} {ui.esc(r.away)}</b> <span class="muted">{r.match_date}</span> · '
                f'the model gave this result only <b>{r.p_actual:.0%}</b> ({ui.esc(name[r.result])}); it expected {ui.esc(name[r.predicted])} ({r.top_prob:.0%})</div>', unsafe_allow_html=True)
if (~d.result_verified.astype(bool)).any():
    st.caption(f"{int((~d.result_verified.astype(bool)).sum())} matches have a score that two data sources disagreed on; check them before drawing conclusions.")
ui.footer()
