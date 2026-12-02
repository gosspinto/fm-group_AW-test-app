"""Back-test calculations.

port_return, to_monthly, monthly_risk_free and performance are the same functions as in
section 3 of the group's notebook, so the app and the notebook give the same numbers.
If the notebook's functions change, copy the change here.
"""
import itertools

import numpy as np
import pandas as pd


def port_return(returns, weights, initial_value, rebalance_freq, transaction_cost):
    """Daily value of a portfolio that starts at `weights`, lets them drift with prices,
    and resets them (paying costs) on the last trading day of each period.
    rebalance_freq=None means buy and hold: never rebalanced."""
    weights = pd.Series(weights, dtype=float)
    selected = returns[weights.index].sort_index()
    growth = 1 + selected.to_numpy()
    target = weights.to_numpy()

    # A day is a rebalance day if the next day falls in a new period (e.g. a new quarter).
    if rebalance_freq is None:
        rebalance = np.zeros(len(selected), dtype=bool)
    else:
        periods = selected.index.to_period(rebalance_freq)
        rebalance = np.append(periods[1:] != periods[:-1], False)

    holdings = initial_value * target         # Euros held in each ETF
    values = np.empty(len(selected))
    for i in range(len(selected)):
        holdings = holdings * growth[i]       # Today's return on the holdings entering the day
        if rebalance[i]:
            total = holdings.sum()
            net = total
            for _ in range(50):               # Fee depends on the trades and vice versa
                traded = np.abs(net * target - holdings).sum()
                net = total - traded * transaction_cost
            holdings = net * target           # Back to the target weights, after fees
        values[i] = holdings.sum()

    return pd.Series(values, index=selected.index)


def to_monthly(values):
    """Month-end values (last trading day of each month) and monthly returns."""
    month_end = values.groupby(values.index.to_period("M")).tail(1)
    return month_end, month_end.pct_change().dropna()


def monthly_risk_free(month_end_dates, fred_rate):
    """Monthly risk-free rate for each month, using the annual rate known at the
    previous month-end (shift(1)), converted with (1 + r)^(1/12) - 1."""
    annual = fred_rate.reindex(month_end_dates, method="ffill") / 100
    return ((1 + annual) ** (1 / 12) - 1).shift(1)


def performance(r, rf, b=None, periods_per_year=12):
    """The six measures for monthly returns r. Alpha, beta and the information ratio
    need a benchmark b; without one they are left empty."""
    excess = r - rf
    result = {
        "Average return (%)": 100 * r.mean() * periods_per_year,
        "Volatility (%)": 100 * r.std() * np.sqrt(periods_per_year),
        "Sharpe ratio": excess.mean() / excess.std() * np.sqrt(periods_per_year),
        "Alpha (%)": np.nan,
        "Beta": np.nan,
        "Information ratio": np.nan,
    }
    if b is not None:
        b_excess = b - rf
        active = r - b
        beta = excess.cov(b_excess) / b_excess.var()
        alpha = excess.mean() - beta * b_excess.mean()
        result["Alpha (%)"] = 100 * alpha * periods_per_year
        result["Beta"] = beta
        # If the portfolio equals the benchmark, there is no active return to measure.
        if active.std() > 0:
            result["Information ratio"] = active.mean() / active.std() * np.sqrt(periods_per_year)
    return result


def equity_share(weights, bonds):
    """Total weight of the non-bond ETFs."""
    return sum(w for t, w in weights.items() if t not in bonds)


def rescale(weights, new_equity_share, bonds):
    """The same mix, with the equity part scaled to `new_equity_share` and the bond part
    to the rest. Weights without any bond ETF are returned unchanged."""
    w = pd.Series(weights, dtype=float)
    is_bond = w.index.isin(bonds)
    if not is_bond.any() or abs(equity_share(weights, bonds) - new_equity_share) < 1e-9:
        return dict(weights)                  # Nothing to change: keep the exact original weights
    w[~is_bond] = w[~is_bond] / w[~is_bond].sum() * new_equity_share
    w[is_bond] = w[is_bond] / w[is_bond].sum() * (1 - new_equity_share)
    return w.to_dict()


# ---- Alternative equity weightings (same as Part B of the notebook) ----------------------

def gmv_grid(train, step):
    """Long-only weights for the columns of `train` (the equity ETFs), in whole steps of
    `step` and adding up to 1, with the lowest volatility over the training returns."""
    n_steps = round(1 / step)
    combos = np.array([c for c in itertools.product(range(n_steps + 1), repeat=train.shape[1])
                       if sum(c) == n_steps]) / n_steps
    vols = (train.to_numpy() @ combos.T).std(axis=0)   # Volatility of every combination at once
    return dict(zip(train.columns, combos[vols.argmin()]))


def split_equity(sizes, equity_share, bond):
    """Equity part split in proportion to `sizes` (a dict by ticker), the rest in the bond."""
    sizes = pd.Series(sizes, dtype=float)
    w = equity_share * sizes / sizes.sum()
    w[bond] = 1 - equity_share
    return w.to_dict()


def test_start_date(prices, returns, freq, training_days):
    """First rebalance date with `training_days` daily returns before it: the start of a
    back-test whose weights are estimated on past data only (as in Part B of the notebook)."""
    if len(returns) < training_days:
        raise ValueError(f"Need {training_days} daily returns shared by all ETFs.")
    period_ends = prices.groupby(prices.index.to_period(freq)).tail(1).index[:-1]
    eligible = period_ends[period_ends >= returns.index[training_days - 1]]
    if len(eligible) == 0:
        raise ValueError(f"Need a period end with {training_days} daily returns before it.")
    return eligible[0]


# ---- Extra calculations for the app ----------------------------------------------------

def drawdowns(values):
    """Fall from the previous peak at each date (0 = at a new high, -0.10 = 10% below it)."""
    return values / values.cummax() - 1


def holding_periods(index_level, cash_level, price_level, horizons):
    """For every holding period of each length (in months) that fits in the sample, the share
    of start dates where the portfolio beat cash, beat inflation, or ended with a loss.
    One lump sum per window; windows overlap."""
    rows = {}
    for months in horizons:
        if len(index_level) <= months:
            continue
        # Return of a window that starts at each month-end and lasts `months` months
        port = (index_level.shift(-months) / index_level - 1).dropna()
        cash = (cash_level.shift(-months) / cash_level - 1).dropna()
        prices = (price_level.shift(-months) / price_level - 1).dropna()
        label = "1 year" if months == 12 else f"{months // 12} years"
        rows[label] = {
            "Beat cash (%)": 100 * (port > cash).mean(),
            "Beat inflation (%)": 100 * (port > prices).mean(),
            "Ended with a loss (%)": 100 * (port < 0).mean(),
            "Number of periods": len(port),
        }
    return pd.DataFrame(rows).T
