"""Train everything the project needs and write the artefacts the API serves.

Run directly:  python backend/train.py

Heavy work happens once, here (BRD section 9). The API only loads the saved
.joblib models and .json results, so every request stays fast.

Outputs
    backend/models/buy_chance.joblib
    backend/models/return_risk.joblib
    backend/results/*.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import (  # noqa: E402
    BOUGHT_TOGETHER_JSON,
    BUY_CHANCE_JSON,
    BUY_CHANCE_MODEL,
    CLEAN_RETAIL_CSV,
    CLEAN_SESSIONS_CSV,
    CUSTOMER_GROUPS_JSON,
    DASHBOARD_JSON,
    LOST_CARTS_JSON,
    MAX_SCATTER_POINTS,
    MIN_SUPPORT,
    RANDOM_SEED,
    RETURN_RISK_JSON,
    RETURN_RISK_MODEL,
    TOP_PRODUCTS_BASKET,
    TOP_PRODUCTS_FORM,
    TOP_PRODUCTS_HEATMAP,
    TOP_PRODUCTS_RISK,
    ensure_dirs,
    json_default,
)

from data_prep import clean_retail_full  # noqa: E402

# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------


def save_json(path: Path, payload) -> None:
    """Write `payload` to `path` as pretty JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, default=json_default)
    print(f"    wrote {path.name}")


def load_clean_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load the cleaned files produced by data_prep.py."""
    for path in (CLEAN_RETAIL_CSV, CLEAN_SESSIONS_CSV):
        if not path.exists():
            raise FileNotFoundError(f"Missing {path}. Run: python backend/data_prep.py")
    retail = pd.read_csv(CLEAN_RETAIL_CSV, parse_dates=["InvoiceDate"])
    retail["CustomerID"] = retail["CustomerID"].astype(str)
    sessions = pd.read_csv(CLEAN_SESSIONS_CSV)
    print(f"    retail: {len(retail):,} rows | sessions: {len(sessions):,} rows")
    return retail, sessions


def pct(part: float, whole: float) -> float:
    """Safe percentage helper (returns 0 when the denominator is 0)."""
    return round(float(part) / float(whole) * 100, 1) if whole else 0.0


# --------------------------------------------------------------------------
# 5.1 Customer Groups (RFM segmentation)
# --------------------------------------------------------------------------

GROUP_ADVICE = {
    "Champions": "Send a thank-you offer and ask for a review.",
    "Loyal": "Reward them with a loyalty discount on their next order.",
    "Big Spenders": "Show them premium products and bundles.",
    "New": "Send a welcome series with a first-order coupon.",
    "At Risk": "Send a win-back email with a limited-time offer.",
    "Lost": "Try a low-cost reactivation campaign, then let them rest.",
}

GROUP_ORDER = ["Champions", "Loyal", "Big Spenders", "New", "At Risk", "Lost"]


def _quartile_score(series: pd.Series, reverse: bool = False) -> pd.Series:
    """Score a metric 1-4 by quartiles.

    `reverse=True` flips the scale so small values score high (used for
    Recency, where fewer days since the last order is better). Ties are broken
    with rank(method="first") so the four bins always fill evenly.
    """
    ranks = series.rank(method="first")
    try:
        codes = pd.qcut(ranks, 4, labels=[1, 2, 3, 4]).astype(int)
    except ValueError:
        codes = pd.Series(2, index=series.index)
    return 5 - codes if reverse else codes


def _quartile_edges(series: pd.Series) -> list[float]:
    """The 25%, 50% and 75% cut-offs of the sampled customers' metric."""
    return [float(series.quantile(q)) for q in (0.25, 0.5, 0.75)]


def _score_with_edges(
    series: pd.Series, edges: list[float], reverse: bool = False
) -> pd.Series:
    """Score 1-4 against quartile cut-offs taken from another series.

    A value below the first cut-off scores 1 and a value above the last one
    scores 4, so customers outside the sample are judged on the same scale.
    `reverse=True` flips the scale (fewer days since the last order is better).
    """
    codes = pd.Series(1, index=series.index, dtype="int64")
    for edge in edges:
        codes += (series > edge).astype("int64")
    return 5 - codes if reverse else codes


