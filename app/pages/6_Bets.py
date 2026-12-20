"""My bets: log the bets you placed (single or combo), see whether they won, and the accounting. Private: stored only in the local database."""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, Path(__file__).resolve().parents[1].as_posix())
import math

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import ui

from src import bets as B
from src import dash_data as D
from src import db
from src import history as H

nok = B.nok
ui.setup("Bets")
st.title("My bets")
st.caption("Bets you placed yourself: a single bet on one match, or a combo on several. They are typed in by hand and kept only in the local database on this computer "
           "(never sent anywhere, never used by the model). Profit is only counted once the result is decided: a win returns stake × odds, a loss returns nothing. "
           "In a combo every match must win, and the odds are multiplied.")
try:
    matches, preds, _ = ui.load_frames()
except Exception:
    ui.empty_state("No database yet. Run `python -m src.import_history`, then reload."); st.stop()

OSLO = "Europe/Oslo"
with db.session() as con:
    raw_bets, raw_legs = B.load(con)
bets = B.add_model_view(B.settle(raw_bets, raw_legs, matches), preds)
sm = B.summary(bets)


def pick_label(k, r):
    return f"{r.home} win" if k == "H" else "Draw" if k == "D" else f"{r.away} win"


# ------------------------------------------------------------------------------------------ add a bet
def add_form() -> None:
    n = st.session_state.setdefault("bet_nonce", 0)                       # changing the nonce gives every widget a fresh key = an empty form after saving
    horizon = (pd.Timestamp.now(tz="UTC") + pd.Timedelta(days=28)).strftime("%Y-%m-%dT%H:%M:%SZ")                 # next four weeks, plus recent results (to log a bet afterwards)
    up = matches[(matches.status != "finished") & (matches.kickoff_utc.isna() | (matches.kickoff_utc <= horizon))].sort_values("kickoff_utc")
    cand = pd.concat([up, matches[matches.status == "finished"].sort_values("match_date", ascending=False).head(30)])
    lab = {r.match_id: f"{r.match_date}  {r.home} v {r.away}" + ("  (finished)" if r.status == "finished" else "  (awaiting result)" if r.status == "postponed" else "") for r in cand.itertuples()}
    chosen = st.multiselect("Matches in this bet", list(lab), format_func=lab.get, key=f"bet_matches_{n}", placeholder="Pick one match for a single bet, several for a combo",
                            help="Choose every match on your betting slip. With two or more it is a combo: all of them must win.")
    cur = D.current_predictions(matches, preds)
    oddsf = D.odds_latest()
    legs = []
    for mid in chosen:
        r = matches[matches.match_id == mid].iloc[0]
        st.markdown(f"**{r.home} v {r.away}**  <span class='muted'>{r.match_date}</span>", unsafe_allow_html=True)
        c1, c2 = st.columns([3, 1])
        pick = c1.radio("Your pick", ["H", "D", "A"], format_func=lambda k, r=r: pick_label(k, r), horizontal=True, key=f"leg_pick_{n}_{mid}")
        odds = c2.number_input("Odds", min_value=1.01, value=2.00, step=0.05, format="%.2f", key=f"leg_odds_{n}_{mid}", help="Decimal odds for this match on your slip, for example 2.35.")
        bits = []
        x = cur[cur.match_id == mid]
        if len(x):
            x = x.iloc[0]; bits.append("Model: " + " · ".join(f"{nm} {v}%" for nm, v in zip(("Home", "Draw", "Away"), H.round_percentages((x.p_home, x.p_draw, x.p_away)))))
        o = oddsf[oddsf.match_id == mid] if len(oddsf) else oddsf
        if len(o):
            o = o.iloc[0]; bits.append(f"Market average odds on file: {o.odds_h:.2f} / {o.odds_d:.2f} / {o.odds_a:.2f}")
        if bits:
            st.caption("  ·  ".join(bits))
        legs.append({"match_id": mid, "outcome": pick, "odds": float(odds)})
    c3, c4 = st.columns(2)
    stake = c3.number_input("Stake (NOK)", min_value=1.0, value=100.0, step=10.0, format="%.2f", key=f"bet_stake_{n}")
    if legs:
        comb = math.prod(l["odds"] for l in legs)
        c4.metric("Combo odds" if len(legs) > 1 else "Odds", f"{comb:.2f}", f"Pays {nok(stake * comb)} if it wins", delta_color="off", delta_arrow="off")
    c5, c6 = st.columns(2)
    book = c5.text_input("Bookmaker (optional)", key=f"bet_book_{n}"); note = c6.text_input("Note (optional)", key=f"bet_note_{n}")
    c7, c8 = st.columns(2)
    now = pd.Timestamp.now(tz=OSLO)
    day = c7.date_input("Placed on (Oslo time)", value=now.date(), key=f"bet_day_{n}")
    at = c8.time_input("Placed at", value=now.time().replace(second=0, microsecond=0), step=60, key=f"bet_time_{n}")
    if st.button("Save bet", type="primary", disabled=not legs, key=f"bet_save_{n}"):
        placed = pd.Timestamp(dt.datetime.combine(day, at)).tz_localize(OSLO)
        try:
            with db.session() as con:
                B.add_bet(con, legs=legs, stake=stake, placed_utc=placed, bookmaker=book, note=note)
            st.session_state["bet_nonce"] = n + 1
            st.session_state["bet_saved_msg"] = f"Saved: {nok(stake)} on {'a combo of ' + str(len(legs)) + ' matches' if len(legs) > 1 else lab[legs[0]['match_id']].strip()} at odds {math.prod(l['odds'] for l in legs):.2f}"
            st.rerun()
        except B.BetRejected as e:
            st.error(str(e))


