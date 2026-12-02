"""Streamlit app: what the portfolio would have done with your money.

Run locally with:  streamlit run app.py
All settings and texts live in config.py; all calculations live in backtest.py
(the back-test functions are the same as in the group's notebook).
"""
import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

import config as cfg
from backtest import (drawdowns, equity_share, grow_savings, holding_periods, monthly_risk_free,
                      performance, port_return, rescale, to_monthly)

st.set_page_config(page_title=cfg.FUND_NAME, layout="wide")

FREQUENCIES = {"Monthly": "M", "Quarterly": "Q", "Yearly": "Y", "Never (buy and hold)": None}
DEFAULT_EQUITY = round(100 * equity_share(cfg.PORTFOLIO, cfg.BONDS))
DEFAULT_FREQ = next(k for k, v in FREQUENCIES.items() if v == cfg.REBALANCE_FREQ)
CASH = "Cash (ECB deposit rate)"
INFLATION = "Keep up with inflation"


# ---- Data (downloaded once, then kept for 12 hours) ------------------------------------
@st.cache_data(ttl=12 * 3600, show_spinner="Downloading prices from Yahoo Finance…")
def load_prices(tickers, start, end):
    return yf.download(
        tickers=list(tickers), start=start, end=end,
        auto_adjust=True, group_by="column", multi_level_index=True, progress=False,
    )["Close"]


@st.cache_data(ttl=12 * 3600, show_spinner="Downloading data from FRED…")
def load_fred(series):
    fred = pd.read_csv(
        f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}", index_col=0, parse_dates=True
    )
    return pd.to_numeric(fred[series], errors="coerce").dropna().sort_index()


all_tickers = sorted(set(cfg.PORTFOLIO).union(*cfg.BENCHMARKS.values()))
try:
    prices = load_prices(tuple(all_tickers), cfg.START_DATE, cfg.END_DATE)
    fred_rate = load_fred(cfg.RF_SERIES)
    hicp = load_fred(cfg.INFLATION_SERIES)
except Exception as error:  # Yahoo or FRED unreachable: say so instead of crashing
    st.error(f"The data could not be downloaded right now ({error}). Please try again in a few minutes.")
    st.stop()


# ---- Sidebar ------------------------------------------------------------------------
st.sidebar.header("Your investment")
initial = st.sidebar.number_input("Invested at the start (€)", min_value=0, value=cfg.DEFAULT_INITIAL, step=1000)
monthly = st.sidebar.number_input("Added every month (€)", min_value=0, value=cfg.DEFAULT_MONTHLY, step=50)
equity_pct = st.sidebar.slider(
    "Equity share (%)", min_value=0, max_value=100, value=DEFAULT_EQUITY, step=5,
    help="How much goes into the three equity ETFs; the rest goes into the bond ETF. "
         "More equity means more growth potential and larger swings.",
)
advanced = st.sidebar.expander("Advanced assumptions")
freq_label = advanced.selectbox(
    "Rebalancing", list(FREQUENCIES), index=list(FREQUENCIES).index(DEFAULT_FREQ),
    help="How often the portfolio is brought back to its target weights.",
)
cost_bps = advanced.slider(
    "Transaction cost (basis points per euro traded)", min_value=0, max_value=50,
    value=cfg.TRANSACTION_COST_BPS, step=5, help="10 basis points = 0.10% of every euro bought or sold.",
)
benchmark = advanced.selectbox(
    "Benchmark", list(cfg.BENCHMARKS),
    help="Benchmarks that hold bonds use the same equity/bond split as the portfolio.",
)
st.sidebar.caption(
    f"Default settings are the prospectus settings: {DEFAULT_EQUITY}% equity, {DEFAULT_FREQ.lower()} "
    f"rebalancing, {cfg.TRANSACTION_COST_BPS} bps costs, {list(cfg.BENCHMARKS)[0]}."
)