def _apply_group_rules(rfm: pd.DataFrame) -> pd.DataFrame:
    """Label each customer's group. Priority order, first match wins (BRD 5.1)."""
    conditions = [
        (rfm["r_score"] >= 3) & (rfm["f_score"] >= 4) & (rfm["m_score"] >= 4),
        (rfm["f_score"] >= 3) & (rfm["r_score"] >= 3),
        rfm["m_score"] == 4,
        (rfm["f_score"] == 1) & (rfm["r_score"] >= 3),
        (rfm["r_score"] <= 2) & (rfm["f_score"] >= 3),
    ]
    rfm = rfm.copy()
    rfm["group"] = np.select(conditions, GROUP_ORDER[:5], default="Lost")
    return rfm


def build_customer_groups(retail: pd.DataFrame) -> pd.DataFrame:
    """Return one row per customer with R, F, M scores and a group label."""
    sales = retail[retail["is_cancel"] == 0].copy()
    reference_date = sales["InvoiceDate"].max() + pd.Timedelta(days=1)

    rfm = (
        sales.groupby("CustomerID")
        .agg(
            last_order=("InvoiceDate", "max"),
            frequency=("InvoiceNo", "nunique"),
            monetary=("line_total", "sum"),
        )
        .reset_index()
    )
    rfm["recency"] = (reference_date - rfm["last_order"]).dt.days
    rfm["r_score"] = _quartile_score(rfm["recency"], reverse=True)
    rfm["f_score"] = _quartile_score(rfm["frequency"])
    rfm["m_score"] = _quartile_score(rfm["monetary"])
    return _apply_group_rules(rfm)


def _full_customer_lookup(
    sample_rfm: pd.DataFrame,
    sample_customers: dict,
    reference_date: pd.Timestamp,
) -> tuple[dict, list[str], str, int | None]:
    """Score every customer in the raw Online Retail file.

    Returns (extra_records, ids_without_completed_orders, scope, population).
    The raw workbook is not shipped in git, so when it is missing the lookup
    stays sample-only and scope is "sample".
    """
    try:
        full = clean_retail_full()
    except FileNotFoundError:
        print("    [warn] raw Online Retail file missing: lookup stays sample-only")
        return {}, [], "sample", None

    all_ids = set(full["CustomerID"])
    sales = full[full["is_cancel"] == 0]
    full_rfm = (
        sales.groupby("CustomerID")
        .agg(
            last_order=("InvoiceDate", "max"),
            frequency=("InvoiceNo", "nunique"),
            monetary=("line_total", "sum"),
        )
        .reset_index()
    )
    full_rfm["recency"] = (reference_date - full_rfm["last_order"]).dt.days
    full_rfm["r_score"] = _score_with_edges(
        full_rfm["recency"], _quartile_edges(sample_rfm["recency"]), reverse=True
    )
    full_rfm["f_score"] = _score_with_edges(
        full_rfm["frequency"], _quartile_edges(sample_rfm["frequency"])
    )
    full_rfm["m_score"] = _score_with_edges(
        full_rfm["monetary"], _quartile_edges(sample_rfm["monetary"])
    )
    full_rfm = _apply_group_rules(full_rfm)

    extra = {
        row.CustomerID: {
            "group": row.group,
            "recency": int(row.recency),
            "frequency": int(row.frequency),
            "monetary": round(float(row.monetary), 2),
            "r_score": int(row.r_score),
            "f_score": int(row.f_score),
            "m_score": int(row.m_score),
        }
        for row in full_rfm.itertuples()
        if row.CustomerID not in sample_customers
    }
    no_completed = sorted(all_ids - set(full_rfm["CustomerID"]), key=int)
    print(f"    full file: {len(all_ids):,} customers, {len(extra):,} extra for the lookup")
    return extra, no_completed, "full", len(all_ids)


