"""Streamlit app: the ESG Balanced Portfolio, replayed with real market data.

Run locally with:  streamlit run app.py
Settings and texts live in config.py; calculations live in backtest.py (the back-test
functions are the same as in the group's notebook); colours live in .streamlit/config.toml.
"""
import altair as alt
import pandas as pd
import streamlit as st
import yfinance as yf

import config as cfg
from backtest import (drawdowns, equity_share, gmv_grid, holding_periods, monthly_risk_free,
                      performance, port_return, rescale, split_equity, test_start_date, to_monthly)

st.set_page_config(page_title=f"{cfg.FUND_NAME} · {cfg.FIRM_NAME}", page_icon="🌿", layout="wide")

# ---- Look and feel ---------------------------------------------------------------------
GREEN, DEEP, TEAL, SAND, SLATE, RED = "#1F6B52", "#123D30", "#3A9C82", "#C8A45E", "#7C8B95", "#B5493F"
st.markdown(f"""
<style>
.block-container {{padding-top: 2rem; max-width: 1200px;}}
.hero {{background: linear-gradient(135deg, {DEEP} 0%, {GREEN} 60%, {TEAL} 100%); color: #fff;
        border-radius: 14px; padding: 30px 34px; margin-bottom: 20px;}}
.hero .firm {{font-size: .8rem; letter-spacing: .16em; text-transform: uppercase; opacity: .85; font-weight: 600;}}
.hero .title {{font-size: 2.4rem; font-weight: 700; line-height: 1.15; margin: .35rem 0 .5rem 0;}}
.hero .tagline {{font-size: 1.08rem; opacity: .93; max-width: 62ch;}}
.hero .pill {{display: inline-block; background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.28);
              border-radius: 999px; padding: 3px 12px; font-size: .78rem; margin: 14px 6px 0 0;}}
.card {{background: #F2F6F3; border-radius: 12px; padding: 18px 20px; height: 100%; border-top: 4px solid {GREEN};}}
.card h4 {{margin: 0 0 .45rem 0; color: {DEEP}; font-size: 1.02rem;}}
.card p {{margin: 0; font-size: .92rem; line-height: 1.55; color: #33444D;}}
.label {{color: {GREEN}; font-size: .76rem; letter-spacing: .14em; text-transform: uppercase;
         font-weight: 700; margin: 2.2rem 0 .1rem 0;}}
div[data-testid="stMetric"] {{background: #FFFFFF; border: 1px solid #DCE5E0; border-left: 5px solid {GREEN};
                               border-radius: 10px; padding: 12px 16px;}}
.note {{color: #5B6B75; font-size: .85rem;}}
.footer {{color: #6B7A83; font-size: .8rem; border-top: 1px solid #DCE5E0; padding-top: 14px; margin-top: 34px;}}
</style>
""", unsafe_allow_html=True)


def section(label, title):
    """Small coloured label above a section title."""
    st.markdown(f'<div class="label">{label}</div>', unsafe_allow_html=True)
    st.subheader(title)


def line_chart(df, colors, y_title, fmt, dashed=()):
    """Branded line chart: one line per column of `df`, dates on the x-axis."""
    long = df.reset_index(names="Date").melt("Date", var_name="Series", value_name="Value")
    encoding = dict(
        x=alt.X("Date:T", title=None, axis=alt.Axis(format="%Y", grid=False)),
        y=alt.Y("Value:Q", title=y_title, axis=alt.Axis(format=fmt)),
        color=alt.Color("Series:N", scale=alt.Scale(domain=list(df.columns), range=colors),
                        legend=alt.Legend(orient="bottom", title=None)),
        tooltip=[alt.Tooltip("Date:T", format="%d %b %Y"), alt.Tooltip("Series:N"),
                 alt.Tooltip("Value:Q", format=fmt)],
    )
    if dashed:
        encoding["strokeDash"] = alt.condition(
            alt.FieldOneOfPredicate(field="Series", oneOf=list(dashed)), alt.value([6, 4]), alt.value([1, 0]))
    return alt.Chart(long).mark_line(strokeWidth=2.4).encode(**encoding).properties(height=380)


