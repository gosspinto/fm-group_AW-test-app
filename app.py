"""Streamlit app: explore the portfolio under different assumptions.

Run locally with:  streamlit run app.py
All settings live in config.py; all calculations live in backtest.py (same as the notebook).
"""
import pandas as pd
import streamlit as st
import yfinance as yf

import config as cfg
from backtest import equity_share, monthly_risk_free, performance, port_return, rescale, to_monthly

st.set_page_config(page_title=cfg.FUND_NAME, layout="wide")

FREQUENCIES = {"Monthly": "M", "Quarterly": "Q", "Yearly": "Y", "Never (buy and hold)": None}
DEFAULT_EQUITY = round(100 * equity_share(cfg.PORTFOLIO, cfg.BONDS))
DEFAULT_FREQ = next(k for k, v in FREQUENCIES.items() if v == cfg.REBALANCE_FREQ)


# ---- Data (downloaded once, then kept for 12 hours) ------------------------------------
@st.cache_data(ttl=12 * 3600, show_spinner="Downloading prices from Yahoo Finance…")
def load_prices(tickers, start, end):
    return yf.download(
        tickers=list(tickers), start=start, end=end,
        auto_adjust=True, group_by="column", multi_level_index=True, progress=False,
    )["Close"]


@st.cache_data(ttl=12 * 3600, show_spinner="Downloading the risk-free rate from FRED…")
def load_risk_free(series):
    fred = pd.read_csv(
        f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}", index_col=0, parse_dates=True
    )
    return fred[series].dropna().sort_index()


all_tickers = sorted(set(cfg.PORTFOLIO).union(*cfg.BENCHMARKS.values()))
try:
    prices = load_prices(tuple(all_tickers), cfg.START_DATE, cfg.END_DATE)
    fred_rate = load_risk_free(cfg.RF_SERIES)
except Exception as error:  # Yahoo or FRED unreachable: say so instead of crashing
    st.error(f"The data could not be downloaded right now ({error}). Please try again in a few minutes.")
    st.stop()


# ---- Sidebar: the assumptions the user can change ------------------------------------
st.sidebar.header("Your assumptions")
equity_pct = st.sidebar.slider(
    "Equity share (%)", min_value=0, max_value=100, value=DEFAULT_EQUITY, step=5,
    help="How much of the portfolio is in equities; the rest is in the bond ETF. "
         "Higher means more growth potential and larger swings.",
)
freq_label = st.sidebar.selectbox(
    "Rebalancing", list(FREQUENCIES), index=list(FREQUENCIES).index(DEFAULT_FREQ),
    help="How often the portfolio is brought back to its target weights.",
)
cost_bps = st.sidebar.slider(
    "Transaction cost (basis points per euro traded)", min_value=0, max_value=50,
    value=cfg.TRANSACTION_COST_BPS, step=5, help="10 basis points = 0.10% of every euro bought or sold.",
)
benchmark = st.sidebar.selectbox(
    "Benchmark", list(cfg.BENCHMARKS),
    help="Benchmarks that hold bonds use the same equity/bond split as the portfolio.",
)
st.sidebar.caption(
    f"Sample: {cfg.START_DATE} to the last trading day before {cfg.END_DATE}. "
    "Equity regions keep their relative weights when the equity share changes."
)

is_default = (equity_pct == DEFAULT_EQUITY and FREQUENCIES[freq_label] == cfg.REBALANCE_FREQ
              and cost_bps == cfg.TRANSACTION_COST_BPS and benchmark == list(cfg.BENCHMARKS)[0])


# ---- Calculations (same steps as the notebook) ------------------------------------------
port_weights = rescale(cfg.PORTFOLIO, equity_pct / 100, cfg.BONDS)
bench_weights = rescale(cfg.BENCHMARKS[benchmark], equity_pct / 100, cfg.BONDS)

# Keep only days on which every ETF of the portfolio and of this benchmark has a price.
used = list(dict.fromkeys(list(cfg.PORTFOLIO) + list(cfg.BENCHMARKS[benchmark])))
main_prices = prices[used].dropna()
start = main_prices.index[0]                          # Investment date
returns = main_prices.pct_change().dropna()

freq = FREQUENCIES[freq_label]
cost = cost_bps / 10_000
values = pd.DataFrame({
    "Portfolio": port_return(returns, port_weights, cfg.INITIAL_INVESTMENT, freq, cost),
    "Portfolio before costs": port_return(returns, port_weights, cfg.INITIAL_INVESTMENT, freq, 0.0),
    benchmark: port_return(returns, bench_weights, cfg.INITIAL_INVESTMENT, freq, cost),
})
values.loc[start] = cfg.INITIAL_INVESTMENT
values = values.sort_index()

