# fm_core.py
# Shared calculations for the notebook and the Streamlit app (owner of the app: Hajna).
# growth() and perf_stats() are identical to section 5 of the notebook, so the app
# reports the same numbers as the prospectus. If you change one, change both.
#
# The notebook backtest is kept in sync with this implementation and checks it row by row.

import numpy as np
import pandas as pd


# --- Performance -------------------------------------------------------------
def growth(r, ret_type='simple'):
    # value of 1 invested at the start; first point is exactly 1
    if ret_type == 'log':
        v = r.cumsum().apply(np.exp)
    else:
        v = (1 + r).cumprod()
    start = pd.Series([1.0], index=[r.index[0] - pd.offsets.MonthEnd(1)])   # end of the month before the first return
    return pd.concat([start, v])


def perf_stats(r, bench, r_f, periods=12, ret_type='simple'):
    # all assignment measures for one monthly return series
    r_ex, b_ex = r - r_f, bench - r_f
    beta = r_ex.cov(b_ex) / b_ex.var()
    alpha_m = r_ex.mean() - beta * b_ex.mean()
    active = r - bench
    v = growth(r, ret_type)
    return pd.Series({
        'Annualized return': periods * r.mean(),
        'Annualized volatility': np.sqrt(periods) * r.std(),
        'Sharpe ratio': (periods * r_ex.mean()) / (np.sqrt(periods) * r_ex.std()),
        'Alpha (annualized)': periods * alpha_m,
        'Beta': beta,
        'Tracking error': np.sqrt(periods) * active.std(),
        'Information ratio': (periods * active.mean()) / (np.sqrt(periods) * active.std()) if active.std() > 0 else np.nan,
        'Max drawdown': ((v.cummax() - v) / v.cummax()).max(),
    })


def backtest(asset_returns, target_weights, benchmark_returns, risk_free,
             rebalance_months=(12,), transaction_cost=0.005):
    """Monthly long-only backtest, same conventions as notebook section 4.

    Weights drift with returns during the month. At the END of each
    rebalancing month (e.g. December) the drifted weights are reset to target,
    so the next month starts at target weights (no look-ahead).
    Turnover = sum of absolute weight changes; the initial purchase from cash
    counts as 100% turnover in the first month. Cost = turnover x rate,
    charged multiplicatively: net = (1 + gross) x (1 - cost) - 1.
    """
    columns = list(target_weights)
    frame = pd.concat(
        [asset_returns[columns], benchmark_returns.rename("bench"),
         risk_free.rename("r_f")], axis=1).dropna()
    if frame.empty:
        raise ValueError("No overlapping monthly returns are available.")
    target = np.array([target_weights[c] for c in columns], dtype=float)
    if (target < 0).any() or not np.isclose(target.sum(), 1):
        raise ValueError("Target weights must be non-negative and sum to 1.")

    weights = target.copy()
    rows = []
    weight_rows = []
    for i, (date, row) in enumerate(frame.iterrows()):
        r = row[columns].to_numpy(dtype=float)
        weight_rows.append(weights.copy())             # start-of-month weights
        gross = float(np.dot(weights, r))
        if 1 + gross <= 0:
            raise ValueError("Portfolio value reached zero; cannot continue.")
        drifted = weights * (1 + r) / (1 + gross)      # weights at month-end
        turnover = 0.0
        if date.month in rebalance_months:             # rebalance at month-end
            turnover = np.abs(target - drifted).sum()
            weights = target.copy()
        else:
            weights = drifted
        if i == 0:                                     # initial purchase from cash
            turnover += target.sum()
        cost = turnover * transaction_cost
        net = (1 + gross) * (1 - cost) - 1
        rows.append((net, gross, float(row["bench"]), float(row["r_f"]),
                     turnover, cost))

    result = pd.DataFrame(rows, index=frame.index, columns=[
        "ptf_net", "ptf_gross", "bench", "r_f", "turnover", "cost"
    ])
    weight_frame = pd.DataFrame(weight_rows, index=frame.index,
                                columns=[f"w_{ticker}" for ticker in columns])
    result = result.join(weight_frame)
    return result


# --- Extra app tables (same inputs and conventions as notebook section 5) -----
def rolling_greeks(r, bench, r_f, window=60, periods=12):
    # rolling beta and annualized alpha on excess returns (notebook section 5.7)
    r_ex, b_ex = r - r_f, bench - r_f
    beta = r_ex.rolling(window).cov(b_ex) / b_ex.rolling(window).var()
    alpha = periods * (r_ex.rolling(window).mean() - beta * b_ex.rolling(window).mean())
    return pd.DataFrame({'alpha': alpha, 'beta': beta}).dropna()


def trailing_returns(r, years=(1, 3, 5, 10), periods=12):
    # annualized compound return over the last n years and since the start (factsheet style)
    out = {}
    for y in years:
        n = y * periods
        if len(r) >= n:
            out[f'{y}Y'] = (1 + r.iloc[-n:]).prod() ** (periods / n) - 1
    out['Since start'] = (1 + r).prod() ** (periods / len(r)) - 1
    return pd.Series(out)


def top_drawdowns(r, n=3):
    # largest peak-to-trough falls of the growth-of-1 series, with recovery dates
    v = growth(r)
    dd = v / v.cummax() - 1
    episodes, start = [], None
    for date, x in dd.items():
        if x < 0 and start is None:
            start = date
        if x == 0 and start is not None:
            seg = dd.loc[start:date]
            episodes.append((start, seg.idxmin(), date, seg.min()))
            start = None
    if start is not None:
        seg = dd.loc[start:]
        episodes.append((start, seg.idxmin(), None, seg.min()))
    rows = []
    for s, trough, end, depth in sorted(episodes, key=lambda e: e[3])[:n]:
        peak = dd.index[dd.index.get_loc(s) - 1]
        rows.append({'Peak': peak, 'Trough': trough, 'Recovered': end, 'Depth': depth,
                     'Months to trough': len(dd.loc[peak:trough]) - 1,
                     'Months to recover': None if end is None else len(dd.loc[trough:end]) - 1})
    return pd.DataFrame(rows)