def train_customer_groups(retail: pd.DataFrame) -> dict:
    """Build the Customer Groups payload."""
    print("\n[customer groups] segmenting customers")
    rfm = build_customer_groups(retail)

    total_customers = len(rfm)
    total_revenue = float(rfm["monetary"].sum())

    groups = []
    for name in GROUP_ORDER:
        members = rfm[rfm["group"] == name]
        if members.empty:
            continue
        revenue = float(members["monetary"].sum())
        groups.append(
            {
                "group": name,
                "customers": int(len(members)),
                "customer_share": pct(len(members), total_customers),
                "revenue": round(revenue, 2),
                "revenue_share": pct(revenue, total_revenue),
                "avg_spend": round(float(members["monetary"].mean()), 2),
                "avg_recency": round(float(members["recency"].mean()), 1),
                "avg_frequency": round(float(members["frequency"].mean()), 1),
                "advice": GROUP_ADVICE[name],
            }
        )

    top = max(groups, key=lambda g: g["revenue_share"])
    headline = f"Your {top['group']} bring in {top['revenue_share']:.0f}% of revenue"

    sample = rfm.sample(n=min(MAX_SCATTER_POINTS, len(rfm)), random_state=RANDOM_SEED)
    scatter = [
        {
            "customer_id": row.CustomerID,
            "frequency": int(row.frequency),
            "monetary": round(float(row.monetary), 2),
            "recency": int(row.recency),
            "group": row.group,
        }
        for row in sample.itertuples()
    ]

    customers = {
        row.CustomerID: {
            "group": row.group,
            "recency": int(row.recency),
            "frequency": int(row.frequency),
            "monetary": round(float(row.monetary), 2),
            "r_score": int(row.r_score),
            "f_score": int(row.f_score),
            "m_score": int(row.m_score),
        }
        for row in rfm.itertuples()
    }

    # The charts stay on the 1,000-customer sample, but the search box should
    # accept every customer in the raw file. The extra customers are scored
    # with the sample's quartile cut-offs, and the sample wins on overlap.
    sales = retail[retail["is_cancel"] == 0]
    reference_date = sales["InvoiceDate"].max() + pd.Timedelta(days=1)
    extra, no_completed, lookup_scope, population = _full_customer_lookup(
        rfm, customers, reference_date
    )
    lookup = {**extra, **customers}
    lookup_ids = sorted(lookup, key=int)

    payload = {
        "headline": headline,
        "total_customers": total_customers,
        "total_revenue": round(total_revenue, 2),
        "groups": groups,
        "group_order": [g["group"] for g in groups],
        "scatter": scatter,
        "lookup_customers": len(lookup),
        "lookup_scope": lookup_scope,
        "population_customers": population,
        "lookup_min": lookup_ids[0],
        "lookup_max": lookup_ids[-1],
        "no_completed_orders": no_completed,
        "customers": lookup,
        "notes": "Customers are grouped by how recently, how often and how much they buy.",
    }
    save_json(CUSTOMER_GROUPS_JSON, payload)
    print(f"    {total_customers:,} customers in {len(groups)} groups")
    print(
        f"    lookup: {len(lookup):,} customers ({lookup_scope}), "
        f"{len(no_completed):,} with no completed orders"
    )
    return payload


# --------------------------------------------------------------------------
# 5.2 Buy Chance (purchase probability)
# --------------------------------------------------------------------------

# Columns the model actually uses (BRD section 5.2)
BUY_FEATURES = [
    "ProductRelated",
    "ProductRelated_Duration",
    "BounceRates",
    "ExitRates",
    "PageValues",
    "SpecialDay",
    "Month",
    "VisitorType",
    "Weekend",
]
BUY_NUMERIC = [
    "ProductRelated",
    "ProductRelated_Duration",
    "BounceRates",
    "ExitRates",
    "PageValues",
    "SpecialDay",
    "Weekend",
]
BUY_CATEGORICAL = ["Month", "VisitorType"]

# Friendly names shown on the main page (no technical words)
BUY_FRIENDLY = {
    "ProductRelated": "Products viewed",
    "ProductRelated_Duration": "Minutes browsing",
    "BounceRates": "Left without interacting",
    "ExitRates": "Pages where they left",
    "PageValues": "High-value pages",
    "SpecialDay": "Special day",
    "Month": "Month",
    "VisitorType": "Visitor",
    "Weekend": "Weekend",
}


def _make_classifier(kind: str):
    """Build a logistic regression or random forest classifier."""
    if kind == "rf":
        return RandomForestClassifier(
            n_estimators=200,
            max_depth=10,
            class_weight="balanced",
            random_state=RANDOM_SEED,
            n_jobs=-1,
        )
    return LogisticRegression(
        max_iter=2000, class_weight="balanced", random_state=RANDOM_SEED
    )