# ---- Constants ------------------------------------------------------------------------
FREQUENCIES = {"Monthly": "M", "Quarterly": "Q", "Yearly": "Y", "Never (buy and hold)": None}
WEIGHTINGS = {
    "Equal weights (our strategy)": "equal",
    "Minimum variance (GMV)": "gmv",
    "Market-cap weighted": "market_cap",
    "Book-value weighted": "book_value",
}
NOTEBOOK_NAMES = {"gmv": "GMV", "market_cap": "Market-cap weighted", "book_value": "Book-value weighted"}
DEFAULT_EQUITY = round(100 * equity_share(cfg.PORTFOLIO, cfg.BONDS))
DEFAULT_FREQ = next(k for k, v in FREQUENCIES.items() if v == cfg.REBALANCE_FREQ)
MAIN_BENCHMARK = list(cfg.BENCHMARKS)[0]
OURS, CASH, INFLATION = "Our portfolio", "Cash (ECB deposit rate)", "Needed to keep up with inflation"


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
    st.error(f"The market data could not be downloaded right now ({error}). Please try again in a few minutes.")
    st.stop()


# ---- Sidebar ------------------------------------------------------------------------
st.sidebar.markdown(f"### {cfg.FIRM_NAME}")
st.sidebar.caption(cfg.FUND_NAME)
st.sidebar.header("Build your portfolio")
amount = st.sidebar.number_input("Amount invested (€)", min_value=1000, value=cfg.DEFAULT_AMOUNT, step=1000)
equity_pct = st.sidebar.slider(
    "Equity share (%)", min_value=0, max_value=100, value=DEFAULT_EQUITY, step=5,
    help="How much goes into the three ESG equity ETFs; the rest goes into the ESG bond ETF. "
         "More equity means more growth potential and larger swings.",
)
weight_label = st.sidebar.selectbox(
    "How the equity part is split", list(WEIGHTINGS),
    help="Equal weights: a third each for the US, Europe and Japan (our strategy). "
         "Minimum variance: the split with the lowest volatility over the previous year. "
         "Market-cap / book-value: in proportion to each region's market value or book value in January 2020. "
         "The alternatives use data from before they invest, so their simulation starts in mid-2020.",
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
    help="Benchmarks that hold bonds use the same equity share as the portfolio.",
)
st.sidebar.caption(
    f"The defaults are the prospectus settings: {DEFAULT_EQUITY}% equity, equal weights, "
    f"{DEFAULT_FREQ.lower()} rebalancing, {cfg.TRANSACTION_COST_BPS} bps costs, {MAIN_BENCHMARK}."
)


# ---- Back-test (same steps as the notebook) ----------------------------------------
weighting = WEIGHTINGS[weight_label]
share = equity_pct / 100
freq = FREQUENCIES[freq_label]
bench_weights = rescale(cfg.BENCHMARKS[benchmark], share, cfg.BONDS)

if weighting == "equal":
    # Part A of the notebook: days on which the portfolio and this benchmark all have prices
    used = list(dict.fromkeys(list(cfg.PORTFOLIO) + list(cfg.BENCHMARKS[benchmark])))
    sample = prices[used].dropna()
    start = sample.index[0]                                   # Investment date
    returns = sample.pct_change().dropna()
    port_weights = rescale(cfg.PORTFOLIO, share, cfg.BONDS)
else:
    # Part B of the notebook: weights set with data from before the investment date only
    sample = prices[all_tickers].dropna()
    all_returns = sample.pct_change().dropna()
    start = test_start_date(sample, all_returns, freq or "Q", cfg.TRAINING_DAYS)
    if pd.Timestamp(cfg.FUNDAMENTALS_DATE) > start:
        st.error("The market-cap data is dated after the investment date (look-ahead). Check config.py.")
        st.stop()
    if weighting == "gmv":
        training = all_returns.loc[:start, cfg.EQUITY].tail(cfg.TRAINING_DAYS)
        sizes = gmv_grid(training, cfg.GRID_STEP)
    elif weighting == "market_cap":
        sizes = cfg.MARKET_CAPS
    else:
        sizes = {t: cfg.MARKET_CAPS[t] / cfg.PRICE_TO_BOOK[t] for t in cfg.EQUITY}   # Book value
    port_weights = split_equity(sizes, share, cfg.BONDS[0])
    returns = all_returns[all_returns.index > start]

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


# ---- What it means for the investor's money ------------------------------------------------
dates = month_end_values.index
nav = month_end_values["Portfolio"]
cash_level = pd.concat([pd.Series([100.0], index=dates[:1]), 100 * (1 + monthly_rf).cumprod()])
cpi = hicp.copy()
cpi.index = cpi.index.to_period("M")
price_level = pd.Series(cpi.reindex(dates.to_period("M")).to_numpy(), index=dates)
cpi_months_missing = int(price_level.isna().sum())
price_level = price_level.ffill()                       # Latest months not published yet: last known value

