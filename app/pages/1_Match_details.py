"""Match details."""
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

ui.setup("Match details")


@st.cache_data(show_spinner=False)
def features() -> pd.DataFrame:
    return pd.read_csv(C.DATA_PROCESSED / "features.csv", low_memory=False).set_index("match_id")


@st.cache_resource(show_spinner=False)
def model():
    from src import predict
    return predict.load_model()[0]


@st.cache_data(show_spinner=False)
def likely_xi(team: str) -> list[str]:
    from src import predict
    return sorted(predict.last_starters(team))


try:
    matches, preds, lineups = ui.load_frames()
except Exception:
    ui.empty_state("No database yet. Run `python -m src.import_history`, then reload."); st.stop()

st.title("Match details")
m = matches[matches.status != "finished"].sort_values("kickoff_utc")
fin = matches[matches.status == "finished"].sort_values("match_date", ascending=False).head(60)
opts = pd.concat([m, fin])
labels = {r.match_id: f"{r.match_date}  {r.home} v {r.away}" + ("  (postponed)" if r.status == "postponed" else "  (finished)" if r.status == "finished" else "") for r in opts.itertuples()}
want = st.query_params.get("match") or st.session_state.get("match_id")
ids = list(labels)
if want and want not in labels and want in set(matches.match_id):          # a match outside the list (e.g. an older result)
    r0 = matches[matches.match_id == want].iloc[0]; labels[want] = f"{r0.match_date}  {r0.home} v {r0.away}"; ids = [want] + ids
mid = st.selectbox("Match", ids, index=ids.index(want) if want in ids else 0, format_func=labels.get, key="match_select")
st.query_params["match"] = mid; st.session_state["match_id"] = mid
r = matches[matches.match_id == mid].iloc[0]

# ---------------------------------------------------------------- header
ko = H.fmt_oslo(r.kickoff_utc, "%A %d %B, %H:%M") if pd.notna(r.kickoff_utc) else f"{r.match_date} (kickoff time not known)"
st.markdown(f"## {ui.team_html(r.home)} <span class='muted'>v</span> {ui.team_html(r.away)}", unsafe_allow_html=True)
status = {"scheduled": "Not played yet", "postponed": "Postponed: no result, and not scored", "finished": f"Full time: {int(r.home_goals)}–{int(r.away_goals)}" if r.status == "finished" else ""}[r.status]
st.caption(f"{ko} (Europe/Oslo) · Round {int(r.gameweek) if pd.notna(r.gameweek) else '?'} · {status}")

live = D.prediction_history(matches, preds, mid, "live")
bt = D.prediction_history(matches, preds, mid, "backtest")
if len(live):
    cur, src = live.iloc[-1], "live"
elif len(bt):
    cur, src = bt.iloc[-1], "backtest"
else:
    cur, src = None, None

if cur is None:
    ui.empty_state("No prediction for this match yet. Click **Update now** in the sidebar (predictions are made for the next round).")
