"""All 14 statistics topics for the Insights page (BRD section 6).

Every topic returns a calculation, the data for one visual, and a one-line
plain-English meaning. The heavy work runs once in train.py; the API just
serves the saved JSON, plus three small interactive calculators
(binomial, Poisson, Bayes) that run on demand.

Topics, in the order the BRD lists them:
    1 median and mode            8  Poisson distribution
    2 variance and std dev       9  uniform distribution
    3 quartiles                 10  Bayes' theorem
    4 stem and leaf             11  linear regression
    5 probability distribution  12  hypothesis testing
    6 binomial distribution     13  central limit theorem
    7 uniform distribution      14  (see the list in build_insights)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as scipy_stats

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import INSIGHTS_JSON, RANDOM_SEED, json_default  # noqa: E402

ALPHA = 0.05


def _round(value, digits: int = 2):
    """Round a number, passing None/NaN through unchanged."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if np.isnan(number) or np.isinf(number):
        return None
    return round(number, digits)


def _histogram(values: np.ndarray, bins: int = 20) -> dict:
    """Return histogram bins and counts for a set of values."""
    counts, edges = np.histogram(values, bins=bins)
    return {
        "bins": [_round(edge, 2) for edge in edges[:-1]],
        "edges": [_round(edge, 2) for edge in edges],
        "counts": [int(count) for count in counts],
    }


# --------------------------------------------------------------------------
# 1. Median and mode
# --------------------------------------------------------------------------


def topic_median(order_values: pd.Series) -> dict:
    """Median order value, with a bar chart of order-value bands."""
    median_value = float(order_values.median())
    mean_value = float(order_values.mean())

    labels = ["0-50", "50-100", "100-250", "250-500", "500-1000", "1000+"]
    bands = pd.cut(
        order_values,
        bins=[0, 50, 100, 250, 500, 1000, float("inf")],
        labels=labels,
    )
    counts = bands.value_counts().reindex(labels, fill_value=0)

    return {
        "id": "median",
        "title": "Median",
        "calculation": {
            "median_order_value": _round(median_value),
            "mean_order_value": _round(mean_value),
            "orders": int(len(order_values)),
        },
        "chart": {
            "type": "bar",
            "data": [
                {"label": str(label), "value": int(count)}
                for label, count in counts.items()
            ],
            "x": "label",
            "y": "value",
            "note": "Number of orders in each value band",
        },
        "meaning": (
            f"Half of all orders are worth more than {median_value:,.0f} and half "
            f"are worth less. The average ({mean_value:,.0f}) is pulled higher by "
            f"a few very large orders, so the median is the fairer typical order."
        ),
        "formula": (
            "Median = the middle value once all orders are sorted from smallest "
            "to largest."
        ),
    }


# --------------------------------------------------------------------------
# 2. Mode
# --------------------------------------------------------------------------


def topic_mode(order_values: pd.Series, items_per_order: pd.Series,
               order_months: pd.Series) -> dict:
    """Most common order value, items per order and purchase month."""
    mode_series = order_values.mode()
    mode_value = float(mode_series.iloc[0]) if not mode_series.empty else 0.0
    items_mode = items_per_order.mode()
    mode_items = int(items_mode.iloc[0]) if not items_mode.empty else 0
    month_mode = order_months.mode()
    mode_month = str(month_mode.iloc[0]) if not month_mode.empty else ""

    top_values = order_values.round(0).value_counts().head(8).reset_index()
    top_values.columns = ["value", "orders"]

    return {
        "id": "mode",
        "title": "Mode",
        "calculation": {
            "mode_order_value": _round(mode_value),
            "mode_items_per_order": mode_items,
            "most_common_month": mode_month,
            "orders": int(len(order_values)),
        },
        "chart": {
            "type": "bar",
            "data": [
                {"label": f"{row.value:,.0f}", "value": int(row.orders)}
                for row in top_values.itertuples()
            ],
            "x": "label",
            "y": "value",
            "note": "The eight most common order values",
        },
        "meaning": (
            f"The most common order value is {mode_value:,.0f}, most orders hold "
            f"{mode_items} item{'s' if mode_items != 1 else ''}, and the busiest "
            f"month is {mode_month}."
        ),
        "formula": "Mode = the value that appears most often in the data.",
    }


# --------------------------------------------------------------------------
# 2. Variance and standard deviation
# --------------------------------------------------------------------------


def _spread_by_group(spend_by_group: pd.DataFrame) -> list[dict]:
    """Variance and standard deviation of spend for every customer group."""
    rows = []
    for group, frame in spend_by_group.groupby("group"):
        values = frame["monetary"]
        rows.append(
            {
                "group": str(group),
                "customers": int(len(values)),
                "variance": _round(values.var(), 1),
                "std_dev": _round(values.std(), 1),
                "average": _round(values.mean(), 1),
            }
        )
    rows.sort(key=lambda r: r["std_dev"] or 0, reverse=True)
    return rows


