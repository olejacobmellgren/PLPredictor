"""Upcoming predictions."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, Path(__file__).resolve().parent.as_posix())
import pandas as pd
import streamlit as st
import ui

from src import config as C
from src import dash_data as D
from src import history as H
from src import value as V

ui.setup("Upcoming")
st.title("Upcoming matches")
st.caption("Chances of a home win, a draw and an away win. A prediction is a probability, not a promise: even a 70% favourite fails to win about 3 times in 10.")


def card(r, preds: pd.DataFrame, is_next: bool, chal: dict) -> None:
    ko = H.to_oslo(r.kickoff_utc)
    has = pd.notna(r.p_home)
    badges = (ui.mode_badge(r.mode) if has else "") + (' <span class="badge next">Next kickoff</span>' if is_next else "") + (' <span class="badge">Underway or awaiting result</span>' if r.phase == "underway" else "")
    top = f'<div class="row"><span class="teams">{ui.team_html(r.home)} <span class="muted">v</span> {ui.team_html(r.away)}</span><span><span class="ko">{ko:%H:%M}</span> {badges}</span></div>'
    if has:
        txt, t = ui.top_text(r.p_home, r.p_draw, r.p_away, r.home, r.away)
        pr = max(r.p_home, r.p_draw, r.p_away)
        body = ui.prob_bar(r.p_home, r.p_draw, r.p_away, r.home, r.away)
        body += f'<div class="row small" style="margin-top:.35rem"><span>Most likely: <b>{ui.ICON[t]} {ui.esc(txt)}</b> ({H.round_percentages((r.p_home, r.p_draw, r.p_away))[("H", "D", "A").index(t)]}%)</span>{ui.label_badge(pr)}</div>'
        ch = ui.fmt_change(D.early_change(preds, r.match_id))
        if ch:
            body += f'<div class="small" style="margin-top:.3rem">{ui.esc(ch)}</div>'
        if pd.notna(r.prob_h):
            c = D.vs_bookmakers((r.p_home, r.p_draw, r.p_away), (r.prob_h, r.prob_d, r.prob_a))
            sg = lambda v: f"▲ {v} higher" if v > 0 else f"▼ {-v} lower" if v < 0 else "same"
            body += (f'<div class="small" style="margin-top:.45rem" title="Odds from football-data.co.uk, bookmaker margin removed. Shown only for comparison; the model never uses odds.">'
                     f'<b>Bookmakers</b> ({ui.esc(r.odds_source)}): Home {c["book"][0]}% · Draw {c["book"][1]}% · Away {c["book"][2]}%<br>'
                     f'<b>Model vs bookmakers</b> (percentage points, model is…): Home {sg(c["diff"][0])} · Draw {sg(c["diff"][1])} · Away {sg(c["diff"][2])}</div>')
        if r.match_id in chal:
            cp = H.round_percentages(chal[r.match_id])
            body += (f'<div class="small" style="margin-top:.3rem" title="A second, experimental model run side by side with the deployed one. See Model performance.">'
                     f'<b>Challenger model</b>: Home {cp[0]}% · Draw {cp[1]}% · Away {cp[2]}%</div>')
        if pd.notna(r.odds_h):
            ed = V.edges((r.p_home, r.p_draw, r.p_away), (r.odds_h, r.odds_d, r.odds_a))
            hit = V.flagged((r.p_home, r.p_draw, r.p_away), (r.odds_h, r.odds_d, r.odds_a))
            nm = {"H": "Home", "D": "Draw", "A": "Away"}
            line = " · ".join(f'{n} {r.odds_h if k == "H" else r.odds_d if k == "D" else r.odds_a:.2f} ({e * 100:+.0f}%)' for (k, n), e in zip(nm.items(), ed))
            flag = f' <span class="badge">Possible value: {", ".join(nm[k] for k in hit)}</span>' if hit else ""
            body += (f'<div class="small" style="margin-top:.3rem" title="Edge = model probability x odds - 1. An estimate only; see the Value page.">'
                     f'<b>Odds</b> ({ui.esc(r.odds_source)}) and edge: {line}{flag}</div>')
        reasons, absences = D.clean(r.main_reasons), D.clean(r.key_absences)
        if reasons:
            body += f'<div class="small muted" style="margin-top:.3rem">Why: {ui.esc(reasons)}</div>'
        if absences:
            body += f'<div class="small muted">Key absences: {ui.esc(absences)}</div>'
    else:
        odds_only = f'<div class="small" style="margin-top:.4rem"><b>Bookmakers</b> ({ui.esc(r.odds_source)}): ' + " · ".join(f"{n} {v}%" for n, v in zip(("Home", "Draw", "Away"), H.round_percentages((r.prob_h, r.prob_d, r.prob_a)))) + "</div>" if pd.notna(r.prob_h) else ""
        body = odds_only + '<div class="muted" style="margin-top:.4rem">No prediction yet for this match. Click <b>Update now</b> in the sidebar; predictions are made for the next round.</div>'
    cls = "card next" if is_next else "card"
    with st.container(key=f"cardbox_{r.match_id}"):                    # the invisible button below covers the whole card (see CSS in ui.py)
        st.markdown(f'<div class="{cls}">{top}{body}</div>', unsafe_allow_html=True)
        if st.button("Open match details", key=f"open_{r.match_id}", width="stretch"):
            ui.open_match(r.match_id)


@st.fragment(run_every=C.UPCOMING_REFRESH_S)            # refreshes by itself every minute; only reads the database, never an API
def board() -> None:
    try:
        matches, preds, _ = D.frames()
    except Exception:
        ui.empty_state("No database yet. Run `python -m src.import_history`, then reload.")
        return
    up = D.upcoming(matches, preds, odds=D.odds_latest())
    chal = D.challenger_latest()
    if up.empty:
        ui.empty_state("No upcoming matches in the database. Click **Update now** in the sidebar.")
        return
    up["oslo_date"] = up.kickoff_utc.map(lambda x: H.to_oslo(x).date())
    next_id = up[up.phase == "upcoming"].match_id.iloc[0] if (up.phase == "upcoming").any() else None
    today = pd.Timestamp.now(tz="Europe/Oslo").date()

    with st.expander("Filters", expanded=False):
        c1, c2, c3 = st.columns(3)
        teams = c1.multiselect("Team", sorted(set(up.home) | set(up.away)), key="f_team")
        lo = up.oslo_date.min()
        dates = c2.date_input("Dates", value=(max(today, lo), (pd.Timestamp(max(today, lo)) + pd.Timedelta(days=7)).date()), min_value=lo, max_value=up.oslo_date.max(), key="f_dates")
        labs = c3.multiselect("Label", ["Clear favourite", "Leaning", "Too close to call"], key="f_label")
    d = up
    if teams:
        d = d[d.home.isin(teams) | d.away.isin(teams)]
    if isinstance(dates, tuple) and len(dates) == 2:
        d = d[(d.oslo_date >= dates[0]) & (d.oslo_date <= dates[1])]
    if labs:
        d = d[d.p_home.notna() & d[["p_home", "p_draw", "p_away"]].max(axis=1).map(H.label_for).isin(labs)]
    n_pred = int(d.p_home.notna().sum())
    st.caption(f"{len(d)} matches shown, {n_pred} with a prediction. Page checked {pd.Timestamp.now(tz='Europe/Oslo'):%H:%M:%S} (Oslo); refreshes every minute. Bookmaker odds are published only for the next round or so, so other matches show none.")
    if up.p_home.notna().sum() == 0:
        ui.empty_state()
    if d.empty:
        st.warning("No matches match these filters. Widen the dates or clear a filter.")
    for day, g in d.groupby("oslo_date", sort=True):
        st.subheader(pd.Timestamp(day).strftime("%A %d %B"))
        for r in g.itertuples():
            card(r, preds, r.match_id == next_id, chal)


board()
ui.footer()
