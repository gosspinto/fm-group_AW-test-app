"""Settings and texts for the app.

The numbers must match the group's notebook. If the notebook changes (weights, benchmarks,
dates, costs, sensitivity inputs), change the same values here and nothing else.
"""

# ---- Brand -----------------------------------------------------------------------
FIRM_NAME = "Alvorada Investments"            # Fictional firm name: replace with your group's choice
FUND_NAME = "ESG Balanced Portfolio"          # Must match the prospectus
TAGLINE = "Invest in companies leading on sustainability, without betting on a single region."
NOTEBOOK_TABLE = "the main performance table"  # e.g. "Table 2", where users can compare the numbers

# ---- Introduction texts (three cards at the top of the page) -----------------------------
INTRO_CARDS = [
    ("Why ESG matters",
     "Environmental, social and governance risks (climate rules, controversies, weak oversight) can "
     "turn into financial losses. Choosing companies that manage them well aligns your savings with "
     "your values and avoids businesses many investors do not want to own."),
    ("How companies are selected",
     "Each equity ETF tracks an MSCI SRI index: only the best-rated companies on ESG within each "
     "sector, about a quarter of the market, with sector weights kept close to the market's. "
     "Activities such as controversial weapons, civilian firearms and thermal coal are excluded. "
     "The bonds follow the Bloomberg MSCI Euro Corporate ESG SRI index."),
    ("How the portfolio works",
     "60% in equities, split equally between the US, Europe and Japan, and 40% in euro corporate "
     "bonds. Every quarter the weights are reset, so gains are taken from what has risen and no "
     "single region or asset class comes to dominate."),
]

# ---- Sample (same as the notebook) ------------------------------------------------
START_DATE = "2019-06-28"     # Back-test start: the investment date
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
EQUITY = ["SUAS.MI", "IESE.MI", "SUJP.MI"]   # The portfolio's equity ETFs
BONDS = ["SUOE.MI"]                         # Tickers that count as bonds when the equity share changes

# ---- Portfolio and benchmarks (weights add up to 1) ---------------------------------
PORTFOLIO = {"SUAS.MI": 0.2, "IESE.MI": 0.2, "SUJP.MI": 0.2, "SUOE.MI": 0.4}

# The first benchmark is the default. Benchmarks that hold a bond ETF follow the
# equity share the user chooses; pure equity benchmarks stay as they are.
BENCHMARKS = {
    "60/40 ESG benchmark": {"SUSW.MI": 0.6, "SUOE.MI": 0.4},
    "S&P 500": {"CSSPX.MI": 1.0},
    "MSCI World": {"SWDA.MI": 1.0},
}

# ---- Implementation defaults (same as the notebook) --------------------------------
INITIAL_INVESTMENT = 100      # Scale of the back-test index (100 at the start)
DEFAULT_AMOUNT = 10_000       # Euros invested in the "Your investment" box
TRANSACTION_COST_BPS = 10     # Basis points per euro bought or sold
REBALANCE_FREQ = "Q"          # "M", "Q", "Y" or None
RF_SERIES = "ECBDFR"          # FRED: ECB deposit facility rate (annual %); also used for "cash"
INFLATION_SERIES = "CP0000EZ19M086NEST"  # FRED: euro-area consumer prices (HICP), monthly index
PERIODS_PER_YEAR = 12         # Performance is measured on monthly returns

# ---- Alternative equity weightings (same as Part B of the notebook) --------------------
TRAINING_DAYS = 252           # Daily returns used to estimate the GMV weights (about one year)
GRID_STEP = 0.05              # GMV splits the equity part in steps of 5%
FUNDAMENTALS_DATE = "2020-01-13"   # Damodaran January 2020 data
MARKET_CAPS = {"SUAS.MI": 33887.561, "IESE.MI": 16467.934, "SUJP.MI": 6162.898}   # USD billions
PRICE_TO_BOOK = {"SUAS.MI": 3.213847, "IESE.MI": 1.728242, "SUJP.MI": 1.181192}

# ---- Links shown in the app (fill in once they exist) --------------------------------
GITHUB_URL = ""               # e.g. "https://github.com/your-group/fm-prospectus-app"