def _make_pipeline(kind: str, numeric: list[str], categorical: list[str]) -> Pipeline:
    """Scale numbers, one-hot encode categories, then classify."""
    transformers = [("num", StandardScaler(), numeric)]
    if categorical:
        transformers.append(
            ("cat", OneHotEncoder(handle_unknown="ignore"), categorical)
        )
    return Pipeline(
        [
            ("prep", ColumnTransformer(transformers, remainder="drop")),
            ("model", _make_classifier(kind)),
        ]
    )


def _feature_names(pipeline: Pipeline) -> list[str]:
    """Readable names for the transformed columns of a fitted pipeline."""
    prep: ColumnTransformer = pipeline.named_steps["prep"]
    try:
        return list(prep.get_feature_names_out())
    except Exception:  # noqa: BLE001
        return []


def _strip_prefix(name: str) -> str:
    """Turn 'num__ProductRelated' or 'cat__Month_May' into a base column name."""
    raw = name.split("__", 1)[-1]
    for base in sorted(
        list(BUY_FRIENDLY) + ["country_group", "weekday_name"], key=len, reverse=True
    ):
        if raw == base or raw.startswith(base + "_"):
            return base
    return raw


def _friendly_factor(base: str, raw: str) -> str:
    """Friendly label for one transformed column."""
    label = BUY_FRIENDLY.get(base, base)
    if "_" in raw and raw.startswith(base + "_"):
        value = raw[len(base) + 1 :]
        return f"{label}: {value}"
    return label


def train_buy_chance(sessions: pd.DataFrame) -> dict:
    """Train the purchase-probability model and write its artefacts."""
    print("\n[buy chance] training purchase model")

    data = sessions.copy()
    for column in ("Revenue", "Weekend"):
        data[column] = pd.to_numeric(data[column], errors="coerce").fillna(0).astype(int)
    data["Month"] = data["Month"].astype(str)
    data["VisitorType"] = data["VisitorType"].astype(str)

    features = data[BUY_FEATURES]
    target = data["Revenue"]

    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.2, random_state=RANDOM_SEED, stratify=target
    )

    # Compare logistic regression with a random forest, keep the better ROC-AUC
    candidates = {}
    for kind in ("logreg", "rf"):
        pipeline = _make_pipeline(kind, BUY_NUMERIC, BUY_CATEGORICAL)
        pipeline.fit(x_train, y_train)
        probabilities = pipeline.predict_proba(x_test)[:, 1]
        auc = roc_auc_score(y_test, probabilities)
        acc = accuracy_score(y_test, pipeline.predict(x_test))
        candidates[kind] = {"pipeline": pipeline, "auc": auc, "accuracy": acc}
        print(f"    {kind}: ROC-AUC {auc:.3f} | accuracy {acc:.3f}")

    best_kind = max(candidates, key=lambda k: candidates[k]["auc"])
    best = candidates[best_kind]
    pipeline = best["pipeline"]
    print(f"    chosen model: {best_kind}")

    # Key factors: strongest standardised effects from the chosen model
    names = _feature_names(pipeline)
    model = pipeline.named_steps["model"]
    if hasattr(model, "coef_"):
        weights = np.abs(model.coef_[0])
    else:
        weights = np.asarray(model.feature_importances_, dtype=float)

    grouped: dict[str, float] = {}
    for name, weight in zip(names, weights):
        base = _strip_prefix(name)
        grouped[base] = grouped.get(base, 0.0) + float(weight)

    total_weight = sum(grouped.values()) or 1.0
    factors = [
        {
            "name": BUY_FRIENDLY.get(base, base),
            "key": base,
            "weight": round(weight / total_weight * 100, 1),
        }
        for base, weight in sorted(grouped.items(), key=lambda kv: kv[1], reverse=True)
    ][:5]

    # Defaults for the friendly form
    non_zero_pages = data.loc[data["PageValues"] > 0, "PageValues"]
    page_value_yes = float(non_zero_pages.median()) if len(non_zero_pages) else 0.0

    defaults = {
        "products_viewed": int(round(float(data["ProductRelated"].median()))),
        "minutes_browsing": round(float(data["ProductRelated_Duration"].median()) / 60, 1),
        "bounce_rate": float(data["BounceRates"].median()),
        "exit_rate": float(data["ExitRates"].median()),
        "special_day": float(data["SpecialDay"].median()),
        "page_value_yes": page_value_yes,
        "months": sorted(data["Month"].unique().tolist()),
        "visitor_types": sorted(data["VisitorType"].unique().tolist()),
        "max_products": int(data["ProductRelated"].max()),
        "max_minutes": round(float(data["ProductRelated_Duration"].max()) / 60, 1),
    }

    payload = {
        "model_name": best_kind,
        "metrics": {
            "roc_auc": round(float(best["auc"]), 3),
            "accuracy": round(float(best["accuracy"]), 3),
        },
        "factors": factors,
        "defaults": defaults,
        "base_rate": round(float(target.mean()), 4),
        "rows": int(len(data)),
    }
    save_json(BUY_CHANCE_JSON, payload)

    BUY_CHANCE_MODEL.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, BUY_CHANCE_MODEL)
    print(f"    wrote {BUY_CHANCE_MODEL.name}")
    return payload