def topic_variance(spend_by_group: pd.DataFrame) -> dict:
    """Variance of customer spend, overall and per group."""
    overall_var = float(spend_by_group["monetary"].var())
    rows = _spread_by_group(spend_by_group)
    widest = rows[0] if rows else {"group": "", "variance": 0}

    return {
        "id": "variance",
        "title": "Variance",
        "calculation": {
            "variance": _round(overall_var, 1),
            "std_dev": _round(float(spend_by_group["monetary"].std()), 1),
            "customers": int(len(spend_by_group)),
        },
        "chart": {"type": "bar", "data": rows, "x": "group", "y": "variance"},
        "meaning": (
            f"Spending is very uneven, with a variance of {overall_var:,.0f}. "
            f"The '{widest['group']}' group varies the most."
        ),
        "formula": (
            "Variance = the average of (each value minus the mean, squared)."
        ),
    }


# --------------------------------------------------------------------------
# 4. Standard deviation
# --------------------------------------------------------------------------


def topic_std_dev(spend_by_group: pd.DataFrame) -> dict:
    """Standard deviation of customer spend, overall and per group."""
    overall_std = float(spend_by_group["monetary"].std())
    rows = _spread_by_group(spend_by_group)
    widest = rows[0] if rows else {"group": "", "std_dev": 0}

    return {
        "id": "std_dev",
        "title": "Standard Deviation",
        "calculation": {
            "std_dev": _round(overall_std, 1),
            "variance": _round(float(spend_by_group["monetary"].var()), 1),
            "customers": int(len(spend_by_group)),
        },
        "chart": {"type": "bar", "data": rows, "x": "group", "y": "std_dev"},
        "meaning": (
            f"A typical customer spends about {overall_std:,.0f} away from the "
            f"average. The '{widest['group']}' group is the least predictable."
        ),
        "formula": (
            "Standard deviation = the square root of the variance, which puts the "
            "spread back into the original units."
        ),
    }


# --------------------------------------------------------------------------
# 3. Quartiles
# --------------------------------------------------------------------------


def topic_quartiles(spend: pd.Series) -> dict:
    """Q1, Q2, Q3, IQR and the outliers found by the 1.5 x IQR rule."""
    q1, q2, q3 = (float(spend.quantile(p)) for p in (0.25, 0.5, 0.75))
    iqr = q3 - q1
    low_fence = q1 - 1.5 * iqr
    high_fence = q3 + 1.5 * iqr
    outliers = int(((spend < low_fence) | (spend > high_fence)).sum())

    inside = spend[(spend >= low_fence) & (spend <= high_fence)]
    box = {
        "min": _round(inside.min()),
        "q1": _round(q1),
        "median": _round(q2),
        "q3": _round(q3),
        "max": _round(inside.max()),
        "outliers": outliers,
    }

    return {
        "id": "quartiles",
        "title": "Quartiles",
        "calculation": {
            "q1": _round(q1),
            "q2": _round(q2),
            "q3": _round(q3),
            "iqr": _round(iqr),
            "lower_fence": _round(low_fence),
            "upper_fence": _round(high_fence),
            "outliers": outliers,
            "customers": int(len(spend)),
        },
        "chart": {"type": "box", "data": box},
        "meaning": (
            f"The middle half of customers spend between {q1:,.0f} and {q3:,.0f}. "
            f"{outliers:,} customers spend so far from the rest that they stand out "
            f"as unusually big spenders."
        ),
        "formula": (
            "Quartiles split the sorted values into four equal parts. "
            "IQR = Q3 - Q1. A value is an outlier when it is more than "
            "1.5 x IQR below Q1 or above Q3."
        ),
    }


# --------------------------------------------------------------------------
# 6. Stem and leaf
# --------------------------------------------------------------------------


