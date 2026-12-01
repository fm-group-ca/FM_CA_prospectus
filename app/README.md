# Streamlit portfolio strategy app

Public app: https://vmfp-group-ca.streamlit.app/

The app presents the Group CA Value-Momentum Factor Portfolio (VMFP) as a fund
page: key figures against the benchmark, an overview with key facts and holdings,
performance (calendar-year, annualized and cumulative returns, risk and return
measures), risk (drawdowns, rolling alpha and beta, key risks) and methodology.
The **Scenario builder** lets the user change the core weight, the split between
the value and momentum tilts, the rebalancing frequency, the transaction cost and
the sample dates, and compares the result with the fund rule (70% VWCE, 15% IS3S,
15% IS3R, annual December rebalancing, 0.5% cost) and the benchmark. With the
fund rule the app reproduces the notebook and Table 4 of the prospectus.

## Run locally

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

The app retrieves adjusted monthly EUR ETF prices from Yahoo Finance and the
3-month Euribor from the public ECB Data Portal SDMX API. No API key or
separate data file is required. Before VWCE's listing, VWRL adjusted prices
proxy the FTSE All-World core and benchmark. A network connection is required.
The app labels the latest available Euribor observation and carries that value
forward only if the selected sample extends beyond the source data.

## Deploy on Streamlit Community Cloud

1. Push this repository to GitHub.
2. Create an app from the repository and select `app/streamlit_app.py`.
3. Add the public app URL to the repository README, notebook and prospectus.

## Calculation conventions

- The default target weights are VWCE 70%, value 15%, momentum 15%. Controls
  maintain long-only weights summing to 100%.
- Before VWCE history begins, adjusted VWRL prices proxy for the world-equity
  core and benchmark.
- Weights drift between scheduled rebalances. At the start of each scheduled
  rebalance month (December by default), they are reset to target using prior
  month-end information. Returns use start-of-month weights and avoid look-ahead.
- One-way turnover is half the sum of absolute weight changes. The default
  cost is 0.5% per unit of one-way turnover; the initial allocation is not
  charged.
- Yahoo monthly adjusted prices are resampled to calendar month-end, as in the
  notebook. Before VWCE lists, adjusted VWRL monthly prices fill the core and
  benchmark history; observed VWCE prices take over once available.
- Returns are monthly simple returns. Means are annualized by 12, volatility
  by the square root of 12, and beta is not annualized.
- Measures include return, volatility, Sharpe ratio, alpha, beta, tracking
  error, information ratio and maximum drawdown. Charts include calendar-year
  returns, drawdowns and allocation paths.
- The notebook reproduces the app's backtest row by row when run from this
  repository.
