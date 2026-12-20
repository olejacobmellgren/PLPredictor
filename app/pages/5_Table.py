"""League table, with an optional title / top-4 / relegation simulation."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, Path(__file__).resolve().parents[1].as_posix())
import pandas as pd
import streamlit as st
import ui

from src import config as C
from src import dash_data as D

ui.setup("Table")
st.title("League table")
try:
    matches, preds, _ = ui.load_frames()
except Exception:
    ui.empty_state("No database yet. Run `python -m src.import_history`, then reload."); st.stop()

season = int(matches[matches.status == "finished"].season.max())
tab = D.standings(matches, season)
if tab.empty:
    ui.empty_state("No finished matches this season yet."); st.stop()
st.caption(f"{season}/{str(season + 1)[-2:]}, from finished matches only (postponed matches are not counted).")


@st.cache_data(show_spinner=False)
def next_features(season: int) -> pd.DataFrame:
    f = pd.read_csv(C.DATA_PROCESSED / "features.csv", low_memory=False)
    return f[(f.season == season) & (~f.finished)].sort_values(["date", "match_id"])


nf = next_features(season)
elo = {}
for r in nf.itertuples():                                              # rating going into each team's next match
    elo.setdefault(r.home, r.h_elo); elo.setdefault(r.away, r.a_elo)
form = {}
for t in tab.index:
    g = D.team_games(matches, t).tail(5).iloc[::-1]
    form[t] = " ".join("W" if p == 3 else "D" if p == 1 else "L" for p in g.pts)
show = tab.reset_index()
show["Elo"] = show.Team.map(lambda t: round(elo[t]) if t in elo else None)
show["Form (last 5, newest first)"] = show.Team.map(form)
show["Zone"] = ["Top 4" if p <= 4 else "Down" if p > len(show) - 3 else "" for p in show.Pos]
st.dataframe(show[["Pos", "Team", "Zone", "P", "W", "D", "L", "GF", "GA", "GD", "Pts", "Elo", "Form (last 5, newest first)"]], hide_index=True, width="stretch", height=38 + 35 * len(show),
             column_config={"Elo": st.column_config.NumberColumn(help="Strength rating from past results. Average is about 1500."), "GD": st.column_config.NumberColumn("GD", help="Goal difference")})
st.caption("Zone: Top 4, or Down = bottom 3 (relegation places). Elo is the rating going into the team's next match.")

# ------------------------------------------------------------------ simulation (optional extra)
st.subheader("Season simulation (estimates)")
rem = nf
st.write(f"Plays the {len(rem)} remaining fixtures 10,000 times using the model's chances for each match, then counts how often each team finishes first, in the top 4 or in the bottom 3.")
with st.expander("Limits of this estimate"):
    st.markdown("- Every match uses the model's probability **as of today**; ratings, form, injuries and transfers do not change as the simulated season goes on.\n"
                "- Points ties are broken by current goal difference (future goals are not simulated).\n- Fixtures without a kickoff time yet are included; postponed ones are too, as if played.\n"
                "- The model is only modestly better than the bookmakers' odds, so treat these as rough chances, not forecasts you can bank on.")


@st.cache_data(show_spinner="Simulating 10,000 seasons…")
def run_sim(season: int, key: str) -> pd.DataFrame:
    from src import predict
    model, _ = predict.load_model()
    probs = model.predict_proba(next_features(season))
    return D.simulate_season(tab, next_features(season), probs)


if len(rem) == 0:
    st.caption("No fixtures left to simulate.")
elif st.button("Run the simulation", key="sim"):
    st.session_state["sim_done"] = True
if len(rem) and st.session_state.get("sim_done"):
    key = f"{tab.Pts.sum()}-{len(rem)}"
    sim = run_sim(season, key)
    out = sim.assign(**{c: sim[c].map(lambda v: "<1%" if 0 < v < 1 else ">99%" if 99 < v < 100 else f"{v:.0f}%") for c in ("Title", "Top 4", "Relegation")}, **{"Expected points": sim["Expected points"].round(0).astype(int)})
    st.dataframe(out.rename(columns={"Title": "Win the title", "Top 4": "Finish top 4", "Relegation": "Relegated (bottom 3)"}), hide_index=True, width="stretch", height=min(60 + 35 * len(out), 780))
    st.caption("Estimates, not certainties. Based on 10,000 simulated seasons.")
ui.footer()
