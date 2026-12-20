"""Shared look and helpers for the dashboard pages."""
from __future__ import annotations

import html
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, ROOT.as_posix())

import pandas as pd
import streamlit as st

from src import config as C
from src import dash_data as D
from src import db, history as H, update_job

HOME_C, DRAW_C, AWAY_C = "#2F6FDE", "#6B7280", "#C2610C"          # white text on each has contrast >= 4.5:1
ICON = {"H": "●", "D": "◆", "A": "▲"}                               # shape + text, so colour is never the only cue
NAME = {"H": "Home win", "D": "Draw", "A": "Away win"}
OSLO_NOTE = "Times are Europe/Oslo."
FOOTER = "Predictions are estimates, not certainties."

# Simple colour markers (a dot, not a crest) for the clubs in the current database. Unknown clubs get a grey dot.
TEAM_COLOURS = {"Arsenal": "#DB0007", "Aston Villa": "#7A003C", "Bournemouth": "#C8102E", "Brentford": "#E30613", "Brighton": "#0057B8", "Chelsea": "#034694", "Coventry": "#59B7E6",
                "Crystal Palace": "#1B458F", "Everton": "#003399", "Fulham": "#111111", "Hull": "#F5A12D", "Ipswich": "#3A64A3", "Leeds": "#E6C200", "Liverpool": "#C8102E",
                "Man City": "#6CABDD", "Man United": "#DA291C", "Newcastle": "#241F20", "Nott'm Forest": "#DD0000", "Sunderland": "#EB172B", "Tottenham": "#132257"}

CSS = """
<style>
.block-container{padding-top:2.2rem;max-width:1100px}
.card{border:1px solid rgba(128,128,128,.35);border-radius:12px;padding:.85rem 1rem;margin:.35rem 0 .2rem 0;background:rgba(128,128,128,.07)}
.card.next{border:2px solid #2F6FDE}
.row{display:flex;justify-content:space-between;align-items:center;gap:.5rem;flex-wrap:wrap}
.teams{font-weight:650;font-size:1.05rem}
.dot{display:inline-block;width:.7rem;height:.7rem;border-radius:50%;margin-right:.35rem;vertical-align:baseline;border:1px solid rgba(128,128,128,.5)}
.badge{display:inline-block;font-size:.75rem;padding:.1rem .5rem;border-radius:999px;border:1px solid rgba(128,128,128,.55);white-space:nowrap}
.badge.lineup{border-color:#2E7D32;color:#2E7D32;font-weight:600}.badge.next{background:#2F6FDE;color:#fff;border-color:#2F6FDE}
.bar{display:flex;height:1.7rem;border-radius:7px;overflow:hidden;margin:.55rem 0 .3rem 0;font-size:.82rem;font-weight:650;color:#fff}
.bar div{display:flex;align-items:center;justify-content:center;white-space:nowrap;overflow:hidden}
.legend{font-size:.85rem;display:flex;gap:.9rem;flex-wrap:wrap}
.muted{opacity:.72;font-size:.85rem}.small{font-size:.85rem}
.chip{display:inline-block;min-width:1.5rem;text-align:center;border-radius:5px;padding:0 .3rem;font-weight:700;color:#fff;margin-right:.2rem}
.W{background:#2E7D32}.D{background:#6B7280}.L{background:#B3261E}
.cmp{display:grid;grid-template-columns:1fr 2fr 1fr;gap:.2rem .6rem;align-items:center;font-size:.92rem;padding:.25rem 0;border-bottom:1px solid rgba(128,128,128,.2)}
.cmp .l{text-align:right;font-variant-numeric:tabular-nums}.cmp .r{text-align:left;font-variant-numeric:tabular-nums}.cmp .c{text-align:center;opacity:.8;font-size:.82rem}
.cmp .win{font-weight:700}
@media(max-width:640px){.block-container{padding:1.2rem .7rem}.teams{font-size:1rem}.cmp{grid-template-columns:1fr 1fr 1fr;font-size:.85rem}}
</style>
"""