if st.session_state.get("bet_saved_msg"):
    st.toast(st.session_state.pop("bet_saved_msg"), icon="✅")
with st.expander("➕ Add a bet", expanded=raw_bets.empty):
    add_form()

if raw_bets.empty:
    ui.empty_state("No bets yet. Add your first bet above and it will show up here."); ui.footer(); st.stop()

# --------------------------------------------------------------------------------------------- summary
c = st.columns(4)
c[0].metric("Profit", nok(sm["profit"], signed=True), help="Returned minus staked, decided bets only.")
c[1].metric("ROI", f"{sm['roi']:+.1%}" if sm["roi"] is not None else "–", help="Profit divided by the amount staked on decided bets.")
c[2].metric("Staked", nok(sm["staked"]), help="Total stake on decided bets (won or lost).")
c[3].metric("Returned", nok(sm["returned"]))
c = st.columns(4)
c[0].metric("Decided bets", f"{sm['settled']}", f"{sm['won']} won · {sm['lost']} lost", delta_color="off", delta_arrow="off")
c[1].metric("Hit rate", f"{sm['hit_rate']:.0%}" if sm["hit_rate"] is not None else "–")
c[2].metric("Average odds", f"{sm['avg_odds']:.2f}" if sm["avg_odds"] is not None else "–")
c[3].metric("Waiting for result", f"{sm['open']}", f"{nok(sm['open_stake'])} at risk" if sm["open"] else None, delta_color="off", delta_arrow="off")
if sm["void"]:
    st.caption(f"{sm['void']} void bet(s): stake refunded, not counted above.")

tab1, tab2, tab3 = st.tabs(["All bets", "Accounting", "Manage a bet"])