else:
    if src == "backtest":
        st.warning("This is a **backtest**: a prediction made after the fact by a model trained only on earlier matches. It is not a live prediction.")
    txt, t = ui.top_text(cur.p_home, cur.p_draw, cur.p_away, r.home, r.away)
    st.markdown(f'<div class="card">{ui.mode_badge(cur["mode"]) if src == "live" else ""} {ui.label_badge(max(cur.p_home, cur.p_draw, cur.p_away))}'
                f'{ui.prob_bar(cur.p_home, cur.p_draw, cur.p_away, r.home, r.away)}<div class="small" style="margin-top:.4rem">Most likely: <b>{ui.ICON[t]} {ui.esc(txt)}</b>. '
                f'Made {H.fmt_oslo(cur.created_utc, "%a %d %b %H:%M")} (Oslo) with data up to {ui.esc(cur.data_cutoff or "unknown")}.</div></div>', unsafe_allow_html=True)
    if r.status == "finished":
        res = {"H": f"{r.home} win", "D": "Draw", "A": f"{r.away} win"}[r.result]
        hit = H.is_hit(cur.p_home, cur.p_draw, cur.p_away, r.result)
        pa = H.prob_of(cur.p_home, cur.p_draw, cur.p_away, r.result)
        st.markdown(f"**Result: {int(r.home_goals)}–{int(r.away_goals)} ({res}).** The most likely outcome {'**happened** ✔ Hit' if hit else '**did not happen** ✘ Miss'}; the model had given the actual result {pa:.0%}.")
    ch = ui.fmt_change(D.early_change(preds, mid)) if src == "live" else None
    if ch:
        st.info(ch)

    # ------------------------------------------------------------ how it changed
    st.subheader("How the prediction changed")
    h = live if src == "live" else bt
    if len(h) < 2:
        st.caption("Only one prediction has been made for this match so far, so there is no change to show yet.")
    else:
        fig = go.Figure()
        for col, nm, c, sym in (("p_home", f"{r.home} win", ui.HOME_C, "circle"), ("p_draw", "Draw", ui.DRAW_C, "diamond"), ("p_away", f"{r.away} win", ui.AWAY_C, "triangle-up")):
            fig.add_trace(go.Scatter(x=[H.to_oslo(x) for x in h.created_utc], y=(h[col] * 100).round(1), name=nm, mode="lines+markers", line=dict(color=c), marker=dict(symbol=sym, size=9)))
        fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), yaxis=dict(title="%", range=[0, 100]), xaxis_title="Time (Oslo)", legend=dict(orientation="h", y=-0.3), hovermode="x unified")
        st.plotly_chart(fig, width="stretch")
    show = pd.DataFrame({"Made (Oslo)": [H.fmt_oslo(x, "%d %b %H:%M") for x in h.created_utc], "Mode": h["mode"].map({"early": "Early", "lineup": "Lineups confirmed"}),
                         "Home %": [H.round_percentages(p)[0] for p in h[["p_home", "p_draw", "p_away"]].values], "Draw %": [H.round_percentages(p)[1] for p in h[["p_home", "p_draw", "p_away"]].values],
                         "Away %": [H.round_percentages(p)[2] for p in h[["p_home", "p_draw", "p_away"]].values]})
    st.dataframe(show, hide_index=True, width="stretch")

    # ------------------------------------------------------------ scorelines + drivers (need the match's input features)
    F = features()
    if mid in F.index:
        row = F.loc[mid]
        sc = D.scorelines(model(), row)
        st.subheader("Likely scorelines")
        if sc is None:
            st.caption("The current model does not produce scorelines.")
        else:
            lst, xh, xa = sc
            st.caption(f"From the goals half of the model (Poisson with a low-score correction). Expected goals: {r.home} {xh:.1f}, {r.away} {xa:.1f}. These are separate from the percentages above, which blend two models.")
            st.dataframe(pd.DataFrame({"Score": [f"{r.home} {a}–{b} {r.away}" for a, b, _ in lst], "Chance": [f"{p:.0%}" for *_, p in lst]}), hide_index=True, width="stretch")
            st.caption("Even the single most likely exact score is rarely above about 1 in 8.")

        st.subheader("What pushed it towards home or away")
        from src import predict
        items = predict.reason_items(model(), row, 8)
        fig = go.Figure(go.Bar(x=[i["contribution"] for i in items][::-1], y=[i["text"] for i in items][::-1], orientation="h",
                               marker_color=[ui.HOME_C if i["contribution"] > 0 else ui.AWAY_C for i in items][::-1],
                               hovertemplate="%{y}<br>push: %{x:+.2f}<extra></extra>"))
        fig.update_layout(height=340, margin=dict(l=0, r=10, t=10, b=0), xaxis_title="◀ away win  |  home win ▶", yaxis=dict(automargin=True))
        st.plotly_chart(fig, width="stretch")
        st.caption("Each bar is a real input value multiplied by how much the logistic-regression half of the model weights it. The goals half is not broken down this way, so this explains part of the model, not all of it.")
    else:
        st.caption("Model inputs for this match are not available, so scorelines and the explanation are left out.")