# --------------------------------------------------------------------------
# 5.3 Lost Carts (session funnel)
# --------------------------------------------------------------------------


def train_lost_carts(sessions: pd.DataFrame) -> dict:
    """Build the honest session funnel and its breakdowns."""
    print("\n[lost carts] building the session funnel")

    data = sessions.copy()
    data["Revenue"] = pd.to_numeric(data["Revenue"], errors="coerce").fillna(0).astype(int)

    # Stage flags, exactly as labelled in the BRD
    visited = pd.Series(True, index=data.index)
    browsed = (data["ProductRelated"] >= 1) & (data["BounceRates"] < 1)
    high_interest = data["PageValues"] > 0
    bought = data["Revenue"] == 1

    # A session only reaches a later stage if it reached the earlier ones
    stage_masks = {
        "Visited": visited,
        "Browsed Products": visited & browsed,
        "High Interest": visited & browsed & high_interest,
        "Bought": visited & browsed & high_interest & bought,
    }

    total = int(len(data))
    stages = []
    previous = total
    for name, mask in stage_masks.items():
        count = int(mask.sum())
        stages.append(
            {
                "stage": name,
                "count": count,
                "share_of_all": pct(count, total),
                "lost_from_previous": previous - count,
                "lost_share": pct(previous - count, previous),
            }
        )
        previous = count

    # Where shoppers leave, by month and by visitor type
    def lost_breakdown(column: str, label_map: dict | None = None) -> list[dict]:
        rows = []
        for value, group in data.groupby(column):
            group_total = len(group)
            group_bought = int((group["Revenue"] == 1).sum())
            rows.append(
                {
                    "label": (label_map or {}).get(value, str(value)),
                    "sessions": int(group_total),
                    "bought": group_bought,
                    "lost_share": pct(group_total - group_bought, group_total),
                }
            )
        return sorted(rows, key=lambda r: r["sessions"], reverse=True)

    visitor_map = {
        "New_Visitor": "New",
        "Returning_Visitor": "Returning",
        "Other": "Other",
    }
    by_month = lost_breakdown("Month")
    by_visitor = lost_breakdown("VisitorType", visitor_map)

    # Headline: the step that loses the most people
    worst = max(stages[1:], key=lambda s: s["lost_share"], default=None)
    if worst:
        headline = f"Most shoppers leave at the '{worst['stage']}' step"
    else:
        headline = "Most shoppers leave before showing high interest"

    payload = {
        "headline": headline,
        "total_sessions": total,
        "stages": stages,
        "by_month": by_month,
        "by_visitor": by_visitor,
        "note": "Based on website visit data, not actual cart clicks.",
    }
    save_json(LOST_CARTS_JSON, payload)
    print(f"    {total:,} sessions -> {len(stages)} funnel stages")
    return payload


# --------------------------------------------------------------------------
# 5.4 Return Risk (cancellation probability)
# --------------------------------------------------------------------------

RISK_NUMERIC = ["abs_quantity", "UnitPrice", "product_cancel_rate", "month", "weekday", "hour"]
RISK_CATEGORICAL = ["country_group"]

MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def train_return_risk(retail: pd.DataFrame) -> dict:
    """Train the cancellation model on all lines, cancellations included."""
    print("\n[return risk] training cancellation model")

    data = retail.copy()
    data["abs_quantity"] = data["Quantity"].abs()
    data["country_group"] = data["Country"].where(
        data["Country"] == "United Kingdom", "Other"
    )
    data["Description"] = data["Description"].fillna("").astype(str)
    data = data[data["Description"] != ""].copy()

    # Split first, then compute the product cancel rate on the training split
    # only, so test rows never see their own outcome (no leakage).
    train_idx, test_idx = train_test_split(
        data.index, test_size=0.2, random_state=RANDOM_SEED, stratify=data["is_cancel"]
    )
    train_part, test_part = data.loc[train_idx], data.loc[test_idx]

    product_stats = train_part.groupby("Description").agg(
        lines=("is_cancel", "size"), cancels=("is_cancel", "sum")
    )
    overall_rate = float(train_part["is_cancel"].mean())
    smoothing = 20  # pull small products towards the overall rate
    product_stats["rate"] = (
        product_stats["cancels"] + smoothing * overall_rate
    ) / (product_stats["lines"] + smoothing)
    rate_map = product_stats["rate"].to_dict()

    def add_rate(frame: pd.DataFrame) -> pd.DataFrame:
        frame = frame.copy()
        frame["product_cancel_rate"] = frame["Description"].map(rate_map).fillna(overall_rate)
        return frame

    train_part, test_part = add_rate(train_part), add_rate(test_part)

    features = RISK_NUMERIC + RISK_CATEGORICAL
    x_train, y_train = train_part[features], train_part["is_cancel"]
    x_test, y_test = test_part[features], test_part["is_cancel"]

    candidates = {}
    for kind in ("logreg", "rf"):
        pipeline = _make_pipeline(kind, RISK_NUMERIC, RISK_CATEGORICAL)
        pipeline.fit(x_train, y_train)
        probabilities = pipeline.predict_proba(x_test)[:, 1]
        auc = roc_auc_score(y_test, probabilities)
        acc = accuracy_score(y_test, pipeline.predict(x_test))
        candidates[kind] = {"pipeline": pipeline, "auc": auc, "accuracy": acc}
        print(f"    {kind}: ROC-AUC {auc:.3f} | accuracy {acc:.3f}")

    best_kind = max(candidates, key=lambda k: candidates[k]["auc"])
    best = candidates[best_kind]
    pipeline = best["pipeline"]
    print(f"    chosen model: {best_kind}")

    # Charts: cancel rate by month and by country group
    by_month = (
        data.groupby("month_name")
        .agg(lines=("is_cancel", "size"), cancels=("is_cancel", "sum"))
        .reset_index()
    )
    by_month["order"] = by_month["month_name"].apply(
        lambda m: MONTH_NAMES.index(m) if m in MONTH_NAMES else 99
    )
    by_month = by_month.sort_values("order")
    month_rows = [
        {"label": row.month_name, "lines": int(row.lines), "rate": pct(row.cancels, row.lines)}
        for row in by_month.itertuples()
    ]

    by_country = (
        data.groupby("country_group")
        .agg(lines=("is_cancel", "size"), cancels=("is_cancel", "sum"))
        .reset_index()
    )
    country_rows = [
        {"label": row.country_group, "lines": int(row.lines), "rate": pct(row.cancels, row.lines)}
        for row in by_country.itertuples()
    ]

    # Top risky products (only products with enough lines to be meaningful)
    product_table = (
        data.groupby("Description")
        .agg(lines=("is_cancel", "size"), cancels=("is_cancel", "sum"))
        .reset_index()
    )
    product_table = product_table[product_table["lines"] >= 20].copy()
    product_table["rate"] = product_table["cancels"] / product_table["lines"] * 100
    risky = product_table.sort_values("rate", ascending=False).head(TOP_PRODUCTS_RISK)
    risky_rows = [
        {
            "product": row.Description,
            "lines": int(row.lines),
            "cancels": int(row.cancels),
            "rate": round(float(row.rate), 1),
        }
        for row in risky.itertuples()
    ]

    # Products offered in the form: the most frequent ones
    form_products = (
        data.groupby("Description").size().sort_values(ascending=False)
        .head(TOP_PRODUCTS_FORM).index.tolist()
    )
    product_rates = {
        row.Description: round(float(row.rate), 1) for row in product_table.itertuples()
    }

    payload = {
        "model_name": best_kind,
        "metrics": {
            "roc_auc": round(float(best["auc"]), 3),
            "accuracy": round(float(best["accuracy"]), 3),
        },
        "overall_rate": round(overall_rate * 100, 1),
        # Exactly the smoothed rates the model was trained with, so the API can
        # reproduce the product_cancel_rate feature at prediction time.
        "model_product_rates": {
            str(name): round(float(value), 5) for name, value in rate_map.items()
        },
        "model_overall_rate": round(overall_rate, 5),
        "by_month": month_rows,
        "by_country": country_rows,
        "risky_products": risky_rows,
        "products": form_products,
        "product_rates": product_rates,
        "defaults": {
            "quantity": int(round(float(data["abs_quantity"].median()))),
            "unit_price": round(float(data["UnitPrice"].median()), 2),
            "countries": ["United Kingdom", "Other"],
            "max_quantity": int(data["abs_quantity"].quantile(0.99)),
            "max_price": round(float(data["UnitPrice"].quantile(0.99)), 2),
            # Used when the form does not ask the user for a date
            "month": int(data["month"].median()),
            "weekday": int(data["weekday"].median()),
            "hour": int(data["hour"].median()),
        },
        "rows": int(len(data)),
        "note": "Cancellations are used as a stand-in for returns.",
    }
    save_json(RETURN_RISK_JSON, payload)

    RETURN_RISK_MODEL.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, RETURN_RISK_MODEL)
    print(f"    wrote {RETURN_RISK_MODEL.name}")
    return payload