def topic_stem_leaf(order_values: pd.Series) -> dict:
    """Text-style stem-and-leaf plot of 40 random order totals."""
    sample = order_values.sample(n=min(40, len(order_values)), random_state=RANDOM_SEED)
    values = np.sort(sample.round(0).astype(int).to_numpy())

    stems: dict[int, list[int]] = {}
    for value in values:
        stem, leaf = divmod(int(value), 10)
        stems.setdefault(stem, []).append(leaf)

    lines = [
        {
            "stem": stem,
            "leaves": " ".join(str(leaf) for leaf in sorted(stems[stem])),
            "count": len(stems[stem]),
        }
        for stem in sorted(stems)
    ]

    return {
        "id": "stem_leaf",
        "title": "Stem and Leaf",
        "calculation": {
            "values": [int(value) for value in values],
            "count": int(len(values)),
            "smallest": int(values.min()) if len(values) else 0,
            "largest": int(values.max()) if len(values) else 0,
        },
        "chart": {"type": "stem", "data": lines},
        "meaning": (
            "Each row keeps the tens as the stem and the units as the leaves, so "
            "you can still read every original order value while seeing the shape "
            "of the data."
        ),
        "formula": (
            "Split each number into a stem (every digit except the last) and a "
            "leaf (the last digit), then sort the leaves on each stem."
        ),
    }


# --------------------------------------------------------------------------
# 7. Probability distribution
# --------------------------------------------------------------------------


def topic_probability_distribution(invoices_per_customer: pd.Series) -> dict:
    """PMF bar chart of how many invoices each customer placed."""
    counts = invoices_per_customer.value_counts().sort_index()
    total = int(counts.sum())
    pmf = [
        {
            "invoices": int(k),
            "customers": int(v),
            "probability": _round(v / total, 4) if total else 0,
        }
        for k, v in counts.items()
    ]
    # Keep the chart readable: show at most 20 bars, grouping the long tail
    if len(pmf) > 20:
        head = pmf[:19]
        tail = pmf[19:]
        head.append(
            {
                "invoices": f"{tail[0]['invoices']}+",
                "customers": int(sum(row["customers"] for row in tail)),
                "probability": _round(sum(row["probability"] for row in tail), 4),
            }
        )
        pmf = head

    most_common = counts.idxmax() if not counts.empty else 0
    return {
        "id": "probability_distribution",
        "title": "Probability Distribution",
        "calculation": {
            "customers": total,
            "most_common_invoices": int(most_common),
            "average_invoices": _round(invoices_per_customer.mean()),
            "max_invoices": int(invoices_per_customer.max()) if total else 0,
        },
        "chart": {
            "type": "bar",
            "data": pmf,
            "x": "invoices",
            "y": "probability",
            "note": "Chance that a random customer placed this many orders",
        },
        "meaning": (
            f"Pick a customer at random: the most likely outcome is "
            f"{int(most_common)} order(s). Very few customers order many times, "
            f"which is why the bars fall away so quickly."
        ),
        "formula": (
            "P(X = k) = number of customers with k invoices / total customers. "
            "All the bars together add up to 1."
        ),
    }


# --------------------------------------------------------------------------
# 8. Binomial distribution
# --------------------------------------------------------------------------


def topic_binomial(buy_rate: float, sessions: int) -> dict:
    """Store the buy rate; the API computes P(exactly k) and P(at least k)."""
    return {
        "id": "binomial",
        "title": "Binomial Distribution",
        "calculation": {
            "buy_rate": _round(buy_rate, 4),
            "sessions": sessions,
            "default_n": 20,
            "default_k": 3,
        },
        "chart": {"type": "interactive", "data": []},
        "meaning": (
            f"Each visitor has a {buy_rate * 100:.1f}% chance of buying. This "
            f"calculator shows how likely it is that a certain number of the "
            f"next visitors buy, assuming each one decides independently."
        ),
        "formula": (
            "P(X = k) = C(n, k) x p^k x (1 - p)^(n - k), where p is the buy rate "
            "and C(n, k) counts the ways to choose k buyers out of n visitors."
        ),
    }


def binomial_calc(n: int, k: int, p: float) -> dict:
    """P(exactly k) and P(at least k) buyers out of n visitors."""
    n = max(1, min(int(n), 1000))
    k = max(0, min(int(k), n))
    p = max(0.0, min(float(p), 1.0))

    exact = float(scipy_stats.binom.pmf(k, n, p))
    at_least = float(scipy_stats.binom.sf(k - 1, n, p))
    expected = n * p
    std = float(np.sqrt(n * p * (1 - p)))

    # The full distribution for the chart
    ks = list(range(0, min(n, 40) + 1))
    curve = [
        {"k": value, "probability": _round(scipy_stats.binom.pmf(value, n, p), 5)}
        for value in ks
    ]

    return {
        "n": n,
        "k": k,
        "p": _round(p, 4),
        "exactly": _round(exact, 5),
        "at_least": _round(at_least, 5),
        "expected": _round(expected, 2),
        "std_dev": _round(std, 2),
        "curve": curve,
    }


# --------------------------------------------------------------------------
# 9. Poisson distribution
# --------------------------------------------------------------------------