is_default = (equity_pct == DEFAULT_EQUITY and FREQUENCIES[freq_label] == cfg.REBALANCE_FREQ
              and cost_bps == cfg.TRANSACTION_COST_BPS and benchmark == list(cfg.BENCHMARKS)[0])
if initial + monthly == 0:
    st.warning("Enter an amount to invest on the left.")
    st.stop()


# ---- Back-test (same steps as the notebook) ----------------------------------------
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

metrics = {}
for name in monthly_returns.columns:
    b = None if name == benchmark else monthly_returns[benchmark]
    metrics[name] = performance(monthly_returns[name], monthly_rf, b, cfg.PERIODS_PER_YEAR)
metrics = pd.DataFrame(metrics).T


# ---- Savings view: cash, inflation and the investor's money ---------------------------
dates = month_end_values.index
# Cash: 100 on the start date, growing each month at the monthly risk-free rate
cash_level = pd.concat([pd.Series([100.0], index=dates[:1]), 100 * (1 + monthly_rf).cumprod()])
# Consumer prices on each month-end (the index of that month; the last known month if newer data is missing)
cpi = hicp.copy()
cpi.index = cpi.index.to_period("M")
price_level = pd.Series(cpi.reindex(dates.to_period("M")).to_numpy(), index=dates)
cpi_months_missing = int(price_level.isna().sum())
price_level = price_level.ffill()

levels = pd.DataFrame({
    "Portfolio": month_end_values["Portfolio"],
    benchmark: month_end_values[benchmark],
    CASH: cash_level,
})
money = levels.apply(lambda level: grow_savings(level, initial, monthly))
money[INFLATION] = grow_savings(price_level, initial, monthly)
invested = pd.Series(initial + monthly * np.arange(len(dates)), index=dates)
deflator = price_level.iloc[0] / price_level            # Turns euros of each date into start-date euros

price_rise = price_level.iloc[-1] / price_level.iloc[0] - 1
end = dates[-1]


# ---- Page: introduction ------------------------------------------------------------
st.title(cfg.FUND_NAME)
st.subheader(cfg.TAGLINE)
col_a, col_b, col_c = st.columns(3)
col_a.markdown(f"**The portfolio**  \n{cfg.TEXT_IDEA}")
col_b.markdown(f"**Why it matters**  \n{cfg.TEXT_WHY}")
col_c.markdown(f"**How to use this page**  \n{cfg.TEXT_HOW}")
st.caption("Historical simulation in euros, after transaction costs but before taxes and fees. "
           "Past performance is not a reliable indicator of future results; unlike cash, the capital "
           "is not guaranteed. University project, not investment advice.")

# ---- Your result ---------------------------------------------------------------------
st.header(f"Your result: {start:%b %Y} to {end:%b %Y}, €{invested.iloc[-1]:,.0f} invested")
final = money.iloc[-1]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Our portfolio", f"€{final['Portfolio']:,.0f}", f"€{final['Portfolio'] - final[CASH]:+,.0f} vs cash")
c2.metric(benchmark, f"€{final[benchmark]:,.0f}", f"€{final[benchmark] - final[CASH]:+,.0f} vs cash")
c3.metric(CASH, f"€{final[CASH]:,.0f}")
c4.metric("Needed to keep purchasing power", f"€{final[INFLATION]:,.0f}",
          f"prices rose {100 * price_rise:.0f}%", delta_color="off")

view = st.radio("Show values in", ["Euros", f"Purchasing power (euros of {start:%b %Y})"], horizontal=True)
chart = money if view == "Euros" else money.mul(deflator, axis=0)
st.line_chart(chart, x_label="", y_label="Value of your investment (€)")
if view == "Euros":
    st.caption(f"\"{INFLATION}\" shows how much you would need for your money to buy as much as when "
               "you invested it. Lines above it have beaten inflation.")
else:
    st.caption(f"Values are shown in euros of {start:%B %Y}, so inflation is removed. The inflation line is "
               "what you put in, measured the same way: lines below it have lost purchasing power, "
               "even if their euro value went up.")