# --------------------------------------------------------------------------------------------- all bets
with tab1:
    f = st.radio("Show", ["All", "Open", "Won", "Lost", "Void"], horizontal=True, key="bet_filter")
    d = bets if f == "All" else bets[bets.status == f.lower()]
    d = d.sort_values(["match_date", "id"], ascending=False)
    ICON = {"won": "✅ Won", "lost": "❌ Lost", "void": "↩️ Void", "open": "⏳ Open"}
    res = [ICON[r.status] + (f" ({r.legs_done} won)" if r.n_legs > 1 and r.status == "open" else "") for r in d.itertuples()]
    show = pd.DataFrame({"Last match": d.match_date, "Bet": d.kind, "Your bet": d.bet_label, "Odds": d.odds, "Stake (NOK)": d.stake, "Result": res,
                         "Score": d.score_label, "Returned (NOK)": d.returned, "Profit (NOK)": d.profit, "Model chance": d.model_p, "Odds imply": d.implied_p, "Bookmaker": d.bookmaker, "Note": d.note})
    disp = show.copy()                                                     # text version for the screen: open bets show "–" instead of "None"
    for col, fmt in (("Returned (NOK)", "{:.2f}"), ("Profit (NOK)", "{:+.2f}"), ("Model chance", "{:.0%}"), ("Odds imply", "{:.0%}")):
        disp[col] = [fmt.format(v) if pd.notna(v) else "–" for v in show[col]]
    disp["Odds"] = show.Odds.map("{:.2f}".format); disp["Stake (NOK)"] = show["Stake (NOK)"].map("{:.2f}".format)
    disp["Bookmaker"] = show.Bookmaker.fillna(""); disp["Note"] = show.Note.fillna("")
    colour = lambda v: "color:#0A8A45;font-weight:700" if str(v).startswith("+") else "color:#C62828;font-weight:700" if str(v).startswith("-") else ""
    st.dataframe(disp.style.map(colour, subset=["Profit (NOK)"]), hide_index=True, width="stretch", column_config={
        "Your bet": st.column_config.Column(width="large", help="Your pick for each match. A combo lists every match; all of them must win."),
        "Odds": st.column_config.Column(help="For a combo: the leg odds multiplied together."),
        "Model chance": st.column_config.Column(help="The model's probability that your bet wins, at the time you placed it (– if it had made no prediction yet). For a combo: the chances of the matches multiplied."),
        "Odds imply": st.column_config.Column(help="1 ÷ odds: the chance the odds say the bet has (bookmaker margin included).")})
    st.download_button("Download all bets (CSV)", show.to_csv(index=False).encode("utf-8"), file_name="my_bets.csv", mime="text/csv")

# ------------------------------------------------------------------------------------------- accounting
with tab2:
    cum = B.cumulative(bets)
    if cum.empty:
        st.info("No bet is decided yet. The accounting appears once your matches have finished.")
    else:
        fig = go.Figure()
        fig.add_hline(y=0, line_color="rgba(128,128,128,.6)", line_dash="dot")
        fig.add_trace(go.Scatter(x=list(range(1, len(cum) + 1)), y=cum.cum_profit, mode="lines+markers", line=dict(color="#5B6677", width=2), marker=dict(size=8, color=[ui.HOME_C if p > 0 else "#C62828" for p in cum.profit]),
                                 customdata=cum[["match_label", "pick_label", "odds", "stake", "profit"]].values,
                                 hovertemplate="Bet %{x}: %{customdata[0]}<br>%{customdata[1]} @ %{customdata[2]:.2f}, stake %{customdata[3]:.0f} kr<br>This bet: %{customdata[4]:+.2f} kr<br>Total: %{y:+.2f} kr<extra></extra>"))
        fig.update_layout(title="Running profit (NOK), decided bets in date order", xaxis_title="Decided bet number", yaxis_title="NOK", height=340, margin=dict(l=10, r=10, t=50, b=10), showlegend=False)
        st.plotly_chart(fig, width="stretch")

        st.subheader("Accounting")
        tot = pd.DataFrame([{"Decided bets": sm["settled"], "Won": sm["won"], "Staked": sm["staked"], "Returned": sm["returned"], "Profit": sm["profit"], "ROI": sm["roi"]}])
        st.dataframe(tot, hide_index=True, width="stretch", column_config={"Staked": st.column_config.NumberColumn("Staked (NOK)", format="%.2f"), "Returned": st.column_config.NumberColumn("Returned (NOK)", format="%.2f"),
                                                                           "Profit": st.column_config.NumberColumn("Profit (NOK)", format="%+.2f"), "ROI": st.column_config.NumberColumn(format="percent")})
        cfg = {"staked": st.column_config.NumberColumn("Staked (NOK)", format="%.2f"), "returned": st.column_config.NumberColumn("Returned (NOK)", format="%.2f"),
               "profit": st.column_config.NumberColumn("Profit (NOK)", format="%+.2f"), "roi": st.column_config.NumberColumn("ROI", format="percent"), "bets": "Bets", "won": "Won"}
        st.markdown("**Singles and combos**"); st.dataframe(B.by_type(bets), hide_index=True, width="stretch", column_config=cfg)
        st.markdown("**By month** (the month the bet was decided)"); st.dataframe(B.by_month(bets), hide_index=True, width="stretch", column_config=cfg)
        bo = B.by_outcome(bets)
        if len(bo):
            st.markdown("**Single bets by what you picked**"); st.dataframe(bo, hide_index=True, width="stretch", column_config=cfg)
        if sm["expected_profit"] is not None:
            st.markdown("**Against the model's own expectation**")
            st.write(f"For the {sm['expected_n']} decided bet(s) where the model had made a prediction for every match before you placed the bet, it expected an average profit of **{nok(sm['expected_profit'], signed=True)}** "
                     f"(stake × (model chance × odds − 1)). You actually made **{nok(sm['profit'], signed=True)}** on all decided bets.")
            st.caption("Small numbers of bets say very little: one result can swing the total. For combos the model chance multiplies the matches' chances, which assumes they are independent. "
                       "The model is built to give honest probabilities, not to beat bookmaker odds, and bookmakers' margins (which grow with each extra match in a combo) are usually larger than any edge it has.")