def topic_poisson(orders_per_hour: pd.Series) -> dict:
    """Observed orders-per-hour histogram with a fitted Poisson curve."""
    counts = orders_per_hour.value_counts().sort_index()
    lam = float(orders_per_hour.mean())
    hours = int(counts.sum())

    k_max = int(min(counts.index.max() if len(counts) else 0, 30))
    observed = {int(k): int(v) for k, v in counts.items()}
    bars = []
    for k in range(0, k_max + 1):
        expected = hours * float(scipy_stats.poisson.pmf(k, lam)) if lam > 0 else 0.0
        bars.append(
            {
                "k": k,
                "observed": observed.get(k, 0),
                "expected": _round(expected, 2),
            }
        )

    return {
        "id": "poisson",
        "title": "Poisson Distribution",
        "calculation": {
            "lambda": _round(lam, 3),
            "hours": hours,
            "variance": _round(float(orders_per_hour.var()), 3),
            "default_k": int(round(lam)),
        },
        "chart": {
            "type": "poisson",
            "data": bars,
            "x": "k",
            "y": "observed",
            "note": "Orders placed in each hour of the day (observed vs fitted)",
        },
        "meaning": (
            f"The shop receives about {lam:.1f} orders per hour. The smooth curve "
            f"shows what a steady, random arrival rate would produce, and the bars "
            f"show what actually happened."
        ),
        "formula": (
            "P(X = k) = (e^-lambda x lambda^k) / k!, where lambda is the average "
            "number of orders per hour."
        ),
    }


def poisson_calc(k: int, lam: float) -> dict:
    """P(exactly k) and P(at least k) arrivals when the average is lam."""
    k = max(0, min(int(k), 200))
    lam = max(0.0, min(float(lam), 200.0))
    exact = float(scipy_stats.poisson.pmf(k, lam)) if lam > 0 else float(k == 0)
    at_least = float(scipy_stats.poisson.sf(k - 1, lam)) if lam > 0 else float(k == 0)
    return {
        "k": k,
        "lambda": _round(lam, 3),
        "exactly": _round(exact, 5),
        "at_least": _round(at_least, 5),
    }


# --------------------------------------------------------------------------
# 10. Uniform distribution
# --------------------------------------------------------------------------


def topic_uniform(orders_by_hour: pd.Series) -> dict:
    """Chi-square test of hourly order counts against an even spread.

    `orders_by_hour` is indexed by hour of the day (0-23) and holds the total
    number of orders placed in that hour across the whole period.
    """
    observed = orders_by_hour.sort_index()
    hours = len(observed)
    total = int(observed.sum())
    expected_each = total / hours if hours else 0.0

    chi2, p_value = scipy_stats.chisquare(observed.to_numpy())
    is_uniform = bool(p_value >= ALPHA)

    bars = [
        {
            "hour": int(hour),
            "observed": int(count),
            "expected": _round(expected_each, 2),
        }
        for hour, count in observed.items()
    ]

    if is_uniform:
        verdict = (
            "Orders are spread fairly evenly through the day, so no hour stands "
            "out as unusually busy."
        )
    else:
        busiest = int(observed.idxmax())
        verdict = (
            f"Orders are not spread evenly: the {busiest:02d}:00 hour is much "
            f"busier than the rest, so staffing should follow the peaks."
        )

    return {
        "id": "uniform",
        "title": "Uniform Distribution",
        "calculation": {
            "hours": hours,
            "orders": total,
            "expected_per_hour": _round(expected_each, 2),
            "chi_square": _round(chi2, 3),
            "p_value": _round(p_value, 5),
            "alpha": ALPHA,
            "is_uniform": is_uniform,
        },
        "chart": {
            "type": "bar",
            "data": bars,
            "x": "hour",
            "y": "observed",
            "note": "Orders per hour of the day, against an even expectation",
        },
        "meaning": verdict,
        "formula": (
            "Chi-square = sum of (observed - expected)^2 / expected. A small "
            "p-value means the hours are too different to be an even spread."
        ),
    }


# --------------------------------------------------------------------------
# 11. Bayes' theorem
# --------------------------------------------------------------------------


def _bayes(prior: float, likelihood: float, false_rate: float) -> dict:
    """P(event | evidence) from a prior, a likelihood and a false-positive rate."""
    evidence = prior * likelihood + (1 - prior) * false_rate
    posterior = (prior * likelihood) / evidence if evidence else 0.0
    return {
        "prior": _round(prior, 4),
        "likelihood": _round(likelihood, 4),
        "false_rate": _round(false_rate, 4),
        "evidence": _round(evidence, 4),
        "posterior": _round(posterior, 4),
    }


def _direction(before: float, after: float) -> str:
    """Plain verb for a posterior compared with the prior."""
    if after > before + 1e-9:
        return "raises that to"
    if after < before - 1e-9:
        return "lowers that to"
    return "leaves it at"


