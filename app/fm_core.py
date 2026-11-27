# fm_core.py
# Shared calculations for the notebook and the Streamlit app (owner of the app: Hajna).
# growth() and perf_stats() are identical to section 5 of the notebook, so the app
# reports the same numbers as the prospectus. If you change one, change both.
#
# TODO (Hajna, with Pietro and Isotta): add the data download and backtest functions
# here once sections 3 and 4 of the notebook are written, as exact copies of the
# notebook code.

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