# --------------------------------------------------------------------------
# 5.5 Bought Together (market basket)
# --------------------------------------------------------------------------


def _strength_label(lift: float) -> str:
    """Plain-language strength label for a lift value."""
    if lift >= 2.0:
        return "Strong"
    if lift >= 1.2:
        return "Good"
    return "Weak"


def train_bought_together(retail: pd.DataFrame) -> dict:
    """Run apriori on the top products and store friendly rules."""
    print("\n[bought together] mining basket rules")

    from mlxtend.frequent_patterns import apriori, association_rules
    from mlxtend.preprocessing import TransactionEncoder

    sales = retail[(retail["is_cancel"] == 0) & (retail["Description"] != "")].copy()

    top_products = (
        sales.groupby("Description").size().sort_values(ascending=False)
        .head(TOP_PRODUCTS_BASKET).index.tolist()
    )
    sales = sales[sales["Description"].isin(set(top_products))]

    # One row per invoice, listing the products it contains
    baskets = sales.groupby("InvoiceNo")["Description"].apply(list).tolist()
    print(f"    {len(baskets):,} baskets over {len(top_products)} products")

    encoder = TransactionEncoder()
    matrix = encoder.fit(baskets).transform(baskets)
    basket_frame = pd.DataFrame(matrix, columns=encoder.columns_)

    # Tune min_support downwards until rules appear (BRD: "tune so rules exist")
    support = MIN_SUPPORT
    rules = pd.DataFrame()
    for attempt in range(6):
        frequent = apriori(basket_frame, min_support=support, use_colnames=True)
        if not frequent.empty:
            candidate = association_rules(frequent, metric="confidence", min_threshold=0.3)
            if not candidate.empty:
                rules = candidate
                break
        support = round(support / 2, 4)
        print(f"    no rules at higher support, retrying at {support}")

    if rules.empty:
        print("    WARNING: no association rules could be found")
        payload = {
            "headline": "Not enough repeat product pairs to suggest bundles yet",
            "rules": [],
            "products": [],
            "all_products": sorted(top_products),
            "partners": {},
            "heatmap": {"products": [], "matrix": []},
            "min_support": support,
            "baskets": len(baskets),
        }
        save_json(BOUGHT_TOGETHER_JSON, payload)
        return payload

    rules = rules.sort_values("confidence", ascending=False)

    def clean(itemset) -> str:
        return ", ".join(sorted(str(item) for item in itemset))

    rule_rows = []
    partners: dict[str, list[dict]] = {}
    for row in rules.itertuples():
        antecedents = clean(row.antecedents)
        consequents = clean(row.consequents)
        # Keep the table readable: single-product rules only
        if len(row.antecedents) != 1 or len(row.consequents) != 1:
            continue
        rule_rows.append(
            {
                "if_buy": antecedents,
                "also_buy": consequents,
                "confidence": round(float(row.confidence) * 100, 1),
                "lift": round(float(row.lift), 2),
                "strength": _strength_label(float(row.lift)),
                "support": round(float(row.support) * 100, 2),
            }
        )
        partners.setdefault(antecedents, []).append(
            {
                "product": consequents,
                "confidence": round(float(row.confidence) * 100, 1),
                "lift": round(float(row.lift), 2),
                "strength": _strength_label(float(row.lift)),
            }
        )

    # Top 5 partners per product
    partners = {
        product: sorted(items, key=lambda r: r["confidence"], reverse=True)[:5]
        for product, items in partners.items()
    }

    # Co-occurrence heatmap of the top 15 products
    heat_products = (
        sales.groupby("Description").size().sort_values(ascending=False)
        .head(TOP_PRODUCTS_HEATMAP).index.tolist()
    )
    sub = basket_frame[heat_products].astype(int)
    co_matrix = (sub.T @ sub).values.tolist()

    best = rule_rows[0] if rule_rows else None
    headline = (
        f"Shoppers who buy '{best['if_buy']}' also buy '{best['also_buy']}' "
        f"{best['confidence']:.0f}% of the time"
        if best
        else "Bundle the products that appear together most often"
    )

    payload = {
        "headline": headline,
        "rules": rule_rows[:200],
        # Only products that actually have partners are offered in the
        # "Pick a product" dropdown, so every choice returns suggestions.
        "products": sorted(partners),
        "all_products": sorted(top_products),
        "partners": partners,
        "heatmap": {"products": heat_products, "matrix": co_matrix},
        "min_support": support,
        "baskets": len(baskets),
    }
    save_json(BOUGHT_TOGETHER_JSON, payload)
    print(f"    {len(rule_rows)} single-product rules at min_support={support}")
    return payload