def topic_bayes(sessions: pd.DataFrame) -> dict:
    """P(Buy | Returning visitor) and P(Buy | High-value pages)."""
    buy = pd.to_numeric(sessions["Revenue"], errors="coerce").fillna(0)
    p_buy = float(buy.mean())

    # Evidence 1: the visitor is a returning visitor
    returning = sessions["VisitorType"].astype(str).str.lower().str.startswith("returning")
    p_returning = float(returning.mean())
    p_buy_given_returning = float(buy[returning].mean()) if returning.any() else 0.0
    p_buy_given_new = float(buy[~returning].mean()) if (~returning).any() else 0.0

    returning_calc = _bayes(p_buy, p_buy_given_returning, p_buy_given_new)

    # Evidence 2: the session reached pages with a high value
    page_values = pd.to_numeric(sessions["PageValues"], errors="coerce").fillna(0)
    threshold = float(page_values.quantile(0.75))
    high_value = page_values > threshold
    p_high = float(high_value.mean())
    p_buy_given_high = float(buy[high_value].mean()) if high_value.any() else 0.0
    p_buy_given_low = float(buy[~high_value].mean()) if (~high_value).any() else 0.0

    high_calc = _bayes(p_buy, p_buy_given_high, p_buy_given_low)

    return {
        "id": "bayes",
        "title": "Bayes' Theorem",
        "calculation": {
            "p_buy": _round(p_buy, 4),
            "p_returning": _round(p_returning, 4),
            "page_value_threshold": _round(threshold, 2),
            "returning_visitor": returning_calc,
            "high_value_pages": high_calc,
        },
        "chart": {
            "type": "bayes",
            "data": [
                {
                    "label": "Returning visitor",
                    "before": _round(p_buy * 100, 1),
                    "after": _round(returning_calc["posterior"] * 100, 1),
                },
                {
                    "label": "High-value pages",
                    "before": _round(p_buy * 100, 1),
                    "after": _round(high_calc["posterior"] * 100, 1),
                },
            ],
        },
        "meaning": (
            f"Before knowing anything, {p_buy * 100:.1f}% of visitors buy. Seeing a "
            f"returning visitor {_direction(p_buy, returning_calc['posterior'])} "
            f"{returning_calc['posterior'] * 100:.1f}%, and seeing high-value pages "
            f"{_direction(p_buy, high_calc['posterior'])} "
            f"{high_calc['posterior'] * 100:.1f}%."
        ),
        "formula": (
            "P(A | B) = P(B | A) x P(A) / P(B). The new evidence updates the "
            "starting chance into a better-informed chance."
        ),
    }


def bayes_calc(prior: float, likelihood: float, false_rate: float) -> dict:
    """Interactive Bayes calculator used by the Insights page."""
    prior = max(0.0001, min(float(prior), 0.9999))
    likelihood = max(0.0, min(float(likelihood), 1.0))
    false_rate = max(0.0, min(float(false_rate), 1.0))
    result = _bayes(prior, likelihood, false_rate)
    result["steps"] = [
        f"Start: {prior * 100:.1f}% of visitors buy.",
        f"Of the buyers, {likelihood * 100:.1f}% show this sign.",
        f"Of the non-buyers, {false_rate * 100:.1f}% also show it.",
        f"Chance of seeing the sign at all: {result['evidence'] * 100:.1f}%.",
        f"Updated chance of buying: {result['posterior'] * 100:.1f}%.",
    ]
    return result


# --------------------------------------------------------------------------
# 12. Linear regression
# --------------------------------------------------------------------------


def topic_linear_regression(orders: pd.Series, spend: pd.Series) -> dict:
    """Customer spend predicted from the number of orders."""
    x = orders.to_numpy(dtype=float)
    y = spend.to_numpy(dtype=float)

    result = scipy_stats.linregress(x, y)
    slope = float(result.slope)
    intercept = float(result.intercept)
    r_squared = float(result.rvalue**2)

    rng = np.random.default_rng(RANDOM_SEED)
    idx = rng.choice(len(x), size=min(400, len(x)), replace=False)
    points = [{"orders": int(x[i]), "spend": _round(y[i], 2)} for i in sorted(idx)]

    x_min, x_max = float(x.min()), float(x.max())
    line = [
        {"orders": _round(x_min, 1), "spend": _round(slope * x_min + intercept, 2)},
        {"orders": _round(x_max, 1), "spend": _round(slope * x_max + intercept, 2)},
    ]

    return {
        "id": "linear_regression",
        "title": "Linear Regression",
        "calculation": {
            "slope": _round(slope, 2),
            "intercept": _round(intercept, 2),
            "r_squared": _round(r_squared, 4),
            "correlation": _round(result.rvalue, 4),
            "customers": int(len(x)),
        },
        "chart": {
            "type": "scatter",
            "data": points,
            "line": line,
            "x": "orders",
            "y": "spend",
            "note": "Each dot is one customer; the line is the best straight fit",
        },
        "meaning": (
            f"Each extra order is linked to about {slope:,.0f} more spending. "
            f"The line explains {r_squared * 100:.0f}% of the difference in spend "
            f"between customers, so order count is a useful but not complete guide."
        ),
        "formula": (
            "spend = intercept + slope x orders. R-squared is the share of the "
            "variation in spend that the line accounts for (0% to 100%)."
        ),
    }


