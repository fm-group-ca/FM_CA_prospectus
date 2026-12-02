# Value-Momentum Factor Portfolio (VMFP): 2270 Financial Modeling group project

Nova SBE, 2270 Financial Modeling · Moodle group: **Group CA**
Members: Lúcia, Asia, Pietro, Isotta, Martim, Hajna.

| Deliverable | Status |
|---|---|
| Colab notebook | [Open in Colab](https://colab.research.google.com/github/fm-group-ca/FM_CA_prospectus/blob/main/notebook/FM_strategy_backtest.ipynb) · the final submitted notebook; reproduces every number, table and figure in the prospectus |
| Streamlit app | [Open the public app](https://vmfp-group-ca.streamlit.app/) · Source: [run and deployment instructions](app/README.md). |
| Prospectus | Submitted on Moodle (PDF); not included in this repository. |

## Team responsibilities

| Part | Owner | Location |
|---|---|---|
| Strategy and investor profile | Lúcia | Prospectus |
| Asset selection and allocation | Asia | Prospectus; notebook parameters |
| Data collection and preparation | Pietro | Notebook section 3 |
| Backtest | Isotta | Notebook section 4 |
| Performance and risk analysis | Martim | Notebook section 5 |
| Streamlit app and deployment | Hajna | `app/` |

## Repository layout

```
notebook/FM_strategy_backtest.ipynb   end-to-end data, backtest and analysis
app/                                  Streamlit app and shared calculation functions
requirements.txt                      app dependencies
```

The notebook fetches daily adjusted EUR ETF prices from Yahoo Finance (kept at
each month-end) and 3-month Euribor from the ECB Data Portal. It contains no local data-file dependency. Before
VWCE's July 2019 listing, adjusted VWRL prices (rescaled to VWCE's level) are
used as the FTSE All-World history proxy. With the fund rule, the app uses the
same data steps and backtest conventions and gives the same results.

## Run the app locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

The strategy assumptions and sample dates can be changed in the **Scenario builder**.

## Run the notebook in Google Colab

1. Open the Colab link above (or upload the notebook to Colab).
2. Select **Runtime > Run all**. The first setup cell installs the required packages.
3. Edit the strategy only in section 2, then rerun the notebook from the top.

Before submission, run it once in a fresh Colab session. The notebook and app
currently use annual December rebalancing, target weights of 70% VWCE, 15% value
and 15% momentum, 0.50% transaction cost per unit of turnover (initial purchase charged), and VWCE as the
benchmark. See the notebook for all conventions and data dates.
