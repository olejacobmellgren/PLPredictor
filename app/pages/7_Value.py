"""Value bets: model probability against odds. Market-average odds are used by default; Norsk Tipping odds you type in replace them per match. Display only."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, Path(__file__).resolve().parents[1].as_posix())
import pandas as pd
import streamlit as st
import ui

from src import config as C
from src import dash_data as D
from src import db
from src import history as H
from src import value as V

ui.setup("Value")
st.title("Value bets")
st.caption("Edge = model probability × odds − 1: the profit per 1 NOK staked if the model were exactly right. By default the odds are the market average from football-data.co.uk; "
           "type in Norsk Tipping's odds for a match and those are used instead. The model is only about as good as the bookmakers, so a flagged edge is an estimate "
           "with plenty of noise, not a sure thing. Nothing here is used by the model.")
try:
    matches, preds, _ = D.frames()
except Exception:
    ui.empty_state("No database yet. Run `python -m src.import_history`, then reload."); st.stop()

up = D.upcoming(matches, preds, odds=D.odds_latest())
up = up[(up.phase == "upcoming")].copy()
NAME = {"H": "Home", "D": "Draw", "A": "Away"}

# ---------------------------------------------------------------------------------------- enter Norsk Tipping odds
with st.expander("Enter Norsk Tipping odds", expanded=False):
    if up.empty:
        st.write("No upcoming matches.")
    else:
        lab = {r.match_id: f"{H.to_oslo(r.kickoff_utc):%a %d %b %H:%M}  {r.home} v {r.away}" for r in up.itertuples()}
        with st.form("nt_form", clear_on_submit=True):
            mid = st.selectbox("Match", list(lab), format_func=lab.get)
            c1, c2, c3 = st.columns(3)
            oh = c1.number_input("Home win", min_value=1.01, value=None, step=0.05, format="%.2f", placeholder="e.g. 1.85")
            od = c2.number_input("Draw", min_value=1.01, value=None, step=0.05, format="%.2f", placeholder="e.g. 3.60")
            oa = c3.number_input("Away win", min_value=1.01, value=None, step=0.05, format="%.2f", placeholder="e.g. 4.20")
            if st.form_submit_button("Save odds"):
                try:
                    with db.session() as con:
                        V.add_manual_odds(con, mid, oh, od, oa)
                    st.success("Saved. The match now uses your Norsk Tipping odds."); st.rerun()
                except V.OddsRejected as e:
                    st.error(str(e))

# ---------------------------------------------------------------------------------------- table
d = up[up.p_home.notna() & up.odds_h.notna()].copy()
n_no_odds = int((up.p_home.notna() & up.odds_h.isna()).sum())
if d.empty:
    ui.empty_state("No upcoming match has both a prediction and odds yet. Click **Update now** in the sidebar, or enter Norsk Tipping odds above.")
    st.stop()

rows = []
for r in d.itertuples():
    p, o = (r.p_home, r.p_draw, r.p_away), (r.odds_h, r.odds_d, r.odds_a)
    e = V.edges(p, o); hit = V.flagged(p, o)
    best = max(range(3), key=lambda i: e[i])
    rows.append({"Kickoff": H.to_oslo(r.kickoff_utc).strftime("%a %d %b %H:%M"), "Match": f"{r.home} v {r.away}", "Odds from": r.odds_source,
                 "Best pick": NAME["HDA"[best]], "Model %": round(p[best] * 100), "Odds": o[best], "Edge %": round(e[best] * 100, 1),
                 "Home": f"{o[0]:.2f} ({e[0] * 100:+.0f}%)", "Draw": f"{o[1]:.2f} ({e[1] * 100:+.0f}%)", "Away": f"{o[2]:.2f} ({e[2] * 100:+.0f}%)",
                 "Value?": "Yes" if hit else "", "_sort": e[best]})
t = pd.DataFrame(rows).sort_values("_sort", ascending=False).drop(columns="_sort")
n_flag = int((t["Value?"] == "Yes").sum())
st.subheader(f"{n_flag} possible value bet{'s' if n_flag != 1 else ''} (edge at least {C.VALUE_MIN_EDGE * 100:.0f}%)")
st.dataframe(t, hide_index=True, width="stretch")
st.caption("Home / Draw / Away show the odds and, in brackets, the edge for that outcome. 'Best pick' is the outcome with the highest edge for the match, even when it is below the threshold. "
           "A match with market-average odds is compared with a price you may not be able to get at Norsk Tipping, whose margin is usually larger. "
           + (f"{n_no_odds} upcoming match(es) have a prediction but no odds yet." if n_no_odds else ""))
ui.footer()
