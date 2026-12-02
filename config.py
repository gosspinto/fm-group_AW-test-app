"""Settings for the app.

These must match the settings in the group's notebook. If the notebook changes
(weights, benchmarks, dates, costs), change the same values here and nothing else.
"""

# ---- Fund ----------------------------------------------------------------------
FUND_NAME = "ESG Balanced Portfolio"          # Replace with the fund name used in the prospectus
NOTEBOOK_TABLE = "the main performance table"  # e.g. "Table 2", to tell users where to compare

# Short texts at the top of the app (edit freely to match the prospectus)
TAGLINE = "What would your money have done in a balanced, ESG-screened portfolio?"
TEXT_IDEA = ("Four ESG-screened ETFs: large companies in the US, Europe and Japan, split equally, plus "
             "euro corporate bonds. The weights are reset every quarter, so no single region or "
             "asset class takes over.")
TEXT_WHY = ("Inflation quietly erodes savings left in cash. This portfolio aims to grow and protect "
            "purchasing power over the long run, with less dependence on any one country than a "
            "world index has.")
TEXT_HOW = ("On the left, choose how much you would have invested, whether you add money every month "
            "and how much of it goes into equities. The app replays 2019-2026 with real market data.")

# Starting values of the "Your investment" inputs
DEFAULT_INITIAL = 10_000      # Euros invested at the start
DEFAULT_MONTHLY = 0           # Euros added at the end of every month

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
RF_SERIES = "ECBDFR"          # FRED series for the risk-free rate (annual %); also used for "cash"
INFLATION_SERIES = "CP0000EZ19M086NEST"  # FRED: euro-area consumer prices (HICP), monthly index
PERIODS_PER_YEAR = 12         # Performance is measured on monthly returns

# ---- Links shown in the app (fill in once they exist) --------------------------------
GITHUB_URL = ""               # e.g. "https://github.com/your-group/fm-prospectus-app"