month_end_values, monthly_returns = to_monthly(values)
monthly_rf = monthly_risk_free(month_end_values.index, fred_rate).reindex(monthly_returns.index)
growth = month_end_values / cfg.INITIAL_INVESTMENT

metrics = {}
for name in monthly_returns.columns:
    b = None if name == benchmark else monthly_returns[benchmark]
    metrics[name] = performance(monthly_returns[name], monthly_rf, b, cfg.PERIODS_PER_YEAR)
metrics = pd.DataFrame(metrics).T


# ---- Page ---------------------------------------------------------------------------
st.title(cfg.FUND_NAME)
st.markdown(
    "A balanced portfolio of ESG-screened ETFs: US, European and Japanese equities plus euro corporate bonds, "
    "rebalanced to fixed target weights. Change the assumptions on the left to see how the back-test responds."
)

if is_default:
    st.success(f"These are the prospectus settings: the figures match {cfg.NOTEBOOK_TABLE} in the prospectus.")
else:
    st.info(
        f"You have changed the prospectus settings ({DEFAULT_EQUITY}% equity, {DEFAULT_FREQ.lower()} "
        f"rebalancing, {cfg.TRANSACTION_COST_BPS} bps costs, {list(cfg.BENCHMARKS)[0]})."
    )

if port_weights == bench_weights or monthly_returns["Portfolio"].equals(monthly_returns[benchmark]):
    st.warning("At this equity share the portfolio and the benchmark hold the same ETFs in the same "
               "proportions, so their results are identical. Choose another benchmark or equity share.")

p, bm = metrics.loc["Portfolio"], metrics.loc[benchmark]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Average return (p.a.)", f"{p['Average return (%)']:.2f}%",
          f"{p['Average return (%)'] - bm['Average return (%)']:+.2f} pp vs benchmark")
c2.metric("Volatility (p.a.)", f"{p['Volatility (%)']:.2f}%",
          f"{p['Volatility (%)'] - bm['Volatility (%)']:+.2f} pp vs benchmark", delta_color="inverse")
c3.metric("Sharpe ratio", f"{p['Sharpe ratio']:.2f}", f"{p['Sharpe ratio'] - bm['Sharpe ratio']:+.2f} vs benchmark")
c4.metric("Final value of 100", f"{100 * growth['Portfolio'].iloc[-1]:.0f}",
          f"{100 * (growth['Portfolio'].iloc[-1] - growth[benchmark].iloc[-1]):+.0f} vs benchmark")

st.subheader("Cumulative performance")
st.line_chart(growth[["Portfolio", benchmark]], x_label="Month", y_label="Growth of 1")
st.caption("Both lines start at 1 on the investment date. Monthly values, net of transaction costs.")

st.subheader("Performance measures")
st.dataframe(metrics.round(2), use_container_width=True)
st.caption(
    "Returns and volatility are annualized from monthly returns (× 12 and × √12). "
    f"Alpha, beta and the information ratio are measured against {benchmark}; beta is not annualized. "
    f"The risk-free rate is FRED series {cfg.RF_SERIES}."
)

with st.expander("What do these measures mean?"):
    st.markdown(
        "- **Average return**: the average yearly gain.\n"
        "- **Volatility**: how much returns swing; higher means larger temporary losses are likely.\n"
        "- **Sharpe ratio**: return above the risk-free rate per unit of volatility. Higher is better.\n"
        "- **Alpha**: return left after accounting for the benchmark exposure (beta).\n"
        "- **Beta**: how much the portfolio tends to move when the benchmark moves 1%.\n"
        "- **Information ratio**: average return above the benchmark per unit of tracking error; "
        "it shows how consistently the portfolio beats (or trails) the benchmark."
    )

st.subheader("Target weights")
weights_table = pd.DataFrame({"Portfolio": port_weights, benchmark: bench_weights}).fillna(0)
weights_table.index = [f"{t} · {cfg.ETF_NAMES.get(t, t)}" for t in weights_table.index]
st.dataframe((100 * weights_table).round(1).astype(str) + "%", use_container_width=True)

st.divider()
links = f" · [Source code on GitHub]({cfg.GITHUB_URL})" if cfg.GITHUB_URL else ""
st.caption(
    "Data: Yahoo Finance (dividend-adjusted closing prices) and FRED, downloaded when the app starts. "
    f"Calculations are identical to the group's notebook{links}. "
    "Past performance is not a reliable indicator of future results. This is a university project, not investment advice."
)