def setup(title: str) -> None:
    st.set_page_config(page_title=f"{title} · PL Predictor", page_icon="⚽", layout="centered", initial_sidebar_state="auto")
    st.markdown(CSS, unsafe_allow_html=True)
    sidebar()


def footer() -> None:
    st.divider()
    st.caption(f"{FOOTER} {OSLO_NOTE}")


def esc(x) -> str:
    return html.escape(str(x))


def team_html(team: str) -> str:
    return f'<span class="dot" style="background:{TEAM_COLOURS.get(team, "#9AA0A6")}"></span>{esc(team)}'


def prob_bar(p_home: float, p_draw: float, p_away: float, home: str, away: str) -> str:
    """Three-part bar with whole-number percentages that add up to 100, plus a text legend (never colour alone)."""
    h, d, a = H.round_percentages((p_home, p_draw, p_away))
    seg = lambda v, c, t: f'<div style="width:{v}%;background:{c}" title="{esc(t)} {v}%">{f"{v}%" if v >= 9 else ""}</div>' if v > 0 else ""
    bar = f'<div class="bar" role="img" aria-label="{esc(home)} win {h}%, draw {d}%, {esc(away)} win {a}%">{seg(h, HOME_C, home + " win")}{seg(d, DRAW_C, "Draw")}{seg(a, AWAY_C, away + " win")}</div>'
    leg = (f'<div class="legend"><span><span style="color:{HOME_C}">{ICON["H"]}</span> {esc(home)} win <b>{h}%</b></span><span><span style="color:{DRAW_C}">{ICON["D"]}</span> Draw <b>{d}%</b></span>'
           f'<span><span style="color:{AWAY_C}">{ICON["A"]}</span> {esc(away)} win <b>{a}%</b></span></div>')
    return bar + leg


def top_text(p_home, p_draw, p_away, home, away) -> tuple[str, str]:
    t = H.top_outcome(p_home, p_draw, p_away)
    return (f"{home} win" if t == "H" else "Draw" if t == "D" else f"{away} win"), t


def label_badge(top_prob: float) -> str:
    lab = H.label_for(top_prob)
    ic = {"Clear favourite": "★", "Leaning": "↗", "Too close to call": "≈"}[lab]
    return f'<span class="badge" title="Based on the most likely result: clear favourite {C.LABEL_CLEAR:.0%}+, leaning {C.LABEL_LEANING:.0%}-{C.LABEL_CLEAR:.0%}, otherwise too close to call">{ic} {lab}</span>'


def mode_badge(mode: str) -> str:
    return '<span class="badge lineup">✔ Lineups confirmed</span>' if mode == "lineup" else '<span class="badge" title="Made before the lineups were known">Early</span>'


def fmt_change(ch: dict | None) -> str | None:
    if not ch:
        return None
    if all(v == 0 for v in ch.values()):
        return None                                                    # nothing changed: say nothing
    arrow = lambda v: "▲" if v > 0 else "▼" if v < 0 else "–"
    return f"Since the early prediction: Home {arrow(ch['home'])}{ch['home']:+d} · Draw {arrow(ch['draw'])}{ch['draw']:+d} · Away {arrow(ch['away'])}{ch['away']:+d} percentage points"


def open_match(match_id: str) -> None:
    st.session_state["match_id"] = match_id
    st.query_params["match"] = match_id
    st.switch_page("pages/1_Match_details.py")


# ------------------------------------------------------------------------------------- sidebar
def _ago(age_h: float | None) -> str:
    if age_h is None:
        return "never recorded"
    if age_h < 1 / 60 * 2:
        return "just now"
    if age_h < 1:
        return f"{int(age_h * 60)} min ago"
    if age_h < 48:
        return f"{age_h:.0f} h ago"
    return f"{age_h / 24:.0f} days ago"


