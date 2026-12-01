# Streamlit portfolio strategy app

Public app: https://vmfp-group-ca.streamlit.app/

The app explores the Group CA Value–Momentum Factor Portfolio using the
notebook's default holdings: 70% VWCE, 15% value and 15% momentum. The **Personalize** button opens the side drawer for allocation, rebalance, transaction-cost
and sample-date controls. The main page begins with the six-person team. Tabs
cover performance, allocation exploration, risk, portfolio holdings, and
strategy/methodology. Hover explanations remain on relevant financial terms;
there are no information glyphs or report-download features.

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
- Weights drift between scheduled rebalances; at the end of each scheduled
  month (December by default) they are reset to target, so the next month
  starts at target weights. Turnover is the sum of absolute weight changes.
  The default cost is 0.5% per unit of turnover; the initial purchase from
  cash (100% turnover) is charged in the first month.
- Prices are daily adjusted closes resampled to month-end. Before VWCE lists,
  VWRL prices rescaled to VWCE's level at its first month-end are used.
- Returns are monthly simple returns. Means are annualized by 12, volatility
  by the square root of 12, and beta is not annualized.
- Measures include return, volatility, Sharpe ratio, alpha, beta, tracking
  error, information ratio and maximum drawdown. Charts include calendar-year
  returns, drawdowns and allocation paths.
- The notebook reproduces the app's backtest row by row when run from this
  repository.
