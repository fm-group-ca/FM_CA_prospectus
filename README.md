# Value-Momentum Factor Portfolio (VMFP)

Nova SBE, 2270 Financial Modeling. Moodle group: **Group CA**.
Members: Lúcia, Asia, Pietro, Isotta, Martim, Hajna.

A long-only portfolio of UCITS equity ETFs for a euro-area retail investor: a world equity core (`VWCE.DE`, 70%) tilted towards value (`IS3S.DE`, 15%) and momentum (`IS3R.DE`, 15%), rebalanced to target every December. Benchmark: `VWCE.DE`. Sample: February 2015 to October 2026 (141 monthly returns), in EUR.

| | |
|---|---|
| Colab notebook | [Open in Colab](https://colab.research.google.com/github/martim-srp/FM_CA_prospectus/blob/main/notebook/FM_strategy_backtest.ipynb) |
| Streamlit app | [TBC] |

## Repository layout

```
notebook/FM_strategy_backtest.ipynb   reproduces every number, table and figure in the prospectus
app/                                  Streamlit app; fm_core.py holds the functions shared with the notebook
requirements.txt                      app dependencies
```

## Run the notebook (Google Colab)

1. Click **Open in Colab** above (or upload the notebook at <https://colab.research.google.com>).
2. **Runtime > Run all.** All data comes from APIs (Yahoo Finance through `yfinance`, and the ECB Data Portal for the 3-month Euribor); there are no data files and no API keys.
3. Change the strategy only in the **Parameters** cell (section 2).
