# ESG Balanced Portfolio: interactive back-test

A Streamlit app for the 2270 Financial Modeling group assignment. It back-tests our ESG portfolio
(US, European and Japanese ESG equity ETFs plus a euro ESG corporate bond ETF) and lets the user
change the main assumptions:

- **Equity share** (0% to 100%): how much risk the investor takes; the rest is in the bond ETF
- **Rebalancing** frequency: monthly, quarterly, yearly or never
- **Transaction cost** per euro traded
- **Benchmark**: ESG benchmark (MSCI World SRI + bonds), S&P 500 or MSCI World

For each choice it shows the cumulative performance against the benchmark (both starting at 1),
the six performance measures from the prospectus, and the target weights.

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
| `config.py` | All settings: ETFs, weights, benchmarks, dates, costs, risk-free series |
| `requirements.txt` | Python packages the app needs |

## Run it on your own computer

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app opens in your browser at http://localhost:8501. Prices come from Yahoo Finance
(`yfinance`) and the risk-free rate from FRED, both downloaded when the app starts; there are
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