levels = pd.DataFrame({OURS: nav, benchmark: month_end_values[benchmark], CASH: cash_level,
                       INFLATION: price_level})
money = amount * levels / levels.iloc[0]               # Each line starts at the amount invested
final = money.iloc[-1]
price_rise = price_level.iloc[-1] / price_level.iloc[0] - 1
end = dates[-1]


# ---- Page -------------------------------------------------------------------------------
st.markdown(f"""
<div class="hero">
  <div class="firm">{cfg.FIRM_NAME}</div>
  <div class="title">{cfg.FUND_NAME}</div>
  <div class="tagline">{cfg.TAGLINE}</div>
  <span class="pill">MSCI SRI equity indexes</span><span class="pill">ESG-screened euro corporate bonds</span>
  <span class="pill">US · Europe · Japan</span><span class="pill">Rebalanced quarterly</span>
</div>
""", unsafe_allow_html=True)

for column, (title, text) in zip(st.columns(len(cfg.INTRO_CARDS)), cfg.INTRO_CARDS):
    column.markdown(f'<div class="card"><h4>{title}</h4><p>{text}</p></div>', unsafe_allow_html=True)

# ---- Your result -------------------------------------------------------------------------
section("Your result", f"€{amount:,.0f} invested from {start:%B %Y} to {end:%B %Y}")
if weighting != "equal":
    st.info(f"**{weight_label}** sets its weights using only data available before investing, so this "
            f"simulation starts on {start:%d %B %Y}, about a year after our strategy's. All lines start on that date.")

c1, c2, c3, c4 = st.columns(4)
c1.metric(OURS, f"€{final[OURS]:,.0f}", f"€{final[OURS] - final[CASH]:+,.0f} vs cash")
c2.metric(benchmark, f"€{final[benchmark]:,.0f}", f"€{final[benchmark] - final[CASH]:+,.0f} vs cash")
c3.metric(CASH, f"€{final[CASH]:,.0f}")
c4.metric("To keep up with inflation", f"€{final[INFLATION]:,.0f}", f"prices +{100 * price_rise:.0f}%",
          delta_color="off")

if port_weights == bench_weights or monthly_returns["Portfolio"].equals(monthly_returns[benchmark]):
    st.warning("At this equity share the portfolio and the benchmark hold the same ETFs in the same proportions, "
               "so their results are identical. Choose another benchmark or equity share.")

st.altair_chart(line_chart(money, [GREEN, SLATE, SAND, RED], "Value of your investment (€)", ",.0f",
                           dashed=[INFLATION]), use_container_width=True)
kept_up = "kept up" if final[CASH] >= final[INFLATION] else "did not keep up"
st.markdown(
    f'<p class="note">Consumer prices in the euro area rose <b>{100 * price_rise:.1f}%</b> over this period, so '
    f'€{amount:,.0f} had to grow to €{final[INFLATION]:,.0f} just to buy the same goods (dashed line). '
    f'Cash earning the ECB deposit rate {kept_up}; our portfolio ended '
    f'<b>€{final[OURS] - final[INFLATION]:+,.0f}</b> above that line.</p>',
    unsafe_allow_html=True,
)
if cpi_months_missing:
    st.caption(f"Inflation for the latest {cpi_months_missing} month(s) is not published yet; the last known value is used.")

# ---- Along the way -------------------------------------------------------------------------
section("Risk", "Along the way")
dd = drawdowns(values[["Portfolio", benchmark]]).rename(columns={"Portfolio": OURS})
worst_12m = (nav / nav.shift(12) - 1).min()
losing_months = (monthly_returns["Portfolio"] < 0).mean()
years = (len(nav) - 1) / 12
real_return = ((nav.iloc[-1] / nav.iloc[0]) / (price_level.iloc[-1] / price_level.iloc[0])) ** (1 / years) - 1
r1, r2, r3, r4 = st.columns(4)
r1.metric("Largest fall from a peak", f"{100 * dd[OURS].min():.1f}%",
          f"{100 * (dd[OURS].min() - dd[benchmark].min()):+.1f} pp vs benchmark")