# --------------------------------------------------------------------------
# 5.6 Dashboard
# --------------------------------------------------------------------------


def train_dashboard(
    retail: pd.DataFrame, sessions: pd.DataFrame, groups: dict
) -> dict:
    """KPI cards plus the monthly revenue trend."""
    print("\n[dashboard] computing KPIs")

    sales = retail[retail["is_cancel"] == 0]
    revenue = float(sales["line_total"].sum())
    customers = int(sales["CustomerID"].nunique())
    buy_rate = float(pd.to_numeric(sessions["Revenue"], errors="coerce").fillna(0).mean())
    cancel_rate = float(retail["is_cancel"].mean())

    monthly = (
        sales.assign(period=sales["InvoiceDate"].dt.to_period("M").astype(str))
        .groupby("period")
        .agg(revenue=("line_total", "sum"), orders=("InvoiceNo", "nunique"))
        .reset_index()
        .sort_values("period")
    )
    trend = [
        {
            "month": row.period,
            "revenue": round(float(row.revenue), 2),
            "orders": int(row.orders),
        }
        for row in monthly.itertuples()
    ]

    payload = {
        "kpis": {
            "customers": customers,
            "revenue": round(revenue, 2),
            "buy_rate": round(buy_rate * 100, 1),
            "cancel_rate": round(cancel_rate * 100, 1),
        },
        "trend": trend,
        "sessions": int(len(sessions)),
        "orders": int(sales["InvoiceNo"].nunique()),
        "group_count": len(groups.get("groups", [])),
    }
    save_json(DASHBOARD_JSON, payload)
    print(f"    {customers:,} customers | revenue {revenue:,.0f}")
    return payload


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------


def main() -> int:
    ensure_dirs()
    print("E-Commerce Customer Behavior training pipeline")
    print("=" * 60)

    retail, sessions = load_clean_data()

    groups = train_customer_groups(retail)
    train_buy_chance(sessions)
    train_lost_carts(sessions)
    train_return_risk(retail)
    train_bought_together(retail)
    train_dashboard(retail, sessions, groups)

    # The Insights page numbers are computed by stats_module.py
    from stats_module import build_insights

    build_insights(retail, sessions, groups)

    print("\n" + "=" * 60)
    print("Training finished. Models and results are ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


