"""Interactive app for the Group CA Value-Momentum Factor Portfolio."""
from base64 import b64encode
from datetime import date
from html import escape
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from fm_core import backtest, growth, perf_stats, rolling_greeks, top_drawdowns, trailing_returns

st.set_page_config(page_title="VMFP | Group CA", page_icon="📈", layout="wide",
                   initial_sidebar_state="collapsed")
BG, PANEL, TEXT = "#070E22", "#151E33", "#F3F6FB"
BLUE, VIOLET, AQUA = "#58C3F2", "#8492FF", "#4BD6CF"
MUTED, LINE, GOOD, BAD = "#9AA8C0", "#29344C", "#3DDBA0", "#FF6B7A"
BENCH = "#C3CCDB"   # benchmark: neutral colour so it is easy to tell apart from the fund
TICKERS = ["VWCE.DE", "IS3S.DE", "IS3R.DE"]
TEAM_PHOTO_DIR = Path(__file__).resolve().parent / "assets" / "team"
HOLDINGS = {
    "VWCE.DE": "Global equity core · Vanguard FTSE All-World",
    "IS3S.DE": "Value factor · iShares MSCI World Value Factor",
    "IS3R.DE": "Momentum factor · iShares MSCI World Momentum Factor",
}
CORE_PROXY, BENCHMARK, RF_SERIES = "VWRL.AS", "VWCE.DE", "M.U2.EUR.RT.MM.EURIBOR3MD_.HSTA"
PERIODS = 12
# fund rule as stated in the prospectus (defaults of every control)
DEFAULTS = {"main_core_pct": 70, "main_value_share": 50, "main_rebalance": "Annual (December)",
            "main_cost_bps": 50, "main_start_date": date(2015, 1, 1), "main_end_date": date(2026, 11, 1)}
TER = {"VWCE.DE": 0.0014, "IS3S.DE": 0.0025, "IS3R.DE": 0.0025}   # ongoing charges, prospectus Table 2

def reset_to_fund():
    for key, value in DEFAULTS.items():
        st.session_state[key] = value