# ---------------------------------------------------------------------------------------- manage a bet
with tab3:
    opts = bets.sort_values("id", ascending=False)
    labels = {int(r.id): f"#{r.id}  {r.match_date}  ·  {r.match_label}  ·  {r.pick_label} @ {r.odds:.2f}  ·  {nok(r.stake)}" for r in opts.itertuples()}
    bid = st.selectbox("Bet", list(labels), format_func=labels.get, key="manage_bet")
    t = bets[bets.id == bid].iloc[0]
    with st.form(f"edit_{bid}"):
        c1, c2 = st.columns(2)
        stake = c1.number_input("Stake (NOK)", min_value=1.0, value=float(t.stake), step=10.0, format="%.2f")
        void = c2.checkbox("Void the whole bet (cancelled: stake is refunded)", value=bool(t.void))
        edits = []
        for l in t.legs:
            st.markdown(f"**{l['home']} v {l['away']}**  <span class='muted'>{l['match_date']}</span>", unsafe_allow_html=True)
            a, b_, c_ = st.columns([3, 1, 2])
            o = a.radio("Pick", ["H", "D", "A"], index=["H", "D", "A"].index(l["outcome"]), format_func=lambda k, l=l: f"{l['home']} win" if k == "H" else "Draw" if k == "D" else f"{l['away']} win", horizontal=True, key=f"e_pick_{bid}_{l['id']}")
            od = b_.number_input("Odds", min_value=1.01, value=float(l["odds"]), step=0.05, format="%.2f", key=f"e_odds_{bid}_{l['id']}")
            lv = c_.checkbox("Void this match (e.g. abandoned)", value=l["void"], key=f"e_void_{bid}_{l['id']}", disabled=len(t.legs) == 1, help="A void match is dropped from a combo; the bet continues on the rest.")
            edits.append({"id": l["id"], "outcome": o, "odds": od, "void": lv})
        c3, c4 = st.columns(2)
        book = c3.text_input("Bookmaker", value="" if pd.isna(t.bookmaker) else t.bookmaker); note = c4.text_input("Note", value="" if pd.isna(t.note) else t.note)
        if st.form_submit_button("Save changes", type="primary"):
            try:
                with db.session() as con:
                    B.update_bet(con, int(bid), stake=stake, bookmaker=book, note=note, void=void, legs=edits)
                st.session_state["bet_saved_msg"] = "Saved changes"; st.rerun()
            except B.BetRejected as e:
                st.error(str(e))
    st.caption("To add or remove a match from a combo, delete the bet and add it again.")
    ok = st.checkbox("Yes, delete this bet for good", key=f"del_ok_{bid}")
    if st.button("Delete bet", disabled=not ok, key=f"del_{bid}"):
        with db.session() as con:
            B.delete_bet(con, int(bid))
        st.session_state["bet_saved_msg"] = "Deleted"; st.rerun()

ui.footer()
