# [FUND NAME]: 2270 Financial Modeling group project

Nova SBE, 2270 Financial Modeling. Moodle group: **Group CA**.
Members: Lúcia, Asia, Pietro, Isotta, Martim, Hajna.

> **Status: skeleton.** Each part has an owner and a TODO in the notebook.

| | |
|---|---|
| Colab notebook | [Open in Colab](https://colab.research.google.com/github/martim-srp/FM_CA_prospectus/blob/main/notebook/FM_strategy_backtest.ipynb) |
| Streamlit app | [APP URL] |

## Who does what

| part | owner | where |
|---|---|---|
| Strategy and clientele | Lúcia | prospectus |
| Asset selection and allocation | Asia | prospectus; notebook section 2 (parameters) |
| Data collection and preparation | Pietro | notebook section 3 |
| Backtesting | Isotta | notebook section 4 |
| Performance and risk analysis | Martim | notebook section 5 |
| Streamlit app and deployment | Hajna | `app/` |

## Repository layout

```
notebook/FM_strategy_backtest.ipynb   the notebook: reproduces every number, table and figure in the prospectus
app/                                  Streamlit app (optional +2); fm_core.py holds functions shared with the notebook
requirements.txt                      app dependencies
docs/AI_use_log.md                    generative-AI use log (required disclosure)
```

## Run the notebook (Google Colab)

1. Click **Open in Colab** above (or upload the notebook at <https://colab.research.google.com>).
2. Optional: paste your own free FRED API key into `fred_api_key` in section 2.
3. **Runtime > Run all.** All data comes from APIs (Yahoo Finance, FRED); there are no data files.
4. Change the strategy only in the **Parameters** cell (section 2).

Before submitting: run it once in a **fresh** Colab session (Runtime > Disconnect and delete runtime, then Run all).

## Working together

- Edit only your own section of the notebook, and save back to GitHub from Colab (File > Save a copy in GitHub) with a short commit message.
- The interface between sections is fixed: section 3 delivers `prices` and `rf`, section 4 delivers `rets` (columns `ptf_net`, `ptf_gross`, `bench`, `r_f`, monthly decimals), section 5 computes the measures.
- Log every use of generative AI in `docs/AI_use_log.md`.