# --------------------------------------------------------------------------
# 13. Hypothesis testing
# --------------------------------------------------------------------------


def _two_proportion_test(success_a: int, total_a: int,
                         success_b: int, total_b: int) -> dict:
    """Two-proportion z-test. Returns the statistic, p-value and both rates."""
    if not total_a or not total_b:
        return {"z": 0.0, "p_value": 1.0, "rate_a": 0.0, "rate_b": 0.0}

    rate_a = success_a / total_a
    rate_b = success_b / total_b
    pooled = (success_a + success_b) / (total_a + total_b)
    standard_error = float(
        np.sqrt(pooled * (1 - pooled) * (1 / total_a + 1 / total_b))
    )
    z = (rate_a - rate_b) / standard_error if standard_error else 0.0
    p_value = float(2 * (1 - scipy_stats.norm.cdf(abs(z))))
    return {
        "z": _round(z, 4),
        "p_value": _round(p_value, 6),
        "rate_a": _round(rate_a, 4),
        "rate_b": _round(rate_b, 4),
    }


def _verdict(p_value: float) -> str:
    """Turn a p-value into the BRD's two-word verdict."""
    return "Real Difference" if p_value < ALPHA else "No Difference"


def topic_hypothesis_testing(sessions: pd.DataFrame, retail: pd.DataFrame) -> dict:
    """Three tests: weekend vs weekday, returning vs new, UK vs other spend."""
    buy = pd.to_numeric(sessions["Revenue"], errors="coerce").fillna(0).astype(int)
    weekend = sessions["Weekend"].astype(str).str.lower().isin(["true", "1", "yes"])
    returning = (
        sessions["VisitorType"].astype(str).str.lower().str.startswith("returning")
    )

    weekend_test = _two_proportion_test(
        int(buy[weekend].sum()), int(weekend.sum()),
        int(buy[~weekend].sum()), int((~weekend).sum()),
    )
    returning_test = _two_proportion_test(
        int(buy[returning].sum()), int(returning.sum()),
        int(buy[~returning].sum()), int((~returning).sum()),
    )

    sales = retail[retail["is_cancel"] == 0]
    order_spend = sales.groupby(["Country", "InvoiceNo"])["line_total"].sum().reset_index()
    uk = order_spend.loc[order_spend["Country"] == "United Kingdom", "line_total"]
    other = order_spend.loc[order_spend["Country"] != "United Kingdom", "line_total"]

    if len(uk) > 1 and len(other) > 1:
        t_result = scipy_stats.ttest_ind(uk, other, equal_var=False)
        t_stat, t_p = float(t_result.statistic), float(t_result.pvalue)
    else:
        t_stat, t_p = 0.0, 1.0

    uk_mean = float(uk.mean()) if len(uk) else 0.0
    other_mean = float(other.mean()) if len(other) else 0.0

    tests = [
        {
            "id": "weekend",
            "title": "Weekend vs weekday buy rate",
            "h0": "Weekend and weekday visitors buy at the same rate.",
            "h1": "Weekend and weekday visitors buy at different rates.",
            "statistic_name": "z",
            "statistic": weekend_test["z"],
            "p_value": weekend_test["p_value"],
            "alpha": ALPHA,
            "verdict": _verdict(weekend_test["p_value"]),
            "detail": {
                "weekend_rate": _round(weekend_test["rate_a"] * 100, 2),
                "weekday_rate": _round(weekend_test["rate_b"] * 100, 2),
                "weekend_sessions": int(weekend.sum()),
                "weekday_sessions": int((~weekend).sum()),
            },
            "summary": (
                f"Weekend visitors buy {weekend_test['rate_a'] * 100:.1f}% of the "
                f"time against {weekend_test['rate_b'] * 100:.1f}% on weekdays."
            ),
        },
        {
            "id": "returning",
            "title": "Returning vs new visitor buy rate",
            "h0": "Returning and new visitors buy at the same rate.",
            "h1": "Returning and new visitors buy at different rates.",
            "statistic_name": "z",
            "statistic": returning_test["z"],
            "p_value": returning_test["p_value"],
            "alpha": ALPHA,
            "verdict": _verdict(returning_test["p_value"]),
            "detail": {
                "returning_rate": _round(returning_test["rate_a"] * 100, 2),
                "new_rate": _round(returning_test["rate_b"] * 100, 2),
                "returning_sessions": int(returning.sum()),
                "new_sessions": int((~returning).sum()),
            },
            "summary": (
                f"Returning visitors buy {returning_test['rate_a'] * 100:.1f}% of "
                f"the time against {returning_test['rate_b'] * 100:.1f}% for new "
                f"visitors."
            ),
        },
        {
            "id": "country_spend",
            "title": "Average order value, UK vs other countries",
            "h0": "UK and non-UK orders are worth the same on average.",
            "h1": "UK and non-UK orders are worth different amounts on average.",
            "statistic_name": "t",
            "statistic": _round(t_stat, 4),
            "p_value": _round(t_p, 6),
            "alpha": ALPHA,
            "verdict": _verdict(t_p),
            "detail": {
                "uk_average": _round(uk_mean, 2),
                "other_average": _round(other_mean, 2),
                "uk_orders": int(len(uk)),
                "other_orders": int(len(other)),
            },
            "summary": (
                f"A UK order averages {uk_mean:,.0f} against {other_mean:,.0f} "
                f"elsewhere."
            ),
        },
    ]

    real = sum(1 for test in tests if test["verdict"] == "Real Difference")
    return {
        "id": "hypothesis_testing",
        "title": "Hypothesis Testing",
        "calculation": {"tests": tests, "alpha": ALPHA, "real_differences": real},
        "chart": {
            "type": "tests",
            "data": [
                {
                    "label": test["title"],
                    "statistic": test["statistic"],
                    "p_value": test["p_value"],
                    "verdict": test["verdict"],
                }
                for test in tests
            ],
        },
        "meaning": (
            f"{real} of the 3 comparisons show a difference that is unlikely to be "
            f"chance, so those groups genuinely behave differently."
        ),
        "formula": (
            "Each test starts with a 'no difference' claim (H0). If the p-value is "
            "below 0.05 we reject H0 and call the difference real."
        ),
    }