REBALANCE_MONTHS = {
    "Annual (December)": (12,), "Semi-annual": (6, 12),
    "Quarterly": (3, 6, 9, 12), "Monthly": tuple(range(1, 13)),
}

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html,body,[class*="css"],.stApp {{font-family:'Inter',sans-serif;font-feature-settings:'tnum' 1,'lnum' 1;color:{TEXT};}}
.stApp {{background:radial-gradient(900px 500px at 8% -10%,rgba(88,195,242,.16),transparent 58%),radial-gradient(850px 460px at 100% 0%,rgba(132,146,255,.13),transparent 55%),{BG};}}
#MainMenu,footer {{visibility:hidden;}}
header[data-testid="stHeader"] {{visibility:visible !important;height:3rem;background:transparent !important;}}
div[data-testid="stSidebarCollapsedControl"] button,div[data-testid="stSidebarCollapseButton"] button {{display:grid !important;place-items:center;visibility:visible !important;opacity:1 !important;width:44px !important;height:44px !important;margin:.4rem !important;border:1px solid #3B4D6B !important;border-radius:13px !important;background:linear-gradient(145deg,#1d3153,#111d34) !important;color:{TEXT} !important;box-shadow:0 8px 22px rgba(0,0,0,.3),0 0 18px rgba(88,195,242,.12) !important;}}
div[data-testid="stSidebarCollapsedControl"] button svg {{display:none !important;}}
div[data-testid="stSidebarCollapsedControl"] button::after {{content:"⚙";font-size:18px;color:{BLUE};}}
button[data-testid="stExpandSidebarButton"] {{position:fixed !important;left:.35rem !important;top:.35rem !important;z-index:10001 !important;}}
button[data-testid="stExpandSidebarButton"] {{display:flex !important;align-items:center !important;justify-content:center !important;visibility:visible !important;opacity:1 !important;width:118px !important;min-width:118px !important;height:42px !important;padding:0 !important;text-align:center !important;line-height:1 !important;border:1px solid #3B4D6B !important;border-radius:13px !important;background:linear-gradient(145deg,#1d3153,#111d34) !important;color:{TEXT} !important;box-shadow:0 8px 22px rgba(0,0,0,.3),0 0 18px rgba(88,195,242,.12) !important;}}
button[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"] {{display:none !important;}}
button[data-testid="stExpandSidebarButton"]::after {{content:"Personalize";display:block;margin:auto;font-family:Inter,sans-serif;font-size:.82rem;font-weight:700;letter-spacing:.015em;line-height:1;text-align:center;color:#a7dfff;}}
div[data-testid="stPlotlyChart"] .modebar-btn[data-title="Download plot as a PNG"] {{display:none !important;}}
.block-container {{padding-top:3.9rem;padding-bottom:4rem;max-width:1380px;}}
section[data-testid="stSidebar"] {{background:linear-gradient(160deg,#10182D,#0c1428);border-right:1px solid {LINE};box-shadow:18px 0 45px rgba(0,0,0,.3);}}
section[data-testid="stSidebar"] * {{color:#E8EEF3 !important;}}
section[data-testid="stSidebar"] h2,section[data-testid="stSidebar"] h3 {{color:#fff !important;font-weight:700;}}
.hero {{padding:1.4rem 1.65rem 1.25rem;margin-bottom:1.1rem;border:1px solid #293b58;border-radius:20px;background:linear-gradient(125deg,rgba(23,39,67,.98),rgba(17,27,51,.96) 58%,rgba(26,39,66,.94));box-shadow:0 22px 55px rgba(0,0,0,.28),inset 0 1px 0 rgba(255,255,255,.035);}}
.hero h1 {{font-size:clamp(2rem,4vw,3rem);font-weight:800;letter-spacing:-.045em;line-height:1.05;margin:0 0 .45rem;background:linear-gradient(92deg,#fff 0%,#a7dfff 55%,{BLUE} 100%);-webkit-background-clip:text;-webkit-text-fill-color:transparent;}}
.hero p {{color:{MUTED};font-size:.94rem;max-width:80ch;line-height:1.55;margin:0;}}
.hero p b {{color:{TEXT};}}
.hero-kicker {{color:{BLUE};font-size:.72rem;font-weight:700;letter-spacing:.1em;text-transform:uppercase;margin-bottom:.5rem;}}
.block-container div[data-testid="stVerticalBlockBorderWrapper"] {{border-color:#33425f !important;border-radius:17px !important;background:linear-gradient(145deg,rgba(21,32,55,.98),rgba(13,23,42,.99)) !important;box-shadow:0 16px 38px rgba(0,0,0,.22) !important;}}
div[data-testid="stAppViewContainer"] label,div[data-testid="stAppViewContainer"] label *,div[data-testid="stAppViewContainer"] [data-testid="stWidgetLabel"],div[data-testid="stAppViewContainer"] [data-testid="stWidgetLabel"] * {{color:#DCE7F8 !important;opacity:1 !important;font-weight:600 !important;}}
.chips {{display:flex;gap:.5rem;flex-wrap:wrap;margin-top:.85rem;}}
.chip {{border:1px solid #33425f;background:rgba(18,29,53,.78);border-radius:999px;padding:.34rem .82rem;font-size:.8rem;color:{MUTED};}}
.chip b {{color:{TEXT};font-weight:600;}}
.team-heading {{display:flex;align-items:center;gap:12px;margin:1.1rem 0 .65rem;color:#dce7f8;font-size:.92rem;font-weight:700;letter-spacing:.02em;}}
.team-heading:after {{content:'';height:1px;flex:1;background:linear-gradient(90deg,{LINE},transparent);}}
.team-grid {{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin-bottom:1.35rem;}}
.team-card {{display:flex;align-items:center;gap:12px;min-height:76px;padding:11px 14px;border:1px solid {LINE};border-radius:14px;background:linear-gradient(145deg,rgba(23,34,59,.96),rgba(17,27,49,.96));box-shadow:0 10px 24px rgba(0,0,0,.18),inset 0 1px 0 rgba(255,255,255,.025);transition:transform .24s,border-color .24s,box-shadow .24s;}}
.team-card:hover {{border-color:#4c7298;box-shadow:0 16px 32px rgba(0,0,0,.28),0 0 22px rgba(88,195,242,.08);}}
.portrait {{display:flex;flex:0 0 46px;height:46px;align-items:center;justify-content:center;border-radius:50%;color:#9ce0ff;font-weight:800;font-size:18px;background:radial-gradient(circle at 35% 25%,#354e76,#1d2b49 70%);border:1px solid #476184;box-shadow:0 0 18px rgba(88,195,242,.12);overflow:hidden;}}
.portrait-photo {{display:block;width:46px;height:46px;object-fit:cover;object-position:center 34%;border-radius:50%;border:1px solid #476184;box-shadow:0 0 18px rgba(88,195,242,.12);}}
.person-name {{color:{TEXT};font-weight:700;font-size:.91rem;line-height:1.25;}}
.person-role {{color:{MUTED};font-size:.62rem;letter-spacing:.075em;text-transform:uppercase;line-height:1.4;margin-top:4px;}}
.kpi {{background:linear-gradient(150deg,rgba(25,41,70,.97),rgba(17,27,49,.98));border:1px solid {LINE};border-radius:15px;padding:1rem 1.15rem;height:100%;box-shadow:0 13px 28px rgba(0,0,0,.2),inset 0 1px 0 rgba(255,255,255,.025);transition:border-color .22s,transform .22s,box-shadow .22s;}}
.kpi:hover {{border-color:{BLUE};box-shadow:0 18px 34px rgba(0,0,0,.28),0 0 20px rgba(88,195,242,.08);}}
.kpi .label {{color:{MUTED};font-size:.77rem;font-weight:600;letter-spacing:.04em;text-transform:uppercase;}}
.kpi .value {{font-size:1.65rem;font-weight:800;letter-spacing:-.025em;margin-top:.18rem;color:{TEXT};}}
.kpi .detail {{font-size:.74rem;margin-top:.25rem;color:{MUTED};}}
.kpi .detail .up {{color:{GOOD};font-weight:700;}} .kpi .detail .down {{color:{BAD};font-weight:700;}}
.scenario {{margin:.2rem 0 .8rem;padding:.65rem .9rem;border:1px solid #6b5a2e;border-radius:12px;background:rgba(255,198,109,.08);color:#FFDCA0;font-size:.84rem;}}
.facts-grid {{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:.2rem 0 1rem;}}
.fact {{padding:.75rem .9rem;border:1px solid {LINE};border-radius:12px;background:rgba(21,30,51,.9);}}
.fact .k {{color:{MUTED};font-size:.7rem;letter-spacing:.05em;text-transform:uppercase;}}
.fact .v {{color:{TEXT};font-size:.95rem;font-weight:700;margin-top:.2rem;}}
@media(max-width:720px) {{.facts-grid {{grid-template-columns:repeat(2,minmax(0,1fr));}}}}
.panel {{background:linear-gradient(145deg,rgba(21,30,51,.97),rgba(15,24,44,.99));border:1px solid {LINE};border-radius:16px;padding:1.05rem 1.2rem .9rem;box-shadow:0 15px 34px rgba(0,0,0,.2),inset 0 1px 0 rgba(255,255,255,.025);}}
.panel {{margin-bottom:.75rem;}}
.panel h3 {{font-size:1.05rem;font-weight:700;margin:0 0 .15rem;color:{TEXT};}}
.sub,.note {{color:{MUTED};font-size:.84rem;line-height:1.65;}}
.measure-table {{width:100%;border-collapse:separate;border-spacing:0;overflow:visible;border:1px solid {LINE};border-radius:14px;background:linear-gradient(145deg,rgba(21,30,51,.97),rgba(15,24,44,.99));box-shadow:0 14px 32px rgba(0,0,0,.2);font-size:.88rem;}}
.measure-table th,.measure-table td {{padding:.82rem 1rem;text-align:right;border-bottom:1px solid rgba(41,52,76,.72);font-variant-numeric:tabular-nums;}}
.measure-table th:first-child,.measure-table td:first-child {{text-align:left;color:#DCE7F8;font-weight:600;}}
.measure-table thead th {{background:#1b2944;color:{MUTED};font-size:.76rem;letter-spacing:.045em;text-transform:uppercase;}}
.measure-table tbody tr:last-child td {{border-bottom:0;}}
.measure-table .col-net {{color:{AQUA};font-weight:700;}}
.measure-table .col-gross {{color:{MUTED};font-weight:700;}}
.measure-table .col-bench {{color:{BENCH};font-weight:700;}}
.allocation-layout {{display:grid;grid-template-columns:minmax(230px,.9fr) minmax(260px,1.1fr);align-items:center;gap:22px;}}
.allocation-list {{display:grid;gap:15px;}}
.allocation-row {{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:12px;padding:.45rem 0;border-bottom:1px solid rgba(41,52,76,.72);}}
.allocation-row:last-child {{border-bottom:0;}}
.allocation-name {{display:flex;align-items:center;gap:10px;color:{TEXT};font-size:.9rem;font-weight:600;}}
.allocation-dot {{width:10px;height:10px;flex:none;border-radius:50%;box-shadow:0 0 12px currentColor;}}
.allocation-symbol {{margin-left:5px;color:{MUTED};font-size:.78rem;font-weight:500;}}
.allocation-desc {{margin:4px 0 0 20px;color:{MUTED};font-size:.75rem;}}
.allocation-value {{color:{TEXT};font-size:1rem;font-weight:700;font-variant-numeric:tabular-nums;}}
.tip {{position:relative;display:inline-block;border:0;cursor:help;}}
.tip::after {{content:attr(data-tip);position:absolute;z-index:9999;left:0;bottom:calc(100% + 9px);width:max-content;max-width:min(300px,75vw);padding:.62rem .75rem;border:1px solid #3b4e6d;border-radius:9px;background:#0d172b;color:#eaf2ff;font-size:.76rem;font-weight:500;line-height:1.45;letter-spacing:0;text-transform:none;text-align:left;white-space:normal;box-shadow:0 12px 30px rgba(0,0,0,.4);opacity:0;visibility:hidden;transform:translateY(3px);pointer-events:none;transition:opacity .08s ease,transform .08s ease,visibility .08s;}}
.tip:hover::after,.tip:focus-visible::after {{opacity:1;visibility:visible;transform:translateY(0);}}
.measure-table .tip {{border-bottom:0;}}
.measure-table td .tip,.measure-table th .tip {{display:block;width:100%;}}
.measure-table td:not(:first-child) .tip {{text-align:right;}}
.allocation-row .tip {{border-bottom:0;}}
.method-grid {{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;}}
.method-card {{height:100%;padding:1.1rem 1.2rem;border:1px solid {LINE};border-radius:15px;background:linear-gradient(145deg,rgba(23,34,57,.95),rgba(15,24,44,.98));box-shadow:0 12px 26px rgba(0,0,0,.16);}}
.method-card h4 {{margin:0 0 .55rem;color:{TEXT};font-size:.98rem;font-weight:700;}}
.method-card p,.method-card li {{color:#C1CCDF;font-size:.86rem;line-height:1.68;}}
.method-card p {{margin:.25rem 0 .55rem;}}
.method-card ul {{margin:.3rem 0 0;padding-left:1.15rem;}}
.method-kicker {{margin-bottom:.35rem;color:{BLUE};font-size:.7rem;font-weight:700;letter-spacing:.1em;text-transform:uppercase;}}
.drift-wrap {{margin:1rem 0 1.25rem;padding:1rem 1.15rem;border:1px solid {LINE};border-radius:15px;background:linear-gradient(145deg,rgba(21,30,51,.97),rgba(15,24,44,.99));box-shadow:0 14px 30px rgba(0,0,0,.18);}}
.drift-head {{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;margin-bottom:.75rem;}}
.drift-title {{color:{TEXT};font-weight:700;}}
.drift-note {{color:{MUTED};font-size:.76rem;}}
.drift-grid {{display:grid;grid-template-columns:1.35fr 1fr 1fr 1fr;gap:.45rem .8rem;align-items:center;font-size:.8rem;}}
.drift-grid .head {{color:{MUTED};font-size:.68rem;letter-spacing:.05em;text-transform:uppercase;}}
.drift-grid .asset {{font-weight:600;}}
.drift-grid .num {{font-variant-numeric:tabular-nums;text-align:right;}}
.drift-status {{margin-top:4px;font-size:.68rem;font-weight:600;}}
.drift-good {{color:{GOOD};}} .drift-warn {{color:#FFC66D;}} .drift-alert {{color:{BAD};}}
div[data-baseweb="select"] > div {{background:#121d33 !important;border-color:#3b4d6b !important;color:{TEXT} !important;}}
div[data-baseweb="select"] input,div[data-baseweb="select"] [data-testid="stMarkdownContainer"] {{color:{TEXT} !important;}}
div[data-baseweb="popover"] {{background:#121d33 !important;color:{TEXT} !important;}}
div[data-baseweb="popover"] ul,div[data-baseweb="popover"] li {{background:#121d33 !important;color:{TEXT} !important;}}
div[data-testid="stDateInput"] input {{background:#121d33 !important;color:{TEXT} !important;border:1px solid #3b4d6b !important;border-radius:9px !important;}}
div[data-testid="stDateInput"] button {{background:#172542 !important;color:{TEXT} !important;border:1px solid #3b4d6b !important;}}
div[role="dialog"] {{background:#121d33 !important;color:{TEXT} !important;}}
div[role="dialog"] button {{color:{TEXT} !important;}}
div[data-testid="stPlotlyChart"] {{background:rgba(21,30,51,.65);border:1px solid {LINE};border-radius:15px;padding:8px;box-shadow:0 12px 28px rgba(0,0,0,.14);}}
div[data-testid="stMetric"] {{background:linear-gradient(150deg,rgba(25,41,70,.97),rgba(17,27,49,.98));border:1px solid {LINE};border-radius:14px;padding:16px;box-shadow:0 10px 25px rgba(0,0,0,.18);}}
div[data-testid="stMetricLabel"] p {{color:{MUTED} !important;font-size:.74rem !important;text-transform:uppercase;letter-spacing:.04em;}}
div[data-testid="stMetricValue"] {{color:{TEXT} !important;font-weight:800;}}
button[data-baseweb="tab"] {{font-weight:600;}}
button[data-baseweb="tab"] p {{color:{MUTED} !important;font-size:.95rem !important;}}
button[data-baseweb="tab"]:hover p {{color:{TEXT} !important;}}
button[data-baseweb="tab"][aria-selected="true"] p {{color:{TEXT} !important;}}
div[data-baseweb="tab-list"] {{margin-top:1rem;gap:.4rem;}}
div[data-testid="stSidebar"] .stButton button {{background:#172542;border:1px solid {LINE};border-radius:10px;font-weight:600;box-shadow:0 5px 14px rgba(0,0,0,.18);}}
div[data-testid="stSidebar"] .stButton button:hover {{border-color:{BLUE};}}
div[data-testid="stAppViewContainer"] button[kind="secondary"],div[data-testid="stAppViewContainer"] button[kind="primary"],div[data-testid="stFormSubmitButton"] button {{background:#172542 !important;color:{TEXT} !important;border:1px solid #3B4D6B !important;border-radius:10px !important;box-shadow:0 6px 16px rgba(0,0,0,.2) !important;}}
div[data-testid="stAppViewContainer"] button[kind="secondary"]:hover,div[data-testid="stAppViewContainer"] button[kind="primary"]:hover {{background:#203453 !important;border-color:{BLUE} !important;color:#fff !important;}}
div[data-testid="stAppViewContainer"] button[kind="secondary"] p,div[data-testid="stAppViewContainer"] button[kind="primary"] p {{color:inherit !important;}}
@media(max-width:720px) {{.allocation-layout {{grid-template-columns:1fr;gap:0;}}.measure-table th,.measure-table td {{padding:.68rem .55rem;font-size:.78rem;}}.method-grid {{grid-template-columns:1fr;}}.drift-grid {{grid-template-columns:1.15fr .9fr .9fr .9fr;gap:.4rem;font-size:.72rem;}}}}
@media (max-width:760px) {{.team-grid {{grid-template-columns:repeat(2,minmax(0,1fr));}}.team-card {{gap:9px;padding:10px;}}.portrait {{flex-basis:40px;height:40px;font-size:16px;}}.person-role {{font-size:.55rem;}}.hero {{padding:1.15rem;}}}}
@media (max-width:470px) {{.team-grid {{grid-template-columns:1fr;}}}}
@media (prefers-reduced-motion:reduce) {{*,*::before,*::after {{scroll-behavior:auto !important;animation-duration:.01ms !important;transition-duration:.01ms !important;}}}}
/* --- Variant A: polish (same structure) --- */
.hero {{padding:1.15rem 1.4rem 1.1rem;box-shadow:none;}}
.hero h1 {{font-size:clamp(1.7rem,3vw,2.35rem);}}
.team-grid {{grid-template-columns:repeat(6,minmax(0,1fr));gap:8px;margin-bottom:1rem;}}
.team-card {{flex-direction:column;text-align:center;min-height:0;padding:10px 6px;gap:6px;box-shadow:none;}}
.team-card .person-role {{font-size:.56rem;letter-spacing:.04em;}}
.kpi,.panel,.measure-table,.method-card,.drift-wrap,div[data-testid="stPlotlyChart"],.team-card {{box-shadow:none !important;}}
div[data-baseweb="tab-list"] {{background:#0f1830;border:1px solid {LINE};border-radius:12px;padding:4px;gap:4px;width:max-content;max-width:100%;}}
button[data-baseweb="tab"] {{border-radius:9px;padding:.35rem .95rem !important;height:auto;}}
button[data-baseweb="tab"][aria-selected="true"] {{background:#1d3153;}}
div[data-baseweb="tab-highlight"],div[data-baseweb="tab-border"] {{display:none;}}
.block-container h3 {{font-size:1.05rem !important;font-weight:700;margin:1.4rem 0 .6rem;padding-left:.6rem;border-left:3px solid {BLUE};}}
.kpi .value {{font-size:1.5rem;}}
@media(max-width:760px) {{.team-grid {{grid-template-columns:repeat(3,minmax(0,1fr));}}}}

</style>
""", unsafe_allow_html=True)

@st.cache_data(ttl=6 * 60 * 60, show_spinner="Loading adjusted monthly data…")
def load_data(start: date, end: date):
    """Fetch EUR ETF prices from Yahoo and monthly Euribor from the ECB."""
    tickers = list(dict.fromkeys(TICKERS + [CORE_PROXY]))
    # daily prices resampled to month-end (Yahoo's 1mo bars contain stale month-end values)
    raw = yf.download(tickers, start=start.isoformat(), end=end.isoformat(),
                      interval="1d", auto_adjust=True, progress=False, threads=False)
    if raw.empty:
        raise ValueError("Yahoo Finance returned no prices for the selected period.")
    close = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw[["Close"]]
    if isinstance(close, pd.Series):
        close = close.to_frame()
    close.columns = [col[0] if isinstance(col, tuple) else col for col in close.columns]
    close.index = pd.DatetimeIndex(close.index).tz_localize(None)
    close = close.sort_index().resample("ME").last()
    if CORE_PROXY not in close:
        raise ValueError("Yahoo Finance did not return the VWRL history proxy.")
    # before VWCE lists (Jul 2019), use VWRL prices rescaled to VWCE's level at its first month-end,
    # so the join month does not create an artificial return
    t0 = close["VWCE.DE"].first_valid_index()
    scale = close.loc[t0, "VWCE.DE"] / close.loc[t0, CORE_PROXY]
    close["VWCE.DE"] = close["VWCE.DE"].combine_first(close[CORE_PROXY] * scale)
    close = close.loc[(close.index >= pd.Timestamp(start)) & (close.index < pd.Timestamp(end))]
    returns = close[list(dict.fromkeys(TICKERS + [BENCHMARK]))].pct_change().dropna(how="all")
    url = (f"https://data-api.ecb.europa.eu/service/data/FM/{RF_SERIES}"
           f"?startPeriod={start:%Y-%m}&format=csvdata")
    rf_table = pd.read_csv(url)
    rf_index = pd.PeriodIndex(rf_table["TIME_PERIOD"], freq="M").to_timestamp("M")
    rf = pd.Series(pd.to_numeric(rf_table["OBS_VALUE"], errors="coerce").to_numpy(),
                   index=rf_index, name="r_f").div(1200)
    returns = returns.join(rf.reindex(returns.index, method="ffill").rename("r_f")).dropna()
    returns.attrs["rf_last_observation"] = rf.last_valid_index()
    if returns.empty:
        raise ValueError("No complete monthly observations remain after cleaning.")
    return returns

def plot_layout(fig, height=380, legend=True):
    fig.update_layout(
        height=height, margin=dict(l=12, r=18, t=22, b=14),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", color=TEXT, size=12), showlegend=legend,
        hovermode="x unified", legend=dict(orientation="h", y=1.08, x=0, font=dict(color=TEXT, size=11)),
        hoverlabel=dict(bgcolor=PANEL, bordercolor=LINE, font=dict(family="Inter", color=TEXT)),
        xaxis=dict(showgrid=False, linecolor=LINE, tickfont=dict(color=MUTED)),
        yaxis=dict(gridcolor=LINE, zerolinecolor=LINE, tickfont=dict(color=MUTED)))
    return fig

def allocation_weights(core_pct, value_share_pct):
    factor = 100 - core_pct
    value_weight = factor * value_share_pct / 100
    return {"VWCE.DE": core_pct / 100, "IS3S.DE": value_weight / 100,
            "IS3R.DE": (factor - value_weight) / 100}

def html_table(df, first_col_left=True):
    """Render a small DataFrame of already formatted strings in the app's table style."""
    head = "".join(f"<th>{escape(str(c))}</th>" for c in df.columns)
    body = "".join("<tr>" + "".join(f"<td>{escape(str(v))}</td>" for v in row) + "</tr>"
                   for row in df.itertuples(index=False))
    return f'<table class="measure-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'

def tip_html(label, explanation, class_name="tip"):
    """Render a hover-only explanation that vanishes immediately on pointer exit."""
    return (f'<span class="{escape(class_name, quote=True)}" tabindex="0" '
            f'data-tip="{escape(explanation, quote=True)}">{label}</span>')

MEASURE_HELP = {
    "Annualized return": "Arithmetic average of monthly returns multiplied by 12. This is a historical average, not CAGR or a forecast.",
    "Annualized volatility": "Standard deviation of monthly returns multiplied by √12. It summarizes how widely returns varied.",
    "Sharpe ratio": "Annualized average monthly return above Euribor divided by annualized volatility of monthly excess returns. Higher means more excess return per unit of risk in this sample.",
    "Alpha (annualized)": "Annualized regression intercept after accounting for VWCE benchmark excess returns. It is an in-sample estimate, not guaranteed skill or future outperformance.",
    "Beta": "Sensitivity to VWCE benchmark excess returns. A beta near 1 indicates similar market exposure; it is not annualized.",
    "Tracking error": "Annualized standard deviation of monthly strategy-minus-benchmark returns. Lower means the strategy tracked VWCE more closely.",
    "Information ratio": "Annualized active return divided by tracking error. It describes active return per unit of benchmark-relative risk.",
    "Max drawdown": "Largest peak-to-trough fall in cumulative portfolio value during the selected sample. It describes the worst historical decline, not a future limit.",
}
SERIES_HELP = {
    "VMFP (net)": "Fund return after modelled transaction costs.",
    "VMFP (gross)": "Strategy return before estimated transaction costs.",
    "Benchmark (VWCE)": "Broad global equity benchmark in EUR; shown for comparison.",
}

def main():
    st.markdown('<div class="hero"><div class="hero-kicker">Group CA · 2270 Financial Modeling · Nova SBE</div>'
                '<h1>Value-Momentum Factor Portfolio (VMFP)</h1>'
                '<p>A long-only global equity fund: a world equity core with a value tilt and a momentum tilt, '
                'rebalanced to fixed target weights every December. Change the assumptions with <b>Personalize</b> '
                'and compare the result with the VWCE benchmark.</p>'
                '<div class="chips"><span class="chip"><b>70%</b> VWCE core</span><span class="chip"><b>15%</b> IS3S value</span>'
                '<span class="chip"><b>15%</b> IS3R momentum</span><span class="chip">Benchmark <b>VWCE</b></span>'
                '<span class="chip">Risk-free <b>3M Euribor</b></span><span class="chip">Reporting currency <b>EUR</b></span></div></div>',
                unsafe_allow_html=True)
    people = [("Lúcia", "L", "Strategy & investor profile", "lucia.png"),
              ("Asia", "A", "Asset selection & allocation", "asia.jpeg"),
              ("Pietro", "P", "Data collection & preparation", "pietro.png"),
              ("Isotta", "I", "Backtest & implementation", "isotta.png"),
              ("Martim", "M", "Performance & risk analysis", "martim.jpeg"),
              ("Hajna", "H", "App design & development", "hajna.png")]
    team = ['<div class="team-heading">Portfolio team</div><div class="team-grid">']
    for name, initial, role, filename in people:
        photo = TEAM_PHOTO_DIR / filename
        if photo.is_file():
            mime = "image/jpeg" if photo.suffix.lower() in {".jpg", ".jpeg"} else "image/png"
            image = b64encode(photo.read_bytes()).decode("ascii")
            avatar = f'<img class="portrait-photo" src="data:{mime};base64,{image}" alt="{escape(name)}" />'
        else:
            avatar = f'<div class="portrait" aria-hidden="true">{initial}</div>'
        team.append(f'<div class="team-card">{avatar}<div><div class="person-name">{escape(name)}</div>'
                    f'<div class="person-role">{escape(role)}</div></div></div>')
    team.append("</div>")
    with st.sidebar:
        st.markdown("## Personalize strategy")
        st.caption("Adjust the portfolio mix, rebalance schedule, trading costs and sample dates here. The headline figures show the change against the fund rule.")
        for key, value in DEFAULTS.items():
            st.session_state.setdefault(key, value)
        core_pct = st.slider("Global equity core", 50, 90, step=1, format="%d%%", key="main_core_pct")
        value_share = st.slider("Value share of factor allocation", 0, 100, step=5, key="main_value_share")
        rebal = st.selectbox("Rebalance schedule", list(REBALANCE_MONTHS), key="main_rebalance")
        cost_bps = st.slider("Trading cost (bps)", 0, 50, step=5, key="main_cost_bps")
        st.markdown("### History")
        start = st.date_input("Start date", min_value=date(2000, 1, 1), key="main_start_date")
        end = st.date_input("End date (exclusive)", key="main_end_date")
        st.button("Reset to fund rule", on_click=reset_to_fund, use_container_width=True)
        st.caption("Benchmark: VWCE.DE in EUR. Risk-free rate: three-month Euribor from the ECB Data Portal.")

    if start >= end:
        st.error("The end date must be later than the start date")
        st.stop()
    weights = allocation_weights(core_pct, value_share)
    try:
        data = load_data(start, end)
        rets = backtest(data[TICKERS], weights, data[BENCHMARK], data["r_f"],
                        rebalance_months=REBALANCE_MONTHS[rebal],
                        transaction_cost=cost_bps / 10_000)
    except Exception as exc:
        st.error(f"Could not calculate the portfolio: {exc}")
        st.caption("Prices come from Yahoo Finance and Euribor from the ECB Data Portal. Check your connection and selected dates.")
        st.stop()
    if len(rets) < 2:
        st.error("Choose a sample with at least two monthly return observations.")
        st.stop()

    rf_last_observation = data.attrs.get("rf_last_observation")
    if rf_last_observation is not None and rets.index[-1] > rf_last_observation:
        st.caption(f"Euribor observations are available through {rf_last_observation:%b %Y}; missing later months use the latest reported value.")
    stats = perf_stats(rets["ptf_net"], rets["bench"], rets["r_f"], PERIODS)
    gross_stats = perf_stats(rets["ptf_gross"], rets["bench"], rets["r_f"], PERIODS)
    bench_stats = perf_stats(rets["bench"], rets["bench"], rets["r_f"], PERIODS)
    bench_stats[["Alpha (annualized)", "Tracking error", "Information ratio"]] = np.nan   # not defined against itself
    cum_net, cum_bench = growth(rets["ptf_net"]), growth(rets["bench"])
    dd_net, dd_bench = cum_net / cum_net.cummax() - 1, cum_bench / cum_bench.cummax() - 1
    total_turnover = rets["turnover"].sum()
    years = max(len(rets) / PERIODS, 1 / PERIODS)
    # same definitions as notebook section 4 (prospectus Table 3)
    rebal_turnover = (total_turnover - 1.0) / years          # average annual rebalancing turnover, excl. initial purchase
    annual_drag_bps = PERIODS * (rets["ptf_gross"].mean() - rets["ptf_net"].mean()) * 10_000
    first, last = rets.index[0], rets.index[-1]

    # the fund rule (70/15/15, December, 50 bps) on the same sample, to show what the user's changes do
    is_fund_rule = (core_pct, value_share, rebal, cost_bps) == (
        DEFAULTS["main_core_pct"], DEFAULTS["main_value_share"], DEFAULTS["main_rebalance"], DEFAULTS["main_cost_bps"])
    base_stats = None
    if not is_fund_rule:
        base = backtest(data[TICKERS], allocation_weights(DEFAULTS["main_core_pct"], DEFAULTS["main_value_share"]),
                        data[BENCHMARK], data["r_f"], rebalance_months=REBALANCE_MONTHS[DEFAULTS["main_rebalance"]],
                        transaction_cost=DEFAULTS["main_cost_bps"] / 10_000)
        base_stats = perf_stats(base["ptf_net"], base["bench"], base["r_f"], PERIODS)

    def kpi_detail(metric, pct):
        if base_stats is None:
            return f"Fund rule · Benchmark {bench_stats[metric]:.2%}" if metric in ("Annualized return", "Annualized volatility") else (
                f"Fund rule · Benchmark {bench_stats[metric]:.2f}" if metric == "Sharpe ratio" else "Fund rule · vs VWCE")
        diff = stats[metric] - base_stats[metric]
        diff = round(diff * 100, 2) if pct else round(diff, 2)            # compare what is displayed
        better = -diff if metric == "Annualized volatility" else diff   # lower volatility is better
        cls = "up" if better > 0 else ("down" if better < 0 else "")
        text = f"{diff:+.2f} pp" if pct else f"{diff:+.2f}"
        return f'<span class="{cls}">{text}</span> vs fund rule'

    kpis = [
        ("Annualized return", f"{stats['Annualized return']:.2%}", kpi_detail("Annualized return", True)),
        ("Annualized volatility", f"{stats['Annualized volatility']:.2%}", kpi_detail("Annualized volatility", True)),
        ("Sharpe ratio", f"{stats['Sharpe ratio']:.2f}", kpi_detail("Sharpe ratio", False)),
        ("Alpha", f"{stats['Alpha (annualized)']:.2%}", kpi_detail("Alpha (annualized)", True)),
        ("Information ratio", f"{stats['Information ratio']:.2f}", kpi_detail("Information ratio", False)),
    ]
    if not is_fund_rule:
        st.markdown('<div class="scenario">Personalized scenario: the headline figures and charts use your settings. '
                    'The small figures show the change against the fund rule (70/15/15, December rebalance, 50 bps) on the same sample.</div>',
                    unsafe_allow_html=True)
    cols = st.columns(5)
    for col, (label, value, detail) in zip(cols, kpis):
        col.markdown(
            f'<div class="kpi"><div class="label">{escape(label)}</div>'
            f'<div class="value">{escape(value)}</div><div class="detail">{detail}</div></div>',
            unsafe_allow_html=True)

    t_perf, t_risk, t_port, t_explore, t_method = st.tabs(
        ["Performance", "Risk", "Portfolio", "Sensitivity", "Methodology"])
    with t_perf:
        st.markdown('<div class="panel"><h3>Cumulative performance</h3><div class="sub">Growth of €1 invested at the start of the period, fund net of transaction costs versus the benchmark (VWCE). Hypothetical backtest; past performance is not a reliable indicator of future results.</div></div>', unsafe_allow_html=True)
        fig = go.Figure()
        fig.add_scatter(x=cum_net.index, y=cum_net, name="VMFP (net)", mode="lines", line=dict(color=AQUA, width=2.2),
                        hovertemplate="%{x|%b %Y}<br>Strategy · net: €%{y:.2f}<br>Portfolio growth after estimated trading costs.<extra></extra>")
        fig.add_scatter(x=cum_bench.index, y=cum_bench, name="Benchmark (VWCE)", mode="lines", line=dict(color=BENCH, width=1.6),
                        hovertemplate="%{x|%b %Y}<br>VWCE benchmark: €%{y:.2f}<br>Growth of the broad global equity benchmark from €1.<extra></extra>")
        plot_layout(fig, 420)
        fig.update_yaxes(title="Value of €1", tickprefix="€", tickformat=".2f")
        fig.update_xaxes(title=None, rangeselector=dict(bgcolor=PANEL, activecolor=BLUE, font=dict(color=TEXT), x=1, xanchor="right", y=1.12,
                                            buttons=[dict(count=3, label="3Y", step="year", stepmode="backward"),
                                                     dict(count=5, label="5Y", step="year", stepmode="backward"),
                                                     dict(count=10, label="10Y", step="year", stepmode="backward"),
                                                     dict(step="all", label="All")]))
        st.plotly_chart(fig, use_container_width=True)
        st.markdown(f'<div class="note">Observed period {first:%b %Y}–{last:%b %Y}. Fund value €{cum_net.iloc[-1]:.2f}; benchmark value €{cum_bench.iloc[-1]:.2f}.</div>', unsafe_allow_html=True)

        st.markdown("### Annualized performance")
        tr = pd.DataFrame({"VMFP (net)": trailing_returns(rets["ptf_net"]), "Benchmark (VWCE)": trailing_returns(rets["bench"])})
        tr["Difference"] = tr["VMFP (net)"] - tr["Benchmark (VWCE)"]
        tr_fmt = pd.DataFrame({"Period": tr.index})
        for c in tr.columns:
            tr_fmt[c] = [f"{v:+.2f} pp" if c == "Difference" else f"{v:.2%}" for v in tr[c] * (100 if c == "Difference" else 1)]
        st.markdown(html_table(tr_fmt), unsafe_allow_html=True)
        st.markdown(f'<div class="note">Annualized compound returns over the last 1, 3, 5 and 10 years to {last:%b %Y}, and since {first:%b %Y}, as on fund factsheets. '
                    'They differ from the arithmetic averages in the table above. Past performance does not predict future returns.</div>', unsafe_allow_html=True)

        table = pd.DataFrame({"VMFP (net)": stats, "VMFP (gross)": gross_stats, "Benchmark (VWCE)": bench_stats})
        formatted = table.copy().astype(object)
        pct_metrics = {"Annualized return", "Annualized volatility", "Alpha (annualized)", "Tracking error", "Max drawdown"}
        for metric in table.index:
            formatted.loc[metric] = [
                (f"{v:.2%}" if metric in pct_metrics else f"{v:.2f}") if pd.notna(v) else "—"
                for v in table.loc[metric]]
        st.markdown("### Risk and return measures")
        measure_columns = [("VMFP (net)", "col-net"), ("VMFP (gross)", "col-gross"), ("Benchmark (VWCE)", "col-bench")]
        measure_html = ['<table class="measure-table"><thead><tr><th>Measure</th>']
        measure_html.extend(f'<th class="{klass}">{tip_html(escape(name), SERIES_HELP[name])}</th>' for name, klass in measure_columns)
        measure_html.append('</tr></thead><tbody>')
        for metric in formatted.index:
            explanation = MEASURE_HELP.get(metric, "Performance statistic computed over the selected monthly sample.")
            measure_html.append(f'<tr><td>{tip_html(escape(metric), explanation)}</td>')
            measure_html.extend(f'<td class="{klass}">{escape(str(formatted.loc[metric, name]))}</td>' for name, klass in measure_columns)
            measure_html.append('</tr>')
        measure_html.append('</tbody></table>')
        st.markdown(''.join(measure_html), unsafe_allow_html=True)
        st.markdown(f'<div class="note">Average annual rebalancing turnover {rebal_turnover:.2%} (the initial purchase, 100% turnover, is charged once in the first month). Annual cost drag {annual_drag_bps/10_000:.2%} (gross minus net average return).</div>', unsafe_allow_html=True)

    with t_explore:
        st.markdown('<div class="panel"><h3>Monthly returns</h3><div class="sub">Net fund return in each month of the selected period.</div></div>', unsafe_allow_html=True)
        monthly = rets["ptf_net"].rename("return").to_frame()
        monthly["Year"] = monthly.index.year
        monthly["Month"] = monthly.index.month
        monthly_map = monthly.pivot(index="Year", columns="Month", values="return").reindex(columns=range(1, 13))
        month_labels = [pd.Timestamp(2000, month, 1).strftime("%b") for month in range(1, 13)]
        bound = max(float(np.nanmax(np.abs(monthly_map.to_numpy()))), .01)
        heatmap_labels = [[f"{value:+.1%}" if pd.notna(value) else "" for value in row]
                          for row in monthly_map.to_numpy()]
        fig = go.Figure(go.Heatmap(
            z=monthly_map.to_numpy(), x=month_labels, y=monthly_map.index.astype(str),
            zmin=-bound, zmax=bound,
            colorscale=[[0, BAD], [.5, PANEL], [1, GOOD]],
            text=heatmap_labels, texttemplate="%{text}",
            xgap=4, ygap=4,
            hovertemplate="%{y} · %{x}<br>Net monthly return: %{z:+.2%}<br>Green is positive; red is negative, after estimated trading costs.<extra></extra>",
            colorbar=dict(title="Net return", tickformat=".0%", tickfont=dict(color=TEXT))))
        plot_layout(fig, max(340, 34 * len(monthly_map.index) + 115), legend=False)
        fig.update_layout(hovermode="closest", margin=dict(l=12, r=18, t=16, b=14))
        fig.update_xaxes(side="top", title=None, showgrid=False)
        fig.update_yaxes(title=None, autorange="reversed", showgrid=False, dtick=1)
        st.plotly_chart(fig, use_container_width=True)

        st.markdown('<div class="panel"><h3>Allocation sensitivity: Sharpe ratio</h3><div class="sub">Historical net Sharpe ratios over global-core weights and value shares. Other assumptions stay as selected.</div></div>', unsafe_allow_html=True)
        cores, values = [50, 60, 70, 80, 90], [0, 25, 50, 75, 100]
        z = np.zeros((len(values), len(cores)))
        for yi, value_pct in enumerate(values):
            for xi, core_value in enumerate(cores):
                w = allocation_weights(core_value, value_pct)
                test = backtest(data[TICKERS], w, data[BENCHMARK], data["r_f"],
                                rebalance_months=REBALANCE_MONTHS[rebal],
                                transaction_cost=cost_bps / 10_000)
                z[yi, xi] = perf_stats(test["ptf_net"], test["bench"], test["r_f"], PERIODS)["Sharpe ratio"]
        fig = go.Figure(go.Heatmap(z=z, x=[f"{v}%" for v in cores], y=[f"{v}%" for v in values],
                                   colorscale=[[0, "#6E4055"], [.5, PANEL], [1, BLUE]],
                                   text=np.round(z, 2), texttemplate="%{text:.2f}",
                                   hovertemplate="Global core %{x}<br>Value share of factor sleeve %{y}<br>Historical net Sharpe ratio: %{z:.2f}<br>Excess return per unit of risk in this sample.<extra></extra>",
                                   colorbar=dict(title="Sharpe", tickfont=dict(color=TEXT))))
        plot_layout(fig, 340, legend=False)
        fig.update_layout(hovermode="closest")
        fig.update_xaxes(title="Global equity core weight")
        fig.update_yaxes(title="Value share of factor tilts", autorange="reversed")
        st.plotly_chart(fig, use_container_width=True)
        st.caption("Historical in-sample sensitivity, not an optimization or a forecast.")

    with t_risk:
        st.markdown('<div class="panel"><h3>Drawdown</h3><div class="sub">Fall from the previous peak in the value of €1, month-end data, fund net of costs versus the benchmark.</div></div>', unsafe_allow_html=True)
        fig = go.Figure()
        fig.add_scatter(x=dd_net.index, y=dd_net, name="VMFP (net)", fill="tozeroy",
                        line=dict(color=AQUA, width=2.4), fillcolor="rgba(75,214,207,.15)",
                        hovertemplate="%{x|%b %Y}<br>Strategy drawdown: %{y:.1%}<br>Fall from the strategy's previous peak.<extra></extra>")
        fig.add_scatter(x=dd_bench.index, y=dd_bench, name="Benchmark (VWCE)", line=dict(color=BENCH, width=1.4),
                        hovertemplate="%{x|%b %Y}<br>VWCE drawdown: %{y:.1%}<br>Fall from the benchmark's previous peak.<extra></extra>")
        plot_layout(fig, 340)
        fig.update_yaxes(title="From previous peak", tickformat=".0%")
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("### Largest drawdowns")
        tdd = top_drawdowns(rets["ptf_net"])
        tdd_fmt = pd.DataFrame({
            "Peak": [f"{d:%b %Y}" for d in tdd["Peak"]], "Trough": [f"{d:%b %Y}" for d in tdd["Trough"]],
            "Fall": [f"{d:.2%}" for d in tdd["Depth"]], "Months to trough": tdd["Months to trough"].astype(int),
            "Recovered": [f"{d:%b %Y}" if pd.notna(d) else "Not yet" for d in tdd["Recovered"]],
            "Months to recover": [str(int(m)) if pd.notna(m) else "—" for m in tdd["Months to recover"]]})
        st.markdown(html_table(tdd_fmt), unsafe_allow_html=True)
        st.markdown('<div class="note">Month-end values, net of costs. Recovered = first month back at the previous peak.</div>', unsafe_allow_html=True)

        annual = rets[["ptf_net", "bench"]].resample("YE").apply(lambda x: (1 + x).prod() - 1)
        annual.index = annual.index.year
        labels = [str(y) for y in annual.index]          # partial first and last years flagged, as on factsheets
        if first.month != 1:
            labels[0] += f" (from {first:%b})"
        if last.month != 12:
            labels[-1] += f" (to {last:%b})"
        annual.index = labels
        fig = go.Figure()
        fig.add_bar(x=annual.index, y=annual["ptf_net"], name="VMFP (net)", marker_color=AQUA, text=annual["ptf_net"], texttemplate="%{text:.1%}", textposition="outside", textfont=dict(size=10, color=TEXT),
                    hovertemplate="Year %{x}<br>Strategy · net: %{y:.1%}<br>Calendar-year return after estimated transaction costs.<extra></extra>")
        fig.add_bar(x=annual.index, y=annual["bench"], name="Benchmark (VWCE)", marker_color=BENCH, text=annual["bench"], texttemplate="%{text:.1%}", textposition="outside", textfont=dict(size=10, color=MUTED),
                    hovertemplate="Year %{x}<br>VWCE benchmark: %{y:.1%}<br>Calendar-year return for the global equity benchmark.<extra></extra>")
        plot_layout(fig, 320)
        fig.update_layout(barmode="group", bargap=.25, uniformtext_minsize=8, uniformtext_mode="hide")
        fig.update_xaxes(type="category")
        fig.update_yaxes(title="Calendar-year return", tickformat=".0%")
        st.markdown("### Calendar year performance")
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("### Rolling 60-month alpha and beta")
        rg = rolling_greeks(rets["ptf_net"], rets["bench"], rets["r_f"])
        if rg.empty:
            st.info("Choose a sample of more than 60 months to see rolling estimates.")
        else:
            fig = go.Figure()
            fig.add_scatter(x=rg.index, y=rg["alpha"], name="Alpha (annualized, left)", line=dict(color=AQUA, width=2.4),
                            hovertemplate="%{x|%b %Y}<br>60-month alpha: %{y:.2%}<extra></extra>")
            fig.add_scatter(x=rg.index, y=rg["beta"], name="Beta (right)", yaxis="y2", line=dict(color=BENCH, width=1.8, dash="dot"),
                            hovertemplate="%{x|%b %Y}<br>60-month beta: %{y:.2f}<extra></extra>")
            plot_layout(fig, 320)
            fig.add_hline(y=0, line=dict(color=MUTED, width=1, dash="dash"))
            fig.update_layout(yaxis=dict(title="Alpha", tickformat=".1%"),
                              yaxis2=dict(title="Beta", overlaying="y", side="right", showgrid=False, tickformat=".2f", tickfont=dict(color=MUTED)))
            st.plotly_chart(fig, use_container_width=True)
            neg = (rg["alpha"] < 0).mean()
            st.markdown(f'<div class="note">Each point uses the previous 60 months, as in notebook section 5.7. Alpha was negative in {neg:.0%} of the windows '
                        f'(lowest {rg["alpha"].min():.2%} in {rg["alpha"].idxmin():%b %Y}); beta stayed between {rg["beta"].min():.2f} and {rg["beta"].max():.2f}.</div>',
                        unsafe_allow_html=True)

        st.markdown("### Rebalancing trade-off")
        comparisons = []
        for label, months in REBALANCE_MONTHS.items():
            r = backtest(data[TICKERS], weights, data[BENCHMARK], data["r_f"],
                         rebalance_months=months, transaction_cost=cost_bps/10_000)
            m = perf_stats(r["ptf_net"], r["bench"], r["r_f"], PERIODS)
            duration = max(len(r)/PERIODS, 1/PERIODS)
            comparisons.append({"Schedule": label, "Return · ann.": f"{m['Annualized return']:.2%}",
                                "Volatility": f"{m['Annualized volatility']:.2%}", "Sharpe": f"{m['Sharpe ratio']:.2f}",
                                "Turnover": f"{(r['turnover'].sum() - 1.0) / duration:.2%}",
                                "Cost drag · bps/year": f"{PERIODS * (r['ptf_gross'].mean() - r['ptf_net'].mean()) * 10_000:.1f}"})
        comparison_df = pd.DataFrame(comparisons)
        comparison_help = {
            "Schedule": "How often the portfolio is restored to target weights.",
            "Return · ann.": MEASURE_HELP["Annualized return"],
            "Volatility": MEASURE_HELP["Annualized volatility"],
            "Sharpe": MEASURE_HELP["Sharpe ratio"],
            "Turnover": "Average annual rebalancing turnover (sum of absolute weight changes per year), excluding the one-off initial purchase. More turnover generally means more trading.",
            "Cost drag · bps/year": "Annualized gross minus net average return, i.e. the return lost to modeled transaction costs; 100 basis points equals 1%.",
        }
        compare_html = ['<table class="measure-table"><thead><tr>']
        compare_html.extend(f'<th>{tip_html(escape(col), comparison_help[col])}</th>' for col in comparison_df.columns)
        compare_html.append('</tr></thead><tbody>')
        for _, row in comparison_df.iterrows():
            compare_html.append('<tr>')
            for col in comparison_df.columns:
                value = escape(str(row[col]))
                cell = tip_html(value, comparison_help[col]) if col == "Schedule" else value
                compare_html.append(f'<td>{cell}</td>')
            compare_html.append('</tr>')
        compare_html.append('</tbody></table>')
        st.markdown(''.join(compare_html), unsafe_allow_html=True)

    with t_port:
        w_ter = sum(TER[t] * weights[t] for t in TICKERS)
        facts = [("Benchmark", "VWCE (FTSE All-World)"), ("Rebalancing", rebal), ("Trading cost", f"{cost_bps} bps per unit of turnover"),
                 ("Weighted TER", f"{w_ter:.2%} a year"), ("Currency", "EUR, Xetra listings"), ("Risk-free rate", "3-month Euribor (ECB)"),
                 ("Sample", f"{first:%b %Y} – {last:%b %Y}"), ("Structure", "Long-only, no leverage")]
        st.markdown('<div class="panel"><h3>Key facts</h3><div class="sub">Main terms of the selected portfolio. TERs from the issuers\' factsheets (prospectus Table 2); they are already reflected in ETF prices.</div></div>'
                    '<div class="facts-grid">' + "".join(f'<div class="fact"><div class="k">{escape(k)}</div><div class="v">{escape(v)}</div></div>' for k, v in facts) + '</div>',
                    unsafe_allow_html=True)
        holdings = pd.DataFrame({"ETF": [HOLDINGS[t].split(" · ")[1] for t in TICKERS], "Role": [HOLDINGS[t].split(" · ")[0] for t in TICKERS],
                                 "Ticker": TICKERS, "Target weight": [f"{weights[t]:.0%}" for t in TICKERS], "TER": [f"{TER[t]:.2%}" for t in TICKERS]})
        st.markdown(html_table(holdings), unsafe_allow_html=True)
        st.markdown("")
        st.markdown('<div class="panel"><h3>Allocation history</h3><div class="sub">Start-of-month weight of each holding. Weights drift with returns and are reset to target at each scheduled rebalance.</div></div>', unsafe_allow_html=True)
        weight_cols = [f"w_{ticker}" for ticker in TICKERS]
        if all(c in rets.columns for c in weight_cols):
            fig = go.Figure()
            for ticker, label, color in [
                ("VWCE.DE", "Global equity core · VWCE", BLUE),
                ("IS3S.DE", "Value factor · IS3S", VIOLET),
                ("IS3R.DE", "Momentum factor · IS3R", AQUA),
            ]:
                target_pct = weights[ticker]
                fig.add_scatter(x=rets.index, y=rets[f"w_{ticker}"], name=label, mode="lines",
                                stackgroup="weights", line=dict(width=1.2, color=color),
                                hovertemplate=f"%{{x|%b %Y}}<br>{label}: %{{y:.1%}}<br>Target: {target_pct:.1%}<br>Difference from target: %{{customdata:+.1%}}<extra></extra>",
                                customdata=rets[f"w_{ticker}"] - target_pct)
            plot_layout(fig, 430)
            fig.update_yaxes(title="Portfolio weight", tickformat=".0%", range=[0, 1], dtick=.2)
            fig.update_xaxes(title=None, dtick="M24", tickformat="%Y")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("The backtest did not include holding weights.")
        if all(c in rets.columns for c in weight_cols):
            drift_html = [f'<div class="drift-wrap"><div class="drift-head"><div><div class="drift-title">Current mix vs target</div><div class="drift-note">Latest month: {last:%b %Y} · weights are reset to target only at the scheduled rebalance</div></div></div>'
                          '<div class="drift-grid"><div class="head">Holding</div><div class="head num">Target</div><div class="head num">Latest weight</div><div class="head num">Difference</div>']
            for ticker, name, color in [
                ("VWCE.DE", "Global equity core", BLUE),
                ("IS3S.DE", "Value tilt", VIOLET),
                ("IS3R.DE", "Momentum tilt", AQUA),
            ]:
                actual = float(rets[f"w_{ticker}"].iloc[-1])
                target = float(weights[ticker])
                delta_pp = (actual - target) * 100
                name_html = f'<div class="asset"><span class="allocation-dot" style="background:{color};color:{color}"></span>{escape(name)}</div>'
                drift_html.append(f'<div>{name_html}</div>')
                drift_html.append(f'<div class="num">{target:.1%}</div>')
                drift_html.append(f'<div class="num">{actual:.1%}</div>')
                drift_html.append(f'<div class="num">{delta_pp:+.1f} pp</div>')
            drift_html.append('</div></div>')
            st.markdown(''.join(drift_html), unsafe_allow_html=True)
        st.markdown('<div class="panel"><h3>Target allocation</h3><div class="sub">Weights restored at each scheduled rebalance.</div></div>', unsafe_allow_html=True)
        alloc_col, list_col = st.columns([.9, 1.1])
        with alloc_col:
            fig = go.Figure(go.Pie(
                labels=["Global equity core · VWCE", "Value factor · IS3S", "Momentum factor · IS3R"],
                values=[weights[t] for t in TICKERS], hole=.70, sort=False, direction="clockwise",
                marker=dict(colors=[BLUE, VIOLET, AQUA], line=dict(color=PANEL, width=4)),
                textinfo="none", hovertemplate="%{label}<br>Target weight %{percent}<extra></extra>"))
            plot_layout(fig, 300, legend=False)
            fig.update_layout(annotations=[], margin=dict(l=20, r=20, t=20, b=20))
            fig.update_traces(domain=dict(x=[0, 1], y=[0, 1]))
            st.plotly_chart(fig, use_container_width=True)
        with list_col:
            allocation_rows = []
            for ticker, title, description, color in [
                ("VWCE.DE", "Global equity core", "All-world equity ETF", BLUE),
                ("IS3S.DE", "Value tilt", "World value factor ETF", VIOLET),
                ("IS3R.DE", "Momentum tilt", "World momentum factor ETF", AQUA),
            ]:
                allocation_rows.append(
                    f'<div class="allocation-row"><div><div class="allocation-name">'
                    f'<span class="allocation-dot" style="background:{color};color:{color}"></span>{escape(title)}'
                    f'<span class="allocation-symbol">{ticker.replace(".DE", "")}</span></div>'
                    f'<div class="allocation-desc">{escape(description)}</div></div>'
                    f'<div class="allocation-value">{weights[ticker]:.0%}</div></div>')
            st.markdown(f'<div class="allocation-list">{"".join(allocation_rows)}</div>', unsafe_allow_html=True)
        st.caption("The target mix is restored at each scheduled rebalance; holdings drift with returns between rebalances.")

    with t_method:
        st.markdown('<div class="panel"><h3>Methodology</h3><div class="sub">A rules-based global equity portfolio with explicit factor tilts, scheduled rebalancing and transparent historical testing.</div></div>', unsafe_allow_html=True)
        core_tip, value_tip, momentum_tip = "VWCE", "IS3S", "IS3R"
        default_rebalance_tip, default_cost_tip = "Annual · December", "50 bps"
        horizon_tip = "investment horizon"
        method_html = ['<div class="method-grid">']
        method_html.append(
            '<section class="method-card"><div class="method-kicker">01 · Investor profile</div><h4>Long-term growth investor</h4>'
            f'<p>Designed for a euro-area investor with an {horizon_tip} of 10+ years who can tolerate substantial equity drawdowns. The strategy is fully invested in equities and is not intended for near-term spending or capital preservation.</p></section>')
        method_html.append(
            '<section class="method-card"><div class="method-kicker">02 · Portfolio construction</div><h4>Global core, two factor tilts</h4><ul>'
            f'<li><b style="color:{BLUE}">{core_tip} · {weights["VWCE.DE"]:.0%}</b> — diversified global-market core.</li>'
            f'<li><b style="color:{VIOLET}">{value_tip} · {weights["IS3S.DE"]:.0%}</b> — systematic value exposure.</li>'
            f'<li><b style="color:{AQUA}">{momentum_tip} · {weights["IS3R.DE"]:.0%}</b> — systematic momentum exposure.</li>'
            '</ul><p>The factor sleeves test whether value and recent relative strength complemented a diversified global core in the observed sample. Neither factor premium is guaranteed.</p>'
            f'<p><b>Fund rule</b> 70% / 15% / 15% · {default_rebalance_tip} · {default_cost_tip}.</p></section>')
        method_html.append(
            '<section class="method-card"><div class="method-kicker">03 · Rules & execution</div><h4>Monthly return model, scheduled rebalance</h4>'
            f'<p>The selected schedule is <b>{escape(rebal)}</b>. At each rebalance, holdings return to target weights; between rebalances, weights drift with relative returns. Rebalancing trades happen at the end of each scheduled month, so the next month starts at target weights; a month’s return never sets the allocation earning that same month.</p>'
            f'<p>Estimated trading cost: <b>{cost_bps} bps</b> per unit of turnover. The initial purchase (100% turnover) is charged in the first month. Average annual rebalancing turnover: {rebal_turnover:.2%}; annual cost drag: {annual_drag_bps/10_000:.2%}.</p></section>')
        method_html.append(
            '<section class="method-card"><div class="method-kicker">04 · Data & sample</div><h4>Adjusted EUR prices, month-end</h4>'
            f'<p><b>Source:</b> Yahoo Finance adjusted prices for EUR-listed Xetra ETFs, daily closes adjusted for distributions and splits, taken at each month-end. Before VWCE began trading in July 2019, VWRL prices (rescaled to VWCE’s level at the join) proxy the FTSE All-World core and benchmark.</p>'
            f'<p><b>Risk-free rate</b>: 3-month Euribor from the ECB Data Portal (series FM.{escape(RF_SERIES)}), converted from annual percent to monthly decimal. <b>Selected sample</b>: {first:%b %Y}–{last:%b %Y} · {len(rets)} complete monthly observations.</p></section>')
        method_html.append(
            '<section class="method-card"><div class="method-kicker">05 · Risks & limitations</div><h4>Historical results are uncertain</h4>'
            '<p>Full-equity market exposure can produce severe losses. Value and momentum can lag the broad market for extended periods, and the portfolio carries style and equity concentration risk. ETF fees, tracking differences, spreads, taxes and market impact can lower realized returns.</p>'
            '<p>The VWRL proxy and historical ETF sample may introduce proxy, backfill or survivorship bias. Results are sample-dependent and do not predict future performance. The monthly timing convention avoids look-ahead in portfolio weights.</p></section>')
        method_html.append(
            '<section class="method-card"><div class="method-kicker">06 · Research disclosure</div><h4>Model ownership</h4>'
            '<p>Claude and OpenAI Codex assisted with app design and implementation and with comparing the app against the assignment and notebook assumptions. The team remains responsible for the strategy, data choices and interpretation.</p>'
            '<p>The app uses the same data sources and backtest conventions as the notebook, so with the default settings it reproduces the performance figures reported in the prospectus.</p></section>')
        method_html.append('</div>')
        st.markdown(''.join(method_html), unsafe_allow_html=True)

    st.markdown('<div style="height:1.5rem"></div>' + "".join(team), unsafe_allow_html=True)
    st.divider()
    st.caption("Value-Momentum Factor Portfolio (VMFP) · Group CA · 2270 Financial Modeling · Nova SBE · Historical backtest, not investment advice.")

if __name__ == "__main__":
    main()
