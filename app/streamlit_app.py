"""Value-Momentum Factor Portfolio (VMFP): fund page and scenario builder (Group CA)."""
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

st.set_page_config(page_title="VMFP | Value-Momentum Factor Portfolio", page_icon="📈", layout="wide",
                   initial_sidebar_state="collapsed")

# --- Fund definition (prospectus) -------------------------------------------------
TICKERS = ["VWCE.DE", "IS3S.DE", "IS3R.DE"]
NAMES = {"VWCE.DE": "Vanguard FTSE All-World UCITS ETF (Acc)",
         "IS3S.DE": "iShares Edge MSCI World Value Factor UCITS ETF",
         "IS3R.DE": "iShares Edge MSCI World Momentum Factor UCITS ETF"}
ROLES = {"VWCE.DE": "World equity core", "IS3S.DE": "Value tilt", "IS3R.DE": "Momentum tilt"}
TER = {"VWCE.DE": 0.0014, "IS3S.DE": 0.0025, "IS3R.DE": 0.0025}   # prospectus Table 2
CORE_PROXY, BENCHMARK, RF_SERIES = "VWRL.AS", "VWCE.DE", "M.U2.EUR.RT.MM.EURIBOR3MD_.HSTA"
PERIODS = 12
DATA_CACHE_REVISION = "notebook-parity-2026-12-01"
REBALANCE_MONTHS = {"Annual (December)": (12,), "Semi-annual": (6, 12),
                    "Quarterly": (3, 6, 9, 12), "Monthly": tuple(range(1, 13))}
FUND = {"core": 70, "value_share": 50, "rebal": "Annual (December)", "cost": 50,
        "start": date(2015, 1, 1), "end": date(2026, 11, 1)}
DEFAULTS = {"sc_core": 70, "sc_value_share": 50, "sc_rebal": "Annual (December)", "sc_cost": 50,
            "sc_start": date(2015, 1, 1), "sc_end": date(2026, 11, 1)}

