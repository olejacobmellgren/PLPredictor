"""One team at a time."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, Path(__file__).resolve().parents[1].as_posix())
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import ui

from src import config as C
from src import dash_data as D
from src import history as H
from src import perf as P

ui.setup("Teams")
st.title("Teams")
try:
    matches, preds, _ = ui.load_frames()
except Exception:
    ui.empty_state("No database yet. Run `python -m src.import_history`, then reload."); st.stop()


@st.cache_data(show_spinner=False)
def features() -> pd.DataFrame:
    return pd.read_csv(C.DATA_PROCESSED / "features.csv", usecols=["match_id", "date", "home", "away", "h_elo", "a_elo", "finished"], parse_dates=["date"])


cur_season = int(matches[matches.status == "finished"].season.max())
clubs = sorted(set(matches[matches.season == cur_season].home) | set(matches[matches.season == cur_season].away))
team = st.selectbox("Team", clubs, key="team")
st.markdown(f"## {ui.team_html(team)}", unsafe_allow_html=True)
g = D.team_games(matches, team)
if g.empty:
    st.info("No finished matches for this team in the data."); st.stop()

# ---------------------------------------------------------------- form
st.subheader("Form")
last = g.tail(5).iloc[::-1]
st.markdown(" ".join(f'<span class="chip {"W" if x.pts == 3 else "D" if x.pts == 1 else "L"}" title="{ui.esc(x.opponent)} {x.gf}–{x.ga}">{"W" if x.pts == 3 else "D" if x.pts == 1 else "L"}</span>' for x in last.itertuples()) +
            f' <span class="muted">newest first · {last.pts.sum()} points from the last {len(last)}</span>', unsafe_allow_html=True)
for x in last.itertuples():
    st.markdown(f'<div class="small">{x.gf}–{x.ga} {"home" if x.venue == "H" else "away"} v {ui.esc(x.opponent)} <span class="muted">{x.date:%d %b %Y}</span></div>', unsafe_allow_html=True)

# ---------------------------------------------------------------- Elo
st.subheader("Elo rating over time", help="Elo is a strength rating built only from past results: it goes up after wins and down after losses, more so against strong teams. Average is about 1500.")
F = features()
fh = F[F.home == team][["date", "h_elo"]].rename(columns={"h_elo": "elo"}); fa = F[F.away == team][["date", "a_elo"]].rename(columns={"a_elo": "elo"})
e = pd.concat([fh, fa]).sort_values("date")
e = e[e.date >= pd.Timestamp(f"{cur_season - st.slider('Seasons back', 1, 8, 3, key='t_back')}-07-01")]
if e.empty:
    st.caption("No Elo history in the data.")
else:
    fig = go.Figure(go.Scatter(x=e.date, y=e.elo, mode="lines", line=dict(color=ui.HOME_C), hovertemplate="%{x|%d %b %Y}: %{y:.0f}<extra></extra>"))
    fig.update_layout(height=280, margin=dict(l=0, r=0, t=10, b=0), yaxis_title="Elo")
    st.plotly_chart(fig, width="stretch")
    st.caption("Rating before each match (so the latest point is the rating going into the next game). Includes upcoming fixtures.")

# ---------------------------------------------------------------- attack/defence trend
st.subheader("Attack and defence trend")
w = st.slider("Rolling window (matches)", 5, 20, 10, key="t_win")
cs = g[g.season >= cur_season - 2].copy()
if len(cs) > w:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=cs.date, y=cs.gf.rolling(w).mean(), name="Goals scored per game", line=dict(color=ui.HOME_C)))
    fig.add_trace(go.Scatter(x=cs.date, y=cs.ga.rolling(w).mean(), name="Goals conceded per game", line=dict(color=ui.AWAY_C, dash="dash")))
    fig.update_layout(height=280, margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h", y=-0.25))
    st.plotly_chart(fig, width="stretch")
    st.caption("Solid line = attack (higher is better). Dashed line = defence (lower is better). Last three seasons.")
else:
    st.caption("Not enough matches for this window.")

# ---------------------------------------------------------------- home / away record
st.subheader(f"Home and away record, {cur_season}/{str(cur_season + 1)[-2:]}")
cg = g[g.season == cur_season]
rec = []
for v, nm in (("H", "Home"), ("A", "Away"), (None, "Total")):
    s = cg if v is None else cg[cg.venue == v]
    rec.append({"": nm, "P": len(s), "W": int((s.pts == 3).sum()), "D": int((s.pts == 1).sum()), "L": int((s.pts == 0).sum()), "GF": int(s.gf.sum()), "GA": int(s.ga.sum()), "Pts": int(s.pts.sum()),
                "Pts/game": round(s.pts.mean(), 2) if len(s) else None})
st.dataframe(pd.DataFrame(rec), hide_index=True, width="stretch")

# ---------------------------------------------------------------- next fixtures
st.subheader("Next fixtures and how much to trust the model for this team")
up = D.upcoming(matches, preds)
up = up[(up.home == team) | (up.away == team)].head(5)
if up.empty:
    st.caption("No upcoming fixtures in the data.")
for r in up.itertuples():
    opp = r.away if r.home == team else r.home
    head = f'{H.fmt_oslo(r.kickoff_utc, "%a %d %b %H:%M")} · {"home" if r.home == team else "away"} v {ui.esc(opp)}'
    if pd.notna(r.p_home):
        mine, theirs = (r.p_home, r.p_away) if r.home == team else (r.p_away, r.p_home)
        w_, d_, l_ = H.round_percentages((mine, r.p_draw, theirs))
        st.markdown(f'<div class="card"><div class="small"><b>{head}</b> {ui.mode_badge(r.mode)}</div><div class="legend">{"<span>" + ui.esc(team) + " win <b>" + str(w_) + "%</b></span>"}<span>Draw <b>{d_}%</b></span><span>{ui.esc(opp)} win <b>{l_}%</b></span></div></div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="card"><div class="small"><b>{head}</b></div><div class="muted small">No prediction yet.</div></div>', unsafe_allow_html=True)
_, sc = ui.pick_source(matches, preds, key="t_source")
st.markdown("**How well the model has predicted this team's matches**")
ts = sc[(sc.home == team) | (sc.away == team)]
if ts.empty:
    st.caption("No scored matches for this team in the chosen set yet.")
else:
    ui.metric_row(P.metrics(ts))
    if len(ts) < C.TEAM_MIN_MATCHES:
        st.warning(f"⚠ Small sample: fewer than {C.TEAM_MIN_MATCHES} matches. Don't read much into these numbers.")

# ---------------------------------------------------------------- absences
st.subheader("Current absences")
mine = up[up.key_absences.notna()]
shown = False
for r in mine.itertuples():
    parts = {p.split(":", 1)[0].strip(): p.split(":", 1)[1].strip() for p in D.clean(r.key_absences).split(" | ") if ":" in p}
    if team in parts:
        st.markdown(f"**{parts[team]}** <span class='muted'>(as stored with the prediction for {ui.esc(r.home)} v {ui.esc(r.away)}, made {H.fmt_oslo(r.created_utc, '%a %d %b %H:%M')} Oslo; key players only)</span>", unsafe_allow_html=True)
        shown = True
        break
if not shown:
    st.caption("No absence information is stored for this team's next prediction.")
ui.footer()