st.info(f"**Purchasing power.** Consumer prices in the euro area rose {100 * price_rise:.1f}% between "
        f"{start:%B %Y} and {end:%B %Y}. €100 kept as banknotes would buy only "
        f"€{100 / (1 + price_rise):.0f} of today's goods, and even cash earning the ECB deposit rate "
        f"{'kept' if final[CASH] >= final[INFLATION] else 'did not keep'} up with prices over this period.")
if cpi_months_missing:
    st.caption(f"The latest {cpi_months_missing} month(s) of inflation data are not published yet; "
               "the last known value is used.")

# ---- Along the way -------------------------------------------------------------------
st.header("Along the way")
dd = drawdowns(values[["Portfolio", benchmark]])
nav = month_end_values["Portfolio"]
worst_12m = (nav / nav.shift(12) - 1).min()
losing_months = (monthly_returns["Portfolio"] < 0).mean()
real_return = ((nav.iloc[-1] / nav.iloc[0]) * deflator.iloc[-1]) ** (12 / (len(nav) - 1)) - 1
st.markdown(
    f"Unlike cash, the portfolio goes up and down. It lost value in **{100 * losing_months:.0f}%** of months. "
    f"Its largest fall from a previous high was **{100 * dd['Portfolio'].min():.1f}%** "
    f"(benchmark: {100 * dd[benchmark].min():.1f}%), and its worst 12 months returned "
    f"**{100 * worst_12m:.1f}%**. Over the whole period it grew by **{100 * real_return:.1f}% a year "
    f"after inflation**."
)
st.line_chart(100 * dd, x_label="", y_label="Fall from previous peak (%)")
st.caption("Daily values. 0% means the portfolio is at a new high.")

# ---- Is this typical? ----------------------------------------------------------------------
st.header("Is this typical?")
periods = holding_periods(nav, cash_level, price_level, horizons=(12, 36, 60))
st.markdown("Results depend on when you start. For every start month in the sample, this shows how "
            "often each holding period beat cash, beat inflation, or ended with a loss.")
st.bar_chart(periods.drop(columns="Number of periods"), stack=False, x_label="Holding period",
             y_label="Share of start months (%)")
st.caption("One lump sum per period. Periods overlap and the sample covers only "
           f"{len(nav) - 1} months, so the longer periods rest on few distinct market episodes. "
           "Periods counted: " + ", ".join(f"{k}: {int(v)}" for k, v in periods["Number of periods"].items()) + ".")

# ---- Performance measures (as in the prospectus) --------------------------------------------
st.header("Performance measures")
if is_default:
    st.success(f"These are the prospectus settings: the table matches {cfg.NOTEBOOK_TABLE} in the prospectus.")
else:
    st.info("You have changed the prospectus settings, so the table differs from the prospectus.")
st.dataframe(metrics.round(2), use_container_width=True)
st.caption(
    "Based on monthly returns of 100 invested at the start (no monthly additions). Returns and volatility "
    f"are annualized (× 12 and × √12). Alpha, beta and the information ratio are measured against {benchmark}; "
    f"beta is not annualized. Risk-free rate: FRED series {cfg.RF_SERIES}."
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

download = pd.concat({"Value of your investment (€)": money.round(2),
                      "Index (100 at start)": month_end_values.round(4)}, axis=1)
st.download_button("Download the monthly values (CSV)", download.to_csv().encode("utf-8"),
                   file_name="monthly_values.csv", mime="text/csv")

st.divider()
links = f" · [Source code on GitHub]({cfg.GITHUB_URL})" if cfg.GITHUB_URL else ""
st.caption(
    "Data: Yahoo Finance (dividend-adjusted ETF prices) and FRED (ECB deposit facility rate, euro-area HICP), "
    f"downloaded when the app starts. The back-test is identical to the group's notebook{links}."
)