# --------------------------------------------------------------------------
# 14. Central limit theorem
# --------------------------------------------------------------------------


CLT_SAMPLE_SIZES = (5, 30, 100)


def clt_histograms(order_values: pd.Series, sizes=CLT_SAMPLE_SIZES,
                   draws: int = 1000) -> dict:
    """Histogram of raw order values plus sample-mean histograms per size."""
    rng = np.random.default_rng(RANDOM_SEED)
    raw = order_values.to_numpy(dtype=float)

    # The raw data is capped so one huge order does not flatten the chart
    cap = float(np.percentile(raw, 99)) if len(raw) else 1.0
    raw_clipped = raw[raw <= cap]

    result = {
        "raw": _histogram(raw_clipped, bins=25),
        "raw_mean": _round(raw.mean(), 2),
        "raw_std": _round(raw.std(ddof=1), 2),
        "draws": draws,
        "sizes": [],
    }

    for size in sizes:
        means = np.array(
            [
                rng.choice(raw, size=size, replace=True).mean()
                for _ in range(draws)
            ]
        )
        means = means[means <= cap]
        result["sizes"].append(
            {
                "n": int(size),
                "histogram": _histogram(means, bins=25),
                "mean": _round(means.mean(), 2),
                "std": _round(means.std(ddof=1), 2),
                "expected_std": _round(raw.std(ddof=1) / np.sqrt(size), 2),
            }
        )

    return result


def topic_central_limit_theorem(order_values: pd.Series) -> dict:
    """Raw skewed histogram next to bell-shaped sample-mean histograms."""
    clt = clt_histograms(order_values)
    largest = clt["sizes"][-1]

    return {
        "id": "central_limit_theorem",
        "title": "Central Limit Theorem",
        "calculation": {
            "population_mean": clt["raw_mean"],
            "population_std": clt["raw_std"],
            "sample_sizes": [item["n"] for item in clt["sizes"]],
            "draws": clt["draws"],
            "largest_n_mean": largest["mean"],
            "largest_n_std": largest["std"],
        },
        "chart": {"type": "clt", "data": clt},
        "meaning": (
            "Single order values are heavily skewed, but the average of a group of "
            "orders follows a bell curve. The bigger the group, the tighter and "
            "more bell-shaped that curve becomes, which is why averages are so "
            "reliable to work with."
        ),
        "formula": (
            "The mean of n values has standard deviation sigma / sqrt(n), and its "
            "shape approaches a normal curve as n grows, whatever the original "
            "data looks like."
        ),
    }


