"""Settings for the app.

These must match the settings in the group's notebook. If the notebook changes
(weights, benchmarks, dates, costs), change the same values here and nothing else.
"""

# ---- Fund ----------------------------------------------------------------------
FUND_NAME = "ESG Balanced Portfolio"          # Replace with the fund name used in the prospectus
NOTEBOOK_TABLE = "the main performance table"  # e.g. "Table 2", to tell users where to compare

# ---- Sample (same as the notebook) ------------------------------------------------
START_DATE = "2019-06-28"     # Back-test start: 100 invested at this day's close
END_DATE = "2026-11-01"       # Excluded by yfinance: the last price is the trading day before

# ---- ETFs ------------------------------------------------------------------------
ETF_NAMES = {
    "SUAS.MI": "iShares MSCI USA SRI UCITS ETF",
    "IESE.MI": "iShares MSCI Europe SRI UCITS ETF",
    "SUJP.MI": "iShares MSCI Japan SRI UCITS ETF",
    "SUOE.MI": "iShares € Corp Bond ESG SRI UCITS ETF",
    "SUSW.MI": "iShares MSCI World SRI UCITS ETF",
    "CSSPX.MI": "iShares Core S&P 500 UCITS ETF",
    "SWDA.MI": "iShares Core MSCI World UCITS ETF",
}
BONDS = ["SUOE.MI"]           # Tickers that count as bonds when the equity/bond split changes

# ---- Portfolio and benchmarks (weights add up to 1) ---------------------------------
PORTFOLIO = {"SUAS.MI": 0.2, "IESE.MI": 0.2, "SUJP.MI": 0.2, "SUOE.MI": 0.4}

# The first benchmark is the default. Benchmarks that hold a bond ETF follow the
# equity/bond split the user chooses; pure equity benchmarks stay as they are.
BENCHMARKS = {
    "ESG benchmark (MSCI World SRI + bonds)": {"SUSW.MI": 0.6, "SUOE.MI": 0.4},
    "S&P 500": {"CSSPX.MI": 1.0},
    "MSCI World": {"SWDA.MI": 1.0},
}

# ---- Implementation defaults (same as the notebook) --------------------------------
INITIAL_INVESTMENT = 100
TRANSACTION_COST_BPS = 10     # Basis points per euro bought or sold
REBALANCE_FREQ = "Q"          # "M", "Q", "Y" or None
RF_SERIES = "ECBDFR"          # FRED series for the risk-free rate (annual %)
PERIODS_PER_YEAR = 12         # Performance is measured on monthly returns

# ---- Links shown in the app (fill in once they exist) --------------------------------
GITHUB_URL = ""               # e.g. "https://github.com/your-group/fm-prospectus-app"