r2.metric("Worst 12 months", f"{100 * worst_12m:.1f}%")
r3.metric("Months with a loss", f"{100 * losing_months:.0f}%")
r4.metric("Return per year after inflation", f"{100 * real_return:.1f}%")
st.altair_chart(line_chart(dd, [GREEN, SLATE], "Fall from previous peak", ".0%"), use_container_width=True)
st.caption("Daily values. 0% means a new high; the depth of each dip shows how much an investor would have seen "
           "their savings fall before they recovered.")

# ---- Is this typical? ----------------------------------------------------------------------
section("Consistency", "Is this typical?")
st.markdown("Results depend on when you start. For every possible start month, this shows how often each "
            "holding period beat cash, beat inflation, or ended with a loss.")
periods = holding_periods(nav, cash_level, price_level, horizons=(12, 36, 60))
outcomes = ["Beat cash (%)", "Beat inflation (%)", "Ended with a loss (%)"]
bars = periods[outcomes].reset_index(names="Holding period").melt("Holding period", var_name="Outcome",
                                                                    value_name="Share")
st.altair_chart(
    alt.Chart(bars).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
        x=alt.X("Holding period:N", title=None, sort=list(periods.index), axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("Outcome:N", sort=outcomes),
        y=alt.Y("Share:Q", title="Share of start months (%)", scale=alt.Scale(domain=[0, 100])),
        color=alt.Color("Outcome:N", scale=alt.Scale(domain=outcomes, range=[GREEN, TEAL, RED]),
                        legend=alt.Legend(orient="bottom", title=None)),
        tooltip=["Holding period:N", "Outcome:N", alt.Tooltip("Share:Q", format=".0f")],
    ).properties(height=320),
    use_container_width=True,
)
st.caption(f"One investment per start month; periods overlap and the sample covers {len(nav) - 1} months, so "
           "longer periods rest on few distinct market episodes. Periods counted: "
           + ", ".join(f"{k}: {int(v)}" for k, v in periods["Number of periods"].items()) + ".")

# ---- Performance measures (as in the prospectus) --------------------------------------------
section("Prospectus", "Performance measures")
default_other = (equity_pct == DEFAULT_EQUITY and freq == cfg.REBALANCE_FREQ
                 and cost_bps == cfg.TRANSACTION_COST_BPS)
if default_other and weighting == "equal" and benchmark == MAIN_BENCHMARK:
    st.success(f"These are the prospectus settings: the table matches {cfg.NOTEBOOK_TABLE} in the prospectus.")
elif default_other and weighting != "equal":
    st.success(f"These figures match the sensitivity analysis in the prospectus "
               f"({NOTEBOOK_NAMES[weighting]} against {benchmark}).")
else:
    st.info("You have changed the prospectus settings, so this table differs from the prospectus.")
st.dataframe(metrics.round(2), use_container_width=True)
st.caption(
    "Monthly returns, annualized (× 12 and × √12). Alpha, beta and the information ratio are measured against "
    f"{benchmark}; beta is not annualized. Risk-free rate: ECB deposit facility rate (FRED {cfg.RF_SERIES})."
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

section("Holdings", "Target weights")
weights_table = pd.DataFrame({OURS: port_weights, benchmark: bench_weights}).fillna(0)
weights_table.index = [f"{cfg.ETF_NAMES.get(t, t)} ({t})" for t in weights_table.index]
st.dataframe((100 * weights_table).round(1).astype(str) + "%", use_container_width=True)

download = pd.concat({"Value of your investment (€)": money.round(2),
                      "Index (100 at start)": month_end_values.round(4)}, axis=1)
st.download_button("Download the monthly values (CSV)", download.to_csv().encode("utf-8"),
                   file_name="monthly_values.csv", mime="text/csv")

links = f' · <a href="{cfg.GITHUB_URL}">Source code</a>' if cfg.GITHUB_URL else ""
st.markdown(f"""
<div class="footer"><b>{cfg.FIRM_NAME}</b> · {cfg.FUND_NAME}{links}<br>
Historical simulation in euros with real market data from Yahoo Finance (dividend-adjusted ETF prices) and FRED
(ECB deposit facility rate, euro-area HICP), after transaction costs but before taxes and fund fees.
Past performance is not a reliable indicator of future results, and unlike cash the capital is not guaranteed.
ESG screening reflects the index providers' methodologies. University project for 2270 Financial Modeling,
not investment advice.</div>
""", unsafe_allow_html=True)