# --------------------------------------------------------------------------
# Build everything
# --------------------------------------------------------------------------


def build_insights(retail: pd.DataFrame, sessions: pd.DataFrame,
                   groups: dict) -> dict:
    """Compute all 14 topics and save them to results/insights.json.

    `groups` is the payload returned by train_customer_groups, which carries
    the per-customer group label used by the variance topics.
    """
    print("\n[insights] computing the 14 statistics topics")

    sales = retail[retail["is_cancel"] == 0].copy()

    # One row per invoice: its value, its size, its month and its hour
    orders = sales.groupby("InvoiceNo").agg(
        value=("line_total", "sum"),
        items=("Quantity", "sum"),
        month_name=("month_name", "first"),
        hour=("hour", "first"),
    )

    order_values = orders["value"]
    items_per_order = orders["items"]
    order_months = orders["month_name"]

    # Orders per hour, counted across every day the shop was open
    days_open = int(sales["InvoiceDate"].dt.normalize().nunique())
    hourly_counts = (
        sales.groupby("hour")["InvoiceNo"]
        .nunique()
        .reindex(range(24), fill_value=0)
    )
    # One observation per (day, open hour): how many orders arrived in that hour.
    # Hours in which the shop never took an order are excluded, but an hour that
    # was open and simply received no orders is counted as a real 0. Without
    # those zeros the average and the Poisson fit would both be too high.
    days = pd.Index(sales["InvoiceDate"].dt.normalize().unique()).sort_values()
    open_hours = sorted(int(hour) for hour in sales["hour"].unique())
    full_grid = pd.MultiIndex.from_product(
        [days, open_hours], names=["day", "hour"]
    )
    orders_per_hour = (
        sales.assign(day=sales["InvoiceDate"].dt.normalize())
        .groupby(["day", "hour"])["InvoiceNo"]
        .nunique()
        .reindex(full_grid, fill_value=0)
    )

    # Per-customer figures
    invoices_per_customer = sales.groupby("CustomerID")["InvoiceNo"].nunique()

    group_of = {
        customer_id: info["group"]
        for customer_id, info in groups.get("customers", {}).items()
    }
    spend_by_group = (
        sales.groupby("CustomerID")["line_total"]
        .sum()
        .rename("monetary")
        .reset_index()
    )
    spend_by_group["group"] = spend_by_group["CustomerID"].map(group_of).fillna("Other")

    buy_rate = float(
        pd.to_numeric(sessions["Revenue"], errors="coerce").fillna(0).mean()
    )

    topics = [
        topic_median(order_values),
        topic_mode(order_values, items_per_order, order_months),
        topic_variance(spend_by_group),
        topic_std_dev(spend_by_group),
        topic_quartiles(spend_by_group["monetary"]),
        topic_stem_leaf(order_values),
        topic_probability_distribution(invoices_per_customer),
        topic_binomial(buy_rate, int(len(sessions))),
        topic_poisson(orders_per_hour),
        topic_uniform(hourly_counts),
        topic_bayes(sessions),
        topic_linear_regression(
            sales.groupby("CustomerID")["InvoiceNo"].nunique(),
            sales.groupby("CustomerID")["line_total"].sum(),
        ),
        topic_hypothesis_testing(sessions, retail),
        topic_central_limit_theorem(order_values),
    ]

    payload = {
        "generated_from": {
            "orders": int(len(orders)),
            "customers": int(len(invoices_per_customer)),
            "sessions": int(len(sessions)),
            "days_open": days_open,
        },
        "buy_rate": _round(buy_rate, 4),
        "topics": topics,
        "topic_ids": [topic["id"] for topic in topics],
    }

    INSIGHTS_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(INSIGHTS_JSON, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, default=json_default)
    print(f"    wrote {INSIGHTS_JSON.name} with {len(topics)} topics")
    return payload


if __name__ == "__main__":
    # Allows `python backend/stats_module.py` to rebuild the insights alone.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from data_prep import CLEAN_RETAIL_CSV, CLEAN_SESSIONS_CSV  # noqa: E402

    retail_frame = pd.read_csv(CLEAN_RETAIL_CSV, parse_dates=["InvoiceDate"])
    retail_frame["CustomerID"] = retail_frame["CustomerID"].astype(str)
    session_frame = pd.read_csv(CLEAN_SESSIONS_CSV)
    groups_payload = json.loads(
        (INSIGHTS_JSON.parent / "customer_groups.json").read_text(encoding="utf-8")
    )
    build_insights(retail_frame, session_frame, groups_payload)









