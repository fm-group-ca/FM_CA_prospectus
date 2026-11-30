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
    start = pd.Series([1.0], index=[r.index[0] - pd.offsets.MonthBegin(1)])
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
    """Monthly long-only backtest; weights drift between scheduled rebalances.

    Rebalance trades are made at the start of the month, using the prior
    month's close. Turnover is one-way (half the sum of absolute weight
    changes); costs are charged against that month's portfolio return.
    Initial allocation is not charged.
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
    for date, row in frame.iterrows():
        turnover = 0.0
        if date.month in rebalance_months and len(rows):
            turnover = 0.5 * np.abs(target - weights).sum()
            weights = target.copy()
        gross = float(np.dot(weights, row[columns].to_numpy(dtype=float)))
        cost = turnover * transaction_cost
        weight_rows.append(weights.copy())
        rows.append((gross - cost, gross, float(row["bench"]),
                     float(row["r_f"]), turnover, cost))
        denominator = 1 + gross
        if denominator <= 0:
            raise ValueError("Portfolio value reached zero; cannot continue.")
        weights = weights * (1 + row[columns].to_numpy(dtype=float)) / denominator

    result = pd.DataFrame(rows, index=frame.index, columns=[
        "ptf_net", "ptf_gross", "bench", "r_f", "turnover", "cost"
    ])
    weight_frame = pd.DataFrame(weight_rows, index=frame.index,
                                columns=[f"w_{ticker}" for ticker in columns])
    result = result.join(weight_frame)
    return result