# ---------------------------------------------------------------- comparison
st.subheader("Side by side")
kutc = r.kickoff_utc if pd.notna(r.kickoff_utc) else r.match_date + "T00:00:00Z"
F = features()
if mid in F.index:
    cmp_rows = D.comparison(F.loc[mid], matches, r.home, r.away, kutc)
    hdr = f'<div class="cmp"><div class="l"><b>{ui.team_html(r.home)}</b></div><div class="c"></div><div class="r"><b>{ui.team_html(r.away)}</b></div></div>'
    out = [hdr]
    for c in cmp_rows:
        hi, ai = c["home"], c["away"]
        w = None if c["higher_better"] is None or abs(hi - ai) < 1e-9 else ("h" if (hi > ai) == c["higher_better"] else "a")
        fmt = (lambda v: f"{v:.0f}") if "Elo" in c["stat"] else (lambda v: f"{v:.1f}") if "Possession" in c["stat"] else (lambda v: f"{v:.2f}")
        tip = f' title="{ui.esc(c["tip"])}"' if c["tip"] else ""
        out.append(f'<div class="cmp"><div class="l {"win" if w == "h" else ""}">{fmt(hi)}{" ✔" if w == "h" else ""}</div><div class="c"{tip}>{ui.esc(c["stat"])}{" ⓘ" if c["tip"] else ""}</div><div class="r {"win" if w == "a" else ""}">{fmt(ai)}{" ✔" if w == "a" else ""}</div></div>')
    st.markdown("".join(out), unsafe_allow_html=True)
    st.caption("✔ marks the better value. Hover over a row name for an explanation. xG and possession are shown only when the data has them.")
else:
    st.caption("Model inputs for this match are not available, so the comparison is left out.")

# ---------------------------------------------------------------- recent matches
st.subheader("Last 5 matches")
c1, c2 = st.columns(2)
for col, team in ((c1, r.home), (c2, r.away)):
    t = D.team_recent(matches, team, kutc, 5)
    with col:
        st.markdown(f"**{ui.team_html(team)}**", unsafe_allow_html=True)
        if t.empty:
            st.caption("No earlier matches in the data.")
        for x in t.itertuples():
            st.markdown(f'<div class="small"><span class="chip {x.outcome}">{x.outcome}</span> {x.gf}–{x.ga} {"home" if x.venue == "H" else "away"} v {ui.esc(x.opponent)} <span class="muted">{x.date}</span></div>', unsafe_allow_html=True)
st.subheader("Recent head-to-head")
hh = D.head_to_head(matches, r.home, r.away, kutc, 5)
if hh.empty:
    st.caption("No earlier meetings in the data.")
else:
    st.dataframe(pd.DataFrame({"Date": hh.match_date, "Match": [f"{a} {int(x)}–{int(y)} {b}" for a, b, x, y in zip(hh.home, hh.away, hh.home_goals, hh.away_goals)]}), hide_index=True, width="stretch")

# ---------------------------------------------------------------- lineups and absences
st.subheader("Lineups and absences")
lu = lineups[lineups.match_id == mid]
if len(lu):
    last = lu[lu.fetched_utc == lu.fetched_utc.max()]
    st.success(f"Confirmed lineups, fetched {H.fmt_oslo(last.fetched_utc.iloc[0], '%a %d %b %H:%M')} (Oslo).")
    a, b = st.columns(2)
    for col, team in ((a, r.home), (b, r.away)):
        x = last[last.team == team]
        with col:
            st.markdown(f"**{team}**")
            st.markdown("Starting XI: " + (", ".join(x[x.role == "starter"].player) or "—"))
            st.caption("Bench: " + (", ".join(x[x.role == "sub"].player) or "—"))
else:
    st.info("Lineups are not confirmed yet. They usually appear 15–60 minutes before kickoff, then the prediction is updated.")
absent = D.clean(cur.key_absences) if cur is not None else None
if absent:
    st.markdown(f"**Key absences known at the time of the prediction:** {ui.esc(absent)}")
elif cur is not None:
    st.caption("No key-absence information was stored with this prediction.")
if r.status != "finished":
    with st.expander("Likely XI (last match's starters)"):
        for team in (r.home, r.away):
            try:
                xi = likely_xi(team)
            except Exception:
                xi = []
            st.markdown(f"**{team}:** " + (", ".join(xi) if xi else "not available"))
        st.caption("This is not a forecast: it is simply the starting XI of each team's most recent match in the data. Replacements are only known once real lineups are published.")

ui.footer()
