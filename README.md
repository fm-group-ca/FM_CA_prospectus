# Value-Momentum Factor Portfolio (VMFP): 2270 Financial Modeling group project

Nova SBE, 2270 Financial Modeling · Moodle group: **Group CA**
Members: Lúcia, Asia, Pietro, Isotta, Martim, Hajna.

| Deliverable | Status |
|---|---|
| Colab notebook | [Open in Colab](https://colab.research.google.com/github/fm-group-ca/FM_CA_prospectus/blob/main/notebook/FM_strategy_backtest.ipynb) · data, backtest and performance sections are implemented and run end to end |
| Streamlit app | [Open the public app](https://vmfp-group-ca.streamlit.app/) · Source: [run and deployment instructions](app/README.md). |
| Prospectus | Not included in this repository snapshot. Reconcile its tables and figures to the executed notebook before submission. |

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

The notebook fetches adjusted monthly EUR ETF prices from Yahoo Finance and
3-month Euribor from the ECB Data Portal. It contains no local data-file dependency. Before
VWCE's July 2019 listing, adjusted VWRL prices are used as the FTSE All-World
history proxy. The notebook includes a row-by-row check against the app's
backtest function when run from the repository. The app follows the notebook's
turnover convention (half the sum of absolute weight changes), does not charge
the initial allocation, and deducts transaction costs from monthly simple
returns. App and notebook use identical monthly timing and performance formulas.

## Run the app locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

The strategy assumptions and sample dates are available in the collapsible
settings drawer. There are no portfolio report or dashboard downloads.

## Run the notebook in Google Colab

1. Open the Colab link above (or upload the notebook to Colab).
2. Select **Runtime > Run all**. The first setup cell installs the required packages.
3. Edit the strategy only in section 2, then rerun the notebook from the top.

Before submission, run it once in a fresh Colab session. The notebook and app
currently use annual December rebalancing, target weights of 70% VWCE, 15% value
and 15% momentum, 0.50% transaction cost per unit of one-way turnover (initial allocation not charged), and VWCE as the
benchmark. See the notebook for all conventions and data dates.

## Submission items still to complete

- Add the public app URL to the prospectus.
- Reconcile the prospectus figures with the executed notebook outputs.
- Disclose generative-AI tools, uses and verification in the prospectus.
