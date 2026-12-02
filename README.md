# ESG Balanced Portfolio: interactive back-test

A Streamlit app for the 2270 Financial Modeling group assignment. It replays 2019-2026 with real
market data to show what our ESG portfolio (US, European and Japanese ESG equity ETFs plus a euro
ESG corporate bond ETF) would have done with an investor's money.

The user chooses:

- **How much to invest**: an amount at the start and, optionally, an amount every month
- **Equity share** (0% to 100%): how much risk to take; the rest is in the bond ETF
- *Advanced*: rebalancing frequency, transaction cost and benchmark

The app shows:

- The value of the investment in euros against the benchmark, cash earning the ECB deposit rate,
  and the amount needed to keep up with inflation, also in purchasing-power terms
- How much prices rose and what that did to money kept as cash
- Falls from the previous peak, the worst 12 months and the share of losing months
- For every 1-, 3- and 5-year holding period, how often the portfolio beat cash and inflation
- The six performance measures from the prospectus, the target weights and a CSV download

**Live app:** _add the streamlit.app link here_

## Consistency with the notebook

The calculations in `backtest.py` are the same functions as in section 3 of our notebook, and
`config.py` holds the same settings. With the default settings ("These are the prospectus
settings" banner), the app's table matches the main performance table in the prospectus.

## Files

| File | What it contains |
|---|---|
| `app.py` | The Streamlit page: controls, charts and tables |
| `backtest.py` | The back-test and performance functions (same as the notebook) |
| `config.py` | All settings and texts: ETFs, weights, benchmarks, dates, costs, data series, intro texts |
| `requirements.txt` | Python packages the app needs |

## Run it on your own computer

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app opens in your browser at http://localhost:8501. Prices come from Yahoo Finance
(`yfinance`); the risk-free rate and euro-area inflation (HICP) come from FRED, both downloaded when the app starts; there are
no data files.

## Deploy on Streamlit Community Cloud

1. Put these files in a **public** GitHub repository (on github.com: *New repository*, then *Add file → Upload files*).
2. Go to https://share.streamlit.io, sign in with GitHub and choose **Create app → Deploy a public app from GitHub**.
3. Select the repository, branch `main` and main file `app.py`. Under *Advanced settings*, choose Python 3.12.
4. Click **Deploy** and wait a few minutes. Copy the `.streamlit.app` link into this README,
   into `GITHUB_URL`/the notebook/the prospectus as needed, and test it in a private browser window.

Every new commit to GitHub redeploys the app automatically.

## When the notebook changes

Change the same values in `config.py` (weights, benchmarks, dates, costs, risk-free series).
If a function in the notebook's section 3 changes, copy it into `backtest.py`. Then check that
the app, at its default settings, still shows the same numbers as the notebook.

## Notes

- Downloads are kept for 12 hours, so Yahoo Finance is not called on every click. If Yahoo
  refuses the download (it sometimes limits shared cloud servers), the app shows a message;
  wait a few minutes, or use *Manage app → Reboot* on Streamlit Cloud.
- Apps on Streamlit Community Cloud go to sleep after a period without visitors. Anyone can wake
  the app with the button on its page; it takes about a minute.
- Generative AI (Claude) was used to help write this app's code. The group checked it by comparing
  the app's default results with the notebook.
- Past performance is not a reliable indicator of future results. University project, not investment advice.