def sidebar() -> None:
    sb = st.sidebar
    sb.markdown("### Last updated")
    try:
        fr = D.freshness()
    except Exception as e:                                               # no database yet
        fr = []
        sb.info("No database yet. Run `python -m src.import_history`.")
    for f in fr:
        when = H.fmt_oslo(f["ts"], "%a %d %b %H:%M") if f["ts"] else "—"
        icon = "⚠️" if f["stale"] else "✅"
        sb.markdown(f"{icon} **{f['name']}**  \n<span class='small'>{when} ({_ago(f['age_h'])})</span>" + ("  \n<span class='small'>Stale: consider updating.</span>" if f["stale"] and f["ts"] else "")
                    + ("  \n<span class='small'>None fetched yet (lineups appear about an hour before kickoff).</span>" if f["key"] == "lineups" and not f["ts"] else ""), unsafe_allow_html=True)
    sb.divider()
    _update_panel(sb)
    sb.caption(FOOTER)


def _update_panel(sb) -> None:
    @st.fragment(run_every=2 if update_job.running() else None)
    def panel():
        busy = update_job.running(); s = update_job.status()
        if busy:
            sb.progress(min(s.get("step", 0) / max(s.get("total", 1), 1), 1.0), text=f"{s.get('message', 'Working')} ({s.get('step', 0)}/{s.get('total', 0)})")
        elif s.get("state") == "done" and st.session_state.get("_shown_done") != s.get("finished"):
            st.session_state["_shown_done"] = s.get("finished"); st.cache_data.clear(); st.rerun()
        if sb.button("Update now", disabled=busy, width="stretch", help="Fetches new results and team news, then re-runs the predictions for the next round. Never retrains the model."):
            if update_job.start_background():
                st.rerun()
            else:
                sb.warning("An update is already running.")
        if not busy and s.get("state") == "failed":
            sb.error(s.get("error") or "The last update failed.")
            sb.caption("Showing the last good data.")
        elif not busy and s.get("state") == "done":
            sb.caption(f"Last update finished {H.fmt_oslo(s['finished'], '%a %d %b %H:%M')} (Oslo).")
    panel()


def empty_state(text: str = "No predictions yet. Click **Update now** in the sidebar.") -> None:
    st.info(text)


@st.cache_data(ttl=30, show_spinner=False)
def load_frames():
    return D.frames()


# ---------------------------------------------------------------------------- shared by Results / Performance / Teams
def pick_source(matches: pd.DataFrame, preds: pd.DataFrame, key: str = "source"):
    """Live and backtest are never mixed: the user picks ONE, and everything on the page uses it. Returns (source, scored, official)."""
    live = H.score(H.official_predictions(preds, matches, "live"), matches)
    bt = H.score(H.official_predictions(preds, matches, "backtest"), matches)
    choice = st.radio("Predictions to show", [f"Live ({len(live)} finished matches)", f"Backtest ({len(bt)} matches)"], index=0 if len(live) else 1, horizontal=True, key=key,
                      help="Live = made before kickoff while the app was running. Backtest = made afterwards by a model that only saw earlier matches. They are never added together.")
    if choice.startswith("Live"):
        src, sc = "live", live
        if len(live) == 0:
            st.info("No live match has finished yet. Live predictions appear here once matches that were predicted before kickoff have a result. Switch to Backtest to see how the model would have done.")
    else:
        src, sc = "backtest", bt
        st.warning("**Backtest**: predictions made after the fact by a model trained only on earlier matches. This is not a live track record.")
    return src, sc


def pct(x, nd=0) -> str:
    return "–" if x is None or pd.isna(x) else f"{x * 100:.{nd}f}%"


TIP_LL = "Log loss rewards honest probabilities. It is low when you gave the real result a high chance and high when you were confidently wrong. Lower is better; always saying 33/33/33 scores about 1.10."
TIP_HIT = "A hit means the outcome with the highest probability actually happened."


def metric_row(m: dict, label: str = "") -> None:
    c1, c2, c3 = st.columns(3)
    c1.metric(f"Hit rate{label}", pct(m["hit_rate"], 1), help=TIP_HIT)
    c2.metric(f"Log loss{label}", "–" if m["log_loss"] is None else f"{m['log_loss']:.3f}", help=TIP_LL)
    c3.metric("Matches (n)", m["n"])