# --- Colours: neutral factsheet palette ---------------------------------------------
INK, MUTED, LINE, PAPER, SOFT = "#F3F6FB", "#9AA8BF", "#26324A", "#070E22", "#111A2E"
FUNDC, BENCHC, SCENC = "#58C3F2", "#C3CCDB", "#F2A65A"   # fund, benchmark, scenario
GOOD, BAD = "#3DDC97", "#FF6B6B"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Roboto+Condensed:wght@500;700;800&family=Roboto:wght@400;500;700&display=swap');
html,body,[class*="css"],.stApp {{font-family:'Roboto',sans-serif;color:{INK};font-feature-settings:'tnum' 1;}}
.stApp {{background:{PAPER};}}
#MainMenu,footer {{visibility:hidden;}}
header[data-testid="stHeader"] {{background:transparent;}}
.block-container {{padding-top:1.2rem;max-width:1240px;}}
h1,h2,h3,h4,.cond {{font-family:'Roboto Condensed',sans-serif !important;color:{INK};letter-spacing:-.01em;}}
.topbar {{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid {LINE};padding:.2rem 0 .7rem;margin-bottom:1.2rem;font-size:.78rem;color:{MUTED};}}
.topbar b {{color:{INK};font-family:'Roboto Condensed';font-size:1.05rem;letter-spacing:.02em;}}
.asset-class {{font-size:.78rem;letter-spacing:.08em;text-transform:uppercase;color:{MUTED};margin-bottom:.45rem;}}
.title-row {{display:flex;align-items:center;gap:16px;flex-wrap:wrap;}}
.ticker {{border:2px solid {INK};padding:.15rem .6rem;font-family:'Roboto Condensed';font-weight:800;font-size:1.9rem;line-height:1.15;}}
.fund-name {{font-family:'Roboto Condensed';font-weight:700;font-size:clamp(1.5rem,3vw,2.2rem);line-height:1.1;}}
.share-class {{display:inline-block;margin-top:.7rem;padding:.4rem .7rem;background:{SOFT};border:1px solid {LINE};font-size:.82rem;color:{MUTED};}}
.stats {{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:0;margin:1.3rem 0 .8rem;border-top:1px solid {LINE};border-bottom:1px solid {LINE};}}
.stat {{padding:.9rem 1rem;border-left:3px solid #58C3F2;margin:.6rem 0;}}
.stat .k {{font-size:.74rem;font-weight:700;color:{INK};}}
.stat .d {{font-size:.7rem;color:{MUTED};margin-top:1px;}}
.stat .v {{font-family:'Roboto Condensed';font-size:1.7rem;font-weight:700;margin-top:.25rem;}}
.stat .b {{font-size:.74rem;color:{MUTED};}}
.risk-note {{background:{SOFT};border-left:3px solid #58C3F2;padding:.7rem .9rem;font-size:.8rem;color:#C9D3E3;margin:.4rem 0 1rem;}}
.st-key-cta {{background:linear-gradient(120deg,#123A66,#0E2A4F);border:1px solid #2C5A8C;border-radius:10px;padding:1.1rem 1.6rem;margin:.2rem 0 1.4rem;gap:0;}}
.st-key-cta [data-testid=stMarkdownContainer] p {{margin-bottom:0;}}
.cta {{margin:0;}}
.st-key-cta [data-testid=stMarkdownContainer] {{margin-bottom:0 !important;}}
.cta h3 {{color:#fff !important;margin:0 0 .3rem;font-size:1.3rem;line-height:1.2;padding:0;}}
.cta p {{margin:0;color:#C9D5EA;font-size:.9rem;line-height:1.45;}}
.st-key-cta button[kind=primary] {{height:2.9rem;font-weight:600;font-size:.95rem;border-radius:8px;}}
.risk-note {{margin-bottom:1.2rem !important;}}
.section-title {{font-family:'Roboto Condensed';font-weight:700;font-size:1.55rem;margin:1.6rem 0 .3rem;padding-bottom:.35rem;border-bottom:2px solid {INK};}}
.sub-title {{font-family:'Roboto Condensed';font-weight:700;font-size:1.15rem;margin:1.3rem 0 .45rem;}}
.note {{font-size:.76rem;color:{MUTED};line-height:1.5;margin:.35rem 0 .8rem;}}
.plain {{background:{SOFT};border:1px solid {LINE};border-left:3px solid #58C3F2;padding:.8rem 1rem;font-size:.95rem;margin:.8rem 0;}}
.tags {{display:flex;flex-wrap:wrap;gap:6px;justify-content:center;margin-top:-.4rem;}}
.tag {{display:inline-flex;align-items:center;gap:6px;border:1px solid {LINE};background:{SOFT};border-radius:999px;padding:.25rem .65rem;font-size:.78rem;}}
.tag i {{width:9px;height:9px;border-radius:50%;display:inline-block;}}
.allocation-card {{padding:1.1rem 1.25rem;border:1px solid {LINE};border-radius:14px;background:linear-gradient(145deg,#111A2E,#0C1426);box-shadow:0 16px 38px rgba(0,0,0,.24);}}
.allocation-stack {{display:flex;height:25px;overflow:hidden;border:1px solid rgba(164,184,224,.13);border-radius:999px;background:#29344B;box-shadow:inset 0 3px 12px rgba(0,0,0,.24);}}
.allocation-segment {{height:100%;transition:width .35s ease;}}
.allocation-segment:first-child {{border-radius:999px 0 0 999px;background:linear-gradient(90deg,#4DB9EF,#67D3F5);}}
.allocation-segment:nth-child(2) {{background:#8A91FF;}}
.allocation-segment:last-child {{border-radius:0 999px 999px 0;background:#47D5C7;}}
.allocation-list {{display:grid;gap:13px;margin-top:1.1rem;}}
.allocation-row {{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:12px;}}
.allocation-name {{display:flex;align-items:center;gap:9px;font-size:.9rem;font-weight:600;}}
.allocation-dot {{width:10px;height:10px;flex:none;border-radius:50%;}}
.allocation-symbol {{color:{MUTED};font-size:.76rem;font-weight:500;}}
.allocation-weight {{font-family:'Roboto Condensed';font-size:1.02rem;font-weight:700;font-variant-numeric:tabular-nums;}}
.why li {{margin:.3rem 0;font-size:.92rem;}}
.objective {{font-size:.95rem;line-height:1.6;}}
table.ft th,table.ft td {{border-left:0 !important;border-right:0 !important;border-top:0 !important;}}
table.ft {{width:100%;border-collapse:collapse;font-size:.86rem;margin:.2rem 0 .4rem;}}
table.ft th {{text-align:right;font-weight:700;font-size:.76rem;color:{INK};border-bottom:2px solid {INK};padding:.5rem .6rem;white-space:nowrap;}}
table.ft td {{text-align:right;padding:.5rem .6rem;border-bottom:1px solid {LINE};white-space:nowrap;}}
table.ft th:first-child,table.ft td:first-child {{text-align:left;}}
table.ft tr.hl td {{background:#12233F;font-weight:700;}}
.pos {{color:{GOOD};font-weight:700;}} .neg {{color:{BAD};font-weight:700;}}
.facts {{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:40px;}}
.fact {{display:flex;justify-content:space-between;gap:12px;padding:.55rem 0;border-bottom:1px solid {LINE};font-size:.86rem;}}
.fact span:first-child {{color:{MUTED};}} .fact span:last-child {{font-weight:700;text-align:right;}}
.builder {{border:2px solid #0B1F3F;padding:1rem 1.2rem .4rem;margin:.4rem 0 1rem;background:#FAFBFD;}}
.builder-head {{font-family:'Roboto Condensed';font-weight:700;font-size:1.2rem;margin-bottom:.1rem;}}
.team {{margin-top:1.1rem;display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:10px;}}
.member {{text-align:center;font-size:.8rem;}} .member img {{width:54px;height:54px;border-radius:50%;object-fit:cover;object-position:center 34%;display:block;margin:0 auto .35rem;}}
.member .r {{color:{MUTED};font-size:.68rem;}}
div[data-testid="stButtonGroup"] [role=radiogroup] {{gap:0;border-bottom:1px solid {LINE};width:100%;}}
div[data-testid="stButtonGroup"] button[data-variant=segmented_control] {{border:0 !important;border-radius:0 !important;background:transparent !important;padding:.75rem 1.1rem !important;border-bottom:3px solid transparent !important;color:{MUTED} !important;}}
div[data-testid="stButtonGroup"] button[data-variant=segmented_control] p {{font-family:'Roboto Condensed';font-weight:700;font-size:1.02rem;}}
div[data-testid="stButtonGroup"] button[aria-checked=true] {{border-bottom-color:#58C3F2 !important;color:{INK} !important;}}
div[data-testid="stButtonGroup"] button[aria-checked=true] p {{color:{INK};}}
div[data-testid="stPlotlyChart"] {{border:0;}}
.tscroll {{overflow-x:auto;}}
@media(max-width:760px) {{div[data-testid="stButtonGroup"] button[data-variant=segmented_control] {{padding:.55rem .75rem !important;}}.st-key-cta [data-testid=stHorizontalBlock] {{gap:.9rem;}}.st-key-cta {{padding:1rem 1.1rem;}}.stats {{grid-template-columns:repeat(2,minmax(0,1fr));}}.facts {{grid-template-columns:1fr;}}.team {{grid-template-columns:repeat(3,1fr);}}.cta {{flex-direction:column;align-items:flex-start;}}}}
</style>
""", unsafe_allow_html=True)

@st.cache_data(ttl=6 * 60 * 60, show_spinner="Loading adjusted monthly data…")
def load_data(start: date, end: date, cache_revision: str = DATA_CACHE_REVISION):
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
    returns.attrs["cache_revision"] = cache_revision
    if returns.empty:
        raise ValueError("No complete monthly observations remain after cleaning.")
    return returns


def layout(fig, height=360, legend=True):
    fig.update_layout(height=height, margin=dict(l=8, r=12, t=46, b=8), paper_bgcolor=PAPER, plot_bgcolor=PAPER,
                      font=dict(family="Roboto", color=INK, size=12), showlegend=legend, hovermode="x unified",
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, bgcolor="rgba(0,0,0,0)", font=dict(size=12)))
    fig.update_xaxes(showgrid=False, linecolor=INK, ticks="outside", tickcolor=LINE)
    fig.update_yaxes(gridcolor="#1E2A42", zeroline=True, zerolinecolor="#9AA0A8")
    return fig


def weights_of(core, value_share):
    factor = 100 - core
    v = factor * value_share / 100
    return {"VWCE.DE": core / 100, "IS3S.DE": v / 100, "IS3R.DE": (factor - v) / 100}


def run(data, core, value_share, rebal, cost):
    return backtest(data[TICKERS], weights_of(core, value_share), data[BENCHMARK], data["r_f"],
                    rebalance_months=REBALANCE_MONTHS[rebal], transaction_cost=cost / 10_000)


def table(df, highlight=None):
    head = "".join(f"<th>{escape(str(c))}</th>" for c in df.columns)
    rows = []
    for i, row in enumerate(df.itertuples(index=False)):
        cls = ' class="hl"' if highlight is not None and i == highlight else ""
        rows.append(f"<tr{cls}>" + "".join(f"<td>{v}</td>" for v in row) + "</tr>")
    return f'<div class="tscroll"><table class="ft"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def signed(x, pct=True, digits=2):
    txt = f"{x * 100:+.{digits}f} pp" if pct else f"{x:+.{digits}f}"
    cls = "pos" if round(x * (100 if pct else 1), digits) > 0 else ("neg" if round(x * (100 if pct else 1), digits) < 0 else "")
    return f'<span class="{cls}">{txt}</span>'


def fmt_stats(s):
    pct = {"Annualized return", "Annualized volatility", "Alpha (annualized)", "Tracking error", "Max drawdown"}
    return {k: ("—" if pd.isna(v) else (f"{v:.2%}" if k in pct else f"{v:.2f}")) for k, v in s.items()}


def reset_scenario():
    for k, v in DEFAULTS.items():
        st.session_state[k] = v


def go_builder():
    st.session_state["nav"] = st.session_state["nav_prev"] = "Scenario builder"


def keep_selection(key):
    """Clicking the active segment would clear it; keep the previous choice instead."""
    if st.session_state.get(key) is None:
        st.session_state[key] = st.session_state.get(key + "_prev")
    st.session_state[key + "_prev"] = st.session_state[key]


def main():
    for k, v in DEFAULTS.items():
        st.session_state.setdefault(k, v)
    for k, v in (("nav", "Overview"), ("perf_view", "Calendar year")):
        st.session_state.setdefault(k, v); st.session_state.setdefault(k + "_prev", v)

    try:
        data = load_data(FUND["start"], FUND["end"], DATA_CACHE_REVISION)
        fund = run(data, FUND["core"], FUND["value_share"], FUND["rebal"], FUND["cost"])
    except Exception as exc:
        st.error(f"Could not load the data: {exc}")
        st.stop()
    fs = perf_stats(fund["ptf_net"], fund["bench"], fund["r_f"], PERIODS)
    fg = perf_stats(fund["ptf_gross"], fund["bench"], fund["r_f"], PERIODS)
    bs = perf_stats(fund["bench"], fund["bench"], fund["r_f"], PERIODS)
    bs[["Alpha (annualized)", "Tracking error", "Information ratio"]] = np.nan
    first, last = fund.index[0], fund.index[-1]
    v_fund, v_bench = growth(fund["ptf_net"]) * 10_000, growth(fund["bench"]) * 10_000
    asof = f"as of {last:%d %b %Y}".replace(f"{last:%d}", str(last.day))

    # --- Header (fund page style) ------------------------------------------------------
    st.markdown(
        '<div class="topbar"><span><b>VMFP</b>&nbsp;&nbsp;Group CA · 2270 Financial Modeling · Nova SBE</span>'
        '</div>'
        '<div class="asset-class">Equity · Global · Factor tilt</div>'
        '<div class="title-row"><span class="ticker">VMFP</span>'
        '<span class="fund-name">Value-Momentum Factor Portfolio</span></div>'
        '<span class="share-class">EUR · Accumulating ETFs · Benchmark: Vanguard FTSE All-World (VWCE)</span>',
        unsafe_allow_html=True)
    stats = [
        ("Growth of €10,000", f"Feb 2015 to {last:%b %Y}", f"€{v_fund.iloc[-1]:,.0f}", f"Benchmark €{v_bench.iloc[-1]:,.0f}"),
        ("Annualized return", "net of costs", f"{fs['Annualized return']:.2%}", f"Benchmark {bs['Annualized return']:.2%}"),
        ("Volatility", "annualized", f"{fs['Annualized volatility']:.2%}", f"Benchmark {bs['Annualized volatility']:.2%}"),
        ("Sharpe ratio", "vs 3M Euribor", f"{fs['Sharpe ratio']:.2f}", f"Benchmark {bs['Sharpe ratio']:.2f}"),
        ("Maximum drawdown", "month-end", f"{fs['Max drawdown']:.2%}", f"Benchmark {bs['Max drawdown']:.2%}"),
    ]
    st.markdown('<div class="stats">' + "".join(
        f'<div class="stat"><div class="k">{k}</div><div class="d">{d}</div><div class="v">{v}</div><div class="b">{b}</div></div>'
        for k, d, v, b in stats) + '</div>', unsafe_allow_html=True)
    st.markdown('<div class="risk-note"><b>Capital at risk.</b> All figures are a hypothetical backtest of the fund rule '
                '(70% VWCE, 15% IS3S, 15% IS3R, rebalanced every December, 0.5% transaction cost), net of modelled costs. '
                'Past performance is not a reliable indicator of future results.</div>', unsafe_allow_html=True)
    with st.container(key="cta"):
        c1, c2 = st.columns([3.3, 1], vertical_alignment="center", gap="large")
        with c1:
            st.markdown('<div class="cta"><h3>Build your own scenario</h3><p>Change the allocation, rebalancing, costs or period '
                        'and compare the result with the fund rule and the benchmark.</p></div>', unsafe_allow_html=True)
        with c2:
            st.button("Open scenario builder  →", on_click=go_builder, type="primary", width="stretch")

    nav = st.segmented_control("Section", ["Overview", "Scenario builder", "Performance", "Risk", "Methodology"],
                               key="nav", label_visibility="collapsed", on_change=keep_selection, args=("nav",))

    # --- Overview -------------------------------------------------------------------------
    if nav == "Overview":
        a, b = st.columns([1.15, 1], gap="large")
        with a:
            st.markdown('<div class="section-title">Why VMFP?</div><ul class="why">'
                        '<li><b>Market core.</b> 70% in a broad, low-cost world equity ETF that captures the global equity risk premium.</li>'
                        '<li><b>Two factor tilts.</b> 15% value and 15% momentum, two premia documented in the academic literature that tend to offset each other.</li>'
                        '<li><b>Simple rules.</b> Long-only, fully invested, no leverage or derivatives, rebalanced to fixed weights once a year.</li></ul>'
                        '<div class="sub-title">Investment objective</div>'
                        '<div class="objective">The Fund seeks a higher return per unit of risk than the world equity market over a horizon '
                        'of at least ten years, by combining a world equity core with long-only value and momentum tilts. It does not aim to '
                        'beat the market every year.</div>', unsafe_allow_html=True)
        with b:
            st.markdown('<div class="section-title">Key facts</div>', unsafe_allow_html=True)
            w_ter = sum(TER[t] * weights_of(FUND["core"], FUND["value_share"])[t] for t in TICKERS)
            facts = [("Asset class", "Equity"), ("Benchmark", "Vanguard FTSE All-World (VWCE)"), ("Holdings", "3 UCITS ETFs (Xetra, EUR)"),
                     ("Rebalancing", "Annual, December"), ("Weighted TER", f"{w_ter:.2%}"), ("Transaction cost", "0.50% per one-way turnover"),
                     ("Risk-free rate", "3-month Euribor (ECB)"), ("Backtest period", f"{first:%b %Y} – {last:%b %Y}"),
                     ("Base currency", "EUR"), ("Use of derivatives", "No")]
            st.markdown('<div class="facts" style="grid-template-columns:1fr">' + "".join(
                f'<div class="fact"><span>{k}</span><span>{escape(v)}</span></div>' for k, v in facts) + '</div>', unsafe_allow_html=True)
        st.markdown('<div class="section-title">Growth of hypothetical €10,000</div>', unsafe_allow_html=True)
        fig = go.Figure()
        fig.add_scatter(x=v_fund.index, y=v_fund, name="VMFP (net)", line=dict(color=FUNDC, width=2.2),
                        hovertemplate="VMFP: €%{y:,.0f}<extra></extra>")
        fig.add_scatter(x=v_bench.index, y=v_bench, name="Benchmark (VWCE)", line=dict(color=BENCHC, width=1.8),
                        hovertemplate="Benchmark: €%{y:,.0f}<extra></extra>")
        layout(fig, 380)
        fig.update_yaxes(tickprefix="€", tickformat=",.0f")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.markdown(f'<div class="note">Value of €10,000 invested at the end of {first - pd.offsets.MonthEnd(1):%b %Y}, '
                    'net of transaction costs, with all distributions reinvested (adjusted prices). Hypothetical backtest.</div>',
                    unsafe_allow_html=True)

    # --- Performance ----------------------------------------------------------------------
    if nav == "Performance":
        st.markdown('<div class="section-title">Performance</div>', unsafe_allow_html=True)
        view = st.segmented_control("View", ["Calendar year", "Annualized", "Cumulative"], key="perf_view",
                                    label_visibility="collapsed", on_change=keep_selection, args=("perf_view",))
        if view == "Calendar year":
            ann = fund[["ptf_net", "bench"]].resample("YE").apply(lambda x: (1 + x).prod() - 1)
            lab = [str(y) for y in ann.index.year]
            if first.month != 1: lab[0] += "*"
            if last.month != 12: lab[-1] += " YTD"
            fig = go.Figure()
            fig.add_bar(x=lab, y=ann["ptf_net"], name="VMFP (net)", marker_color=FUNDC)
            fig.add_bar(x=lab, y=ann["bench"], name="Benchmark (VWCE)", marker_color=BENCHC)
            layout(fig, 340); fig.update_layout(barmode="group", bargap=.3); fig.update_yaxes(tickformat=".0%")
            fig.update_xaxes(type="category")
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            tab = pd.DataFrame([["VMFP (net) %"] + [f"{v:.1%}".replace("%", "") for v in ann["ptf_net"]],
                                ["Benchmark %"] + [f"{v:.1%}".replace("%", "") for v in ann["bench"]]], columns=[""] + lab)
            st.markdown(table(tab, highlight=0), unsafe_allow_html=True)
            st.markdown(f'<div class="note">* From {first:%b %Y}. YTD: to {last:%b %Y}.</div>', unsafe_allow_html=True)
        elif view == "Annualized":
            tr = pd.DataFrame({"VMFP (net)": trailing_returns(fund["ptf_net"]), "Benchmark": trailing_returns(fund["bench"])})
            tab = pd.DataFrame([["VMFP (net) %"] + [f"{v:.2%}".replace("%", "") for v in tr["VMFP (net)"]],
                                ["Benchmark %"] + [f"{v:.2%}".replace("%", "") for v in tr["Benchmark"]],
                                ["Difference (pp)"] + [f"{(a - b) * 100:+.2f}" for a, b in zip(tr["VMFP (net)"], tr["Benchmark"])]],
                               columns=[""] + list(tr.index))
            st.markdown(table(tab, highlight=0), unsafe_allow_html=True)
            st.markdown(f'<div class="note">Annualized compound returns to {last:%b %Y}. They differ from the arithmetic means in the risk and return table.</div>', unsafe_allow_html=True)
        else:
            cum = {}
            for y in (1, 3, 5, 10):
                n = 12 * y
                if len(fund) >= n:
                    cum[f"{y}Y"] = ((1 + fund["ptf_net"].iloc[-n:]).prod() - 1, (1 + fund["bench"].iloc[-n:]).prod() - 1)
            cum["Since start"] = ((1 + fund["ptf_net"]).prod() - 1, (1 + fund["bench"]).prod() - 1)
            tab = pd.DataFrame([["VMFP (net) %"] + [f"{a:.1%}".replace("%", "") for a, _ in cum.values()],
                                ["Benchmark %"] + [f"{b:.1%}".replace("%", "") for _, b in cum.values()]], columns=[""] + list(cum))
            st.markdown(table(tab, highlight=0), unsafe_allow_html=True)
        st.markdown('<div class="sub-title">Risk and return measures</div>', unsafe_allow_html=True)
        f1, f2, f3 = fmt_stats(fs), fmt_stats(fg), fmt_stats(bs)
        rows = [[k, f1[k], f2[k], f3[k]] for k in fs.index]
        st.markdown(table(pd.DataFrame(rows, columns=["Measure", "VMFP (net)", "VMFP (gross)", "Benchmark (VWCE)"])), unsafe_allow_html=True)
        st.markdown(f'<div class="note">Monthly simple returns in EUR, {first:%b %Y} to {last:%b %Y} ({len(fund)} months). Means ×12, volatilities ×√12; '
                    'Sharpe ratio and alpha use the 3-month Euribor; beta is not annualized; information ratio = active return / tracking error. '
                    f'Average annual rebalancing turnover {fund["turnover"].sum() / (len(fund) / 12):.2%}; annual cost drag '
                    f'{12 * (fund["ptf_gross"].mean() - fund["ptf_net"].mean()):.2%}.</div>', unsafe_allow_html=True)

    # --- Scenario builder -------------------------------------------------------------------
    if nav == "Scenario builder":
        st.markdown('<div class="section-title">Scenario builder</div>'
                    '<div class="note" style="font-size:.86rem">Change one or more assumptions. The table and chart compare your scenario with the fund rule and the benchmark over the same period. '
                    'The fund\'s own figures elsewhere on this page always use the fund rule.</div>', unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown('<div class="builder-head">Your assumptions</div>', unsafe_allow_html=True)
            r1 = st.columns(4)
            core = r1[0].slider("World equity core (VWCE)", 50, 90, step=1, format="%d%%", key="sc_core")
            value_share = r1[1].slider("Value share of the factor tilts", 0, 100, step=5, format="%d%%", key="sc_value_share")
            rebal = r1[2].selectbox("Rebalancing", list(REBALANCE_MONTHS), key="sc_rebal")
            cost = r1[3].slider("Transaction cost (bps per unit of turnover)", 0, 100, step=5, key="sc_cost")
            r2 = st.columns([1, 1, 2])
            start = r2[0].date_input("Start", min_value=FUND["start"], max_value=FUND["end"], help="Data for all three ETFs is available from January 2015.", key="sc_start")
            end = r2[1].date_input("End (exclusive)", min_value=FUND["start"], max_value=FUND["end"], key="sc_end")
            w = weights_of(core, value_share)
            r2[2].markdown(f'<div style="padding-top:1.9rem;font-size:.9rem">Resulting weights: <b>VWCE {w["VWCE.DE"]:.1%}</b> · '
                           f'<b>IS3S {w["IS3S.DE"]:.1%}</b> · <b>IS3R {w["IS3R.DE"]:.1%}</b></div>', unsafe_allow_html=True)
            st.button("Reset to fund rule", on_click=reset_scenario)
        if start >= end:
            st.error("The end date must be after the start date."); st.stop()
        if (end - start).days < 365:
            st.warning("Choose a period of at least 12 months, so the annualized measures are meaningful."); st.stop()
        try:
            d2 = load_data(start, end, DATA_CACHE_REVISION)
            sc = run(d2, core, value_share, rebal, cost)
            base = run(d2, FUND["core"], FUND["value_share"], FUND["rebal"], FUND["cost"])
        except Exception as exc:
            st.error(f"Could not calculate the scenario for these dates. Try a period inside {FUND['start']:%b %Y} to {FUND['end']:%b %Y}. ({exc})"); st.stop()
        if len(sc) < 12:
            st.warning("Choose a period of at least 12 months, so the annualized measures are meaningful."); st.stop()
        ss = perf_stats(sc["ptf_net"], sc["bench"], sc["r_f"], PERIODS)
        bb = perf_stats(base["ptf_net"], base["bench"], base["r_f"], PERIODS)
        be = perf_stats(sc["bench"], sc["bench"], sc["r_f"], PERIODS)
        be[["Alpha (annualized)", "Tracking error", "Information ratio"]] = np.nan
        pct = {"Annualized return", "Annualized volatility", "Alpha (annualized)", "Tracking error", "Max drawdown"}
        better_low = {"Annualized volatility", "Tracking error", "Max drawdown"}
        rows = []
        fb, fsx, fbe = fmt_stats(bb), fmt_stats(ss), fmt_stats(be)
        for k in ss.index:
            d = ss[k] - bb[k] if k in pct else round(ss[k], 2) - round(bb[k], 2)
            cell = signed(-d if k in better_low else d, pct=k in pct)
            if k in better_low:   # show the raw change, coloured by whether it is better
                cell = cell.replace(f"{-d * 100:+.2f}", f"{d * 100:+.2f}").replace(f"{-d:+.2f}", f"{d:+.2f}")
            rows.append([k, fb[k], fsx[k], cell, fbe[k]])
        st.markdown(table(pd.DataFrame(rows, columns=["Measure", "Fund rule", "Your scenario", "Change", "Benchmark (VWCE)"])), unsafe_allow_html=True)
        v_sc, v_base, v_be = (growth(x).iloc[-1] * 10_000 for x in (sc["ptf_net"], base["ptf_net"], sc["bench"]))
        same = (core, value_share, rebal, cost) == (FUND["core"], FUND["value_share"], FUND["rebal"], FUND["cost"])
        hint = " <i>Your assumptions currently equal the fund rule: change one above to compare.</i>" if same else ""
        st.markdown(f'<div class="plain"><b>In plain words:</b> from {sc.index[0]:%b %Y} to {sc.index[-1]:%b %Y}, €10,000 would have grown to '
                    f'<b style="color:{SCENC}">€{v_sc:,.0f}</b> with your scenario, <b style="color:{FUNDC}">€{v_base:,.0f}</b> with the fund rule '
                    f'and <b>€{v_be:,.0f}</b> in the benchmark, after costs. Your scenario\'s worst fall was {ss["Max drawdown"]:.1%} '
                    f'(fund rule {bb["Max drawdown"]:.1%}).{hint}</div>', unsafe_allow_html=True)
        st.markdown('<div class="note">Change = your scenario minus the fund rule; green is better, red is worse (for volatility, tracking error and drawdown, lower is better).</div>', unsafe_allow_html=True)
        fig = go.Figure()
        for r_, name, col, dash in [(sc["ptf_net"], "Your scenario", SCENC, None), (base["ptf_net"], "Fund rule", FUNDC, None), (sc["bench"], "Benchmark (VWCE)", BENCHC, "dot")]:
            v = growth(r_) * 10_000
            fig.add_scatter(x=v.index, y=v, name=name, line=dict(color=col, width=2, dash=dash), hovertemplate=name + ": €%{y:,.0f}<extra></extra>")
        layout(fig, 380); fig.update_yaxes(tickprefix="€", tickformat=",.0f")
        st.markdown('<div class="sub-title">Growth of hypothetical €10,000</div>', unsafe_allow_html=True)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.markdown('<div class="sub-title">Effect of the rebalancing frequency (your allocation and cost)</div>', unsafe_allow_html=True)
        rows = []
        for lab, _ in REBALANCE_MONTHS.items():
            r_ = run(d2, core, value_share, lab, cost)
            m = perf_stats(r_["ptf_net"], r_["bench"], r_["r_f"], PERIODS)
            yrs = len(r_) / 12
            rows.append([lab, f"{m['Annualized return']:.2%}", f"{m['Annualized volatility']:.2%}", f"{m['Sharpe ratio']:.2f}",
                         f"{r_['turnover'].sum() / yrs:.2%}", f"{12 * (r_['ptf_gross'].mean() - r_['ptf_net'].mean()):.2%}"])
        st.markdown(table(pd.DataFrame(rows, columns=["Rebalancing", "Return", "Volatility", "Sharpe", "Turnover / yr", "Cost drag / yr"])), unsafe_allow_html=True)

    # --- Risk -----------------------------------------------------------------------------
    if nav == "Risk":
        st.markdown('<div class="section-title">Drawdown</div>', unsafe_allow_html=True)
        dd_f, dd_b = v_fund / v_fund.cummax() - 1, v_bench / v_bench.cummax() - 1
        fig = go.Figure()
        fig.add_scatter(x=dd_f.index, y=dd_f, name="VMFP (net)", line=dict(color=FUNDC, width=1.8), fill="tozeroy", fillcolor="rgba(88,195,242,.12)")
        fig.add_scatter(x=dd_b.index, y=dd_b, name="Benchmark (VWCE)", line=dict(color=BENCHC, width=1.4))
        layout(fig, 300); fig.update_yaxes(tickformat=".0%")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        tdd = top_drawdowns(fund["ptf_net"])
        rows = [[f"{r.Peak:%b %Y}", f"{r.Trough:%b %Y}", f"{abs(r.Depth):.2%}", int(r._5),
                 f"{r.Recovered:%b %Y}" if pd.notna(r.Recovered) else "Not yet", "—" if pd.isna(r._6) else int(r._6)] for r in tdd.itertuples()]
        st.markdown('<div class="sub-title">Largest drawdowns</div>' + table(pd.DataFrame(rows, columns=["Peak", "Trough", "Fall", "Months to trough", "Recovered", "Months to recover"])), unsafe_allow_html=True)
        st.markdown('<div class="sub-title">Rolling 60-month alpha and beta</div>', unsafe_allow_html=True)
        rg = rolling_greeks(fund["ptf_net"], fund["bench"], fund["r_f"])
        fig = go.Figure()
        fig.add_scatter(x=rg.index, y=rg["alpha"], name="Alpha, annualized (left)", line=dict(color=FUNDC, width=2))
        fig.add_scatter(x=rg.index, y=rg["beta"], name="Beta (right)", yaxis="y2", line=dict(color=BENCHC, width=1.6, dash="dot"))
        layout(fig, 300)
        fig.update_layout(yaxis=dict(tickformat=".1%"), yaxis2=dict(overlaying="y", side="right", showgrid=False, tickformat=".2f"))
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.markdown(f'<div class="note">Each point uses the previous 60 months (notebook section 5.7). Alpha was negative in {(rg["alpha"] < 0).mean():.0%} of windows; '
                    f'lowest {rg["alpha"].min():.2%} ({rg["alpha"].idxmin():%b %Y}).</div>', unsafe_allow_html=True)
        st.markdown('<div class="sub-title">Key risks</div><ul class="why">'
                    '<li><b>Equity market risk.</b> The Fund holds only equities and bears the full fall of global markets.</li>'
                    '<li><b>Factor risk.</b> Value and momentum premia can be absent for years; the Fund can trail the benchmark for long periods.</li>'
                    '<li><b>Momentum crash risk.</b> Momentum can lose sharply when markets rebound after a fall.</li>'
                    '<li><b>Tracking error risk.</b> Returns will differ from the benchmark in either direction.</li>'
                    '<li><b>Concentration risk.</b> Three overlapping ETFs, with large weights in US and very large companies.</li>'
                    '<li><b>Backtest and model risk.</b> Results are hypothetical; survivorship and sample-period bias remain.</li></ul>', unsafe_allow_html=True)

    # --- Holdings ---------------------------------------------------------------------------
    if nav == "Overview":
        st.markdown('<div class="section-title">Holdings</div>', unsafe_allow_html=True)
        wf = weights_of(FUND["core"], FUND["value_share"])
        latest = {t: fund[f"w_{t}"].iloc[-1] for t in TICKERS}
        rows = [[f"<b>{NAMES[t]}</b>", ROLES[t], t, f"{TER[t]:.2%}", f"{wf[t]:.0%}", f"{latest[t]:.1%}"] for t in TICKERS]
        st.markdown(table(pd.DataFrame(rows, columns=["Name", "Role", "Ticker", "TER", "Target weight", f"Weight {last:%b %Y}"])), unsafe_allow_html=True)
        st.markdown('<div class="note">TERs from issuer factsheets (prospectus Table 2), already reflected in ETF prices. Weights drift between rebalances and are reset every December.</div>', unsafe_allow_html=True)
        st.markdown('<div class="sub-title">Target allocation</div>', unsafe_allow_html=True)
        colors = {"VWCE.DE": "#58C3F2", "IS3S.DE": "#8A91FF", "IS3R.DE": "#47D5C7"}
        segments = "".join(
            f'<div class="allocation-segment" style="width:{wf[t]:.4%}" title="{escape(ROLES[t])}: {wf[t]:.1%}"></div>'
            for t in TICKERS)
        allocation_rows = "".join(
            f'<div class="allocation-row"><div class="allocation-name"><span class="allocation-dot" style="background:{colors[t]}"></span>'
            f'{escape(ROLES[t])}<span class="allocation-symbol">{t.replace(".DE", "")}</span></div>'
            f'<div class="allocation-weight">{wf[t]:.0%}</div></div>' for t in TICKERS)
        st.markdown(
            f'<div class="allocation-card"><div class="allocation-stack" role="img" aria-label="Target weights: '
            f'VWCE {wf["VWCE.DE"]:.1%}, value {wf["IS3S.DE"]:.1%}, momentum {wf["IS3R.DE"]:.1%}">{segments}</div>'
            f'<div class="allocation-list">{allocation_rows}</div></div>', unsafe_allow_html=True)

        st.markdown('<div class="sub-title">Portfolio allocation over time</div><div class="note">Monthly weights drift between scheduled rebalances; the stacked areas sum to 100%.</div>', unsafe_allow_html=True)
        fig = go.Figure()
        area_colors = {"VWCE.DE": "rgba(88,195,242,.76)", "IS3S.DE": "rgba(138,145,255,.82)", "IS3R.DE": "rgba(71,213,199,.82)"}
        for t in TICKERS:
            target = wf[t]
            fig.add_scatter(x=fund.index, y=fund[f"w_{t}"], name=ROLES[t], mode="lines",
                            stackgroup="weights", line=dict(width=1.8, color=colors[t]), fillcolor=area_colors[t],
                            customdata=fund[f"w_{t}"] - target,
                            hovertemplate=f"%{{x|%b %Y}}<br>{ROLES[t]}: %{{y:.1%}}<br>Target: {target:.1%}<br>Difference: %{{customdata:+.1%}}<extra></extra>")
        layout(fig, 360)
        fig.update_yaxes(title="Portfolio weight", tickformat=".0%", range=[0, 1], dtick=.25)
        fig.update_xaxes(title=None, dtick="M24", tickformat="%Y")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    # --- Methodology ------------------------------------------------------------------------
    if nav == "Methodology":
        st.markdown('<div class="section-title">Methodology</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="facts">'
            '<div><div class="sub-title">Data</div><p class="objective" style="font-size:.88rem">Daily adjusted closing prices from Yahoo Finance (yfinance), '
            'taken at each month-end. Before VWCE listed in July 2019, VWRL prices rescaled to VWCE\'s level are used for the core and the benchmark. '
            'The risk-free rate is the monthly average 3-month Euribor from the ECB Data Portal.</p></div>'
            '<div><div class="sub-title">Backtest</div><p class="objective" style="font-size:.88rem">Each month the Fund earns the ETF returns weighted by the weights '
            'held at the start of the month. At the start of a scheduled rebalance month, weights reset to target using prior month-end information. '
            'Weights drift between rebalances. One-way turnover is half the sum of absolute weight changes; cost is 0.5% per unit of one-way turnover. '
            'The initial allocation is not charged.</p></div>'
            '<div><div class="sub-title">Measures</div><p class="objective" style="font-size:.88rem">Monthly simple returns; means ×12, volatilities ×√12. '
            'Sharpe ratio on excess returns over Euribor. Alpha and beta from the regression of fund on benchmark excess returns (beta not annualized). '
            'Information ratio = annualized active return / tracking error.</p></div>'
            '<div><div class="sub-title">Consistency</div><p class="objective" style="font-size:.88rem">The app uses the same data sources and backtest rules as the '
            'notebook, so with the fund rule it reproduces the figures in the prospectus. Source code: '
            '<a href="https://github.com/fm-group-ca/FM_CA_prospectus" target="_blank">github.com/fm-group-ca/FM_CA_prospectus</a>.</p></div>'
            '<div><div class="sub-title">Use of AI</div><p class="objective" style="font-size:.88rem">The app was built with AI coding assistance '
            '(Claude and OpenAI Codex), as the assignment allows. Every figure was checked against the notebook; the prospectus lists all AI use.</p></div>'
            '</div>', unsafe_allow_html=True)

    # --- Team and footer --------------------------------------------------------------------
    people = [("Lúcia", "Strategy & investor profile", "lucia.png"), ("Asia", "Asset selection & allocation", "asia.jpeg"),
              ("Pietro", "Data collection & preparation", "pietro.png"), ("Isotta", "Backtest & implementation", "isotta.png"),
              ("Martim", "Performance & risk analysis", "martim.jpeg"), ("Hajna", "App design & development", "hajna.png")]
    cards = []
    for name, role, f in people:
        p = Path(__file__).resolve().parent / "assets" / "team" / f
        mime = "image/jpeg" if p.suffix in (".jpg", ".jpeg") else "image/png"
        img = f'<img src="data:{mime};base64,{b64encode(p.read_bytes()).decode()}" alt="{name}"/>' if p.is_file() else ""
        cards.append(f'<div class="member">{img}<b>{name}</b><div class="r">{role}</div></div>')
    st.markdown('<div class="section-title">Portfolio team</div><div class="team">' + "".join(cards) + '</div>', unsafe_allow_html=True)
    st.markdown('<div class="note" style="margin-top:1.5rem;border-top:1px solid #26324A;padding-top:.8rem">Value-Momentum Factor Portfolio (VMFP) is a '
                'hypothetical fund created for the 2270 Financial Modeling course at Nova SBE (Group CA). Not investment advice. '
                'Past performance is not a reliable indicator of future results.</div>', unsafe_allow_html=True)


if __name__ == "__main__":
    main()
