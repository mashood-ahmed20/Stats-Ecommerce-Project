"""FastAPI app for E-Commerce Customer Behavior.

Run directly:  python backend/main.py   (or `uvicorn backend.main:app`)

Design rule (BRD section 9): all heavy work happens once in train.py. This app
only loads the saved .joblib models and .json results at start-up, so every
request is fast. The built frontend in frontend/dist is served from the same
process, with an SPA fallback to index.html.
"""

from __future__ import annotations

import json
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import (  # noqa: E402
    BOUGHT_TOGETHER_JSON,
    BUY_CHANCE_JSON,
    BUY_CHANCE_MODEL,
    CITATIONS,
    CUSTOMER_GROUPS_JSON,
    DASHBOARD_JSON,
    FRONTEND_DIST,
    INSIGHTS_JSON,
    LEVEL_HIGH,
    LEVEL_LOW,
    LOST_CARTS_JSON,
    RETURN_RISK_JSON,
    RETURN_RISK_MODEL,
)

# --------------------------------------------------------------------------
# Loaded artefacts
# --------------------------------------------------------------------------


class Store:
    """Holds everything the API serves, loaded once at start-up."""

    def __init__(self) -> None:
        self.results: dict[str, Any] = {}
        self.models: dict[str, Any] = {}
        self.errors: list[str] = []
        self._loaded = False

    def load(self) -> None:
        # Idempotent: safe if called more than once (restarts, lazy runtimes)
        if self._loaded:
            return
        sources = {
            "dashboard": DASHBOARD_JSON,
            "customer_groups": CUSTOMER_GROUPS_JSON,
            "buy_chance": BUY_CHANCE_JSON,
            "lost_carts": LOST_CARTS_JSON,
            "return_risk": RETURN_RISK_JSON,
            "bought_together": BOUGHT_TOGETHER_JSON,
            "insights": INSIGHTS_JSON,
        }
        for key, path in sources.items():
            try:
                self.results[key] = json.loads(path.read_text(encoding="utf-8"))
            except Exception as exc:  # noqa: BLE001
                self.results[key] = None
                self.errors.append(f"{path.name}: {exc}")

        for key, path in (
            ("buy_chance", BUY_CHANCE_MODEL),
            ("return_risk", RETURN_RISK_MODEL),
        ):
            try:
                self.models[key] = joblib.load(path)
            except Exception as exc:  # noqa: BLE001
                self.models[key] = None
                self.errors.append(f"{path.name}: {exc}")

        if self.errors:
            print("\n[!] Some artefacts are missing. Run: python backend/train.py")
            for message in self.errors:
                print(f"    {message}")
        else:
            print("    all models and results loaded")
        self._loaded = True

    def require(self, key: str) -> Any:
        """Return a loaded result or raise a friendly 503."""
        value = self.results.get(key)
        if value is None:
            raise HTTPException(
                status_code=503,
                detail=(
                    "This data has not been generated yet. "
                    "Run: python backend/train.py"
                ),
            )
        return value

    def require_model(self, key: str) -> Any:
        model = self.models.get(key)
        if model is None:
            raise HTTPException(
                status_code=503,
                detail="This model has not been trained yet. Run: python backend/train.py",
            )
        return model


store = Store()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    print("E-Commerce Customer Behavior API starting")
    store.load()
    yield


app = FastAPI(
    title="E-Commerce Customer Behavior",
    description="Ecommerce shopper behaviour, explained in plain language.",
    version="1.0.0",
    lifespan=lifespan,
)

# Dev only: the Vite dev server runs on another port.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def level_for(probability: float) -> str:
    """Low / Medium / High label using the shared thresholds."""
    if probability < LEVEL_LOW:
        return "Low"
    if probability <= LEVEL_HIGH:
        return "Medium"
    return "High"


# --------------------------------------------------------------------------
# Request bodies
# --------------------------------------------------------------------------


class BuyChanceRequest(BaseModel):
    """Friendly form fields for the Buy Chance page (no technical names)."""

    products_viewed: int = Field(1, ge=0, le=500)
    minutes_browsing: float = Field(0, ge=0)
    visitor: str = "Returning_Visitor"
    month: str = "May"
    weekend: bool = False
    high_value_pages: bool = False
    # Optional fine-tuning; the page leaves these at the dataset medians
    bounce_rate: float | None = None
    exit_rate: float | None = None
    special_day: float | None = None


class ReturnRiskRequest(BaseModel):
    """Friendly form fields for the Return Risk page."""

    product: str
    quantity: int = Field(1, ge=1)
    unit_price: float = Field(1.0, ge=0)
    country: str = "United Kingdom"
    # Optional; the page leaves these at the dataset medians
    month: int | None = None
    weekday: int | None = None
    hour: int | None = None


class BinomialRequest(BaseModel):
    n: int = Field(20, ge=1, le=1000)
    k: int = Field(3, ge=0, le=1000)
    p: float | None = None


class PoissonRequest(BaseModel):
    k: int = Field(3, ge=0, le=200)
    lam: float | None = None


class BayesRequest(BaseModel):
    prior: float = Field(0.15, ge=0.0001, le=0.9999)
    likelihood: float = Field(0.6, ge=0, le=1)
    false_rate: float = Field(0.1, ge=0, le=1)


# --------------------------------------------------------------------------
# Health and dashboard
# --------------------------------------------------------------------------


@app.get("/api/health")
def health() -> dict:
    """Status check used by launcher.py before opening the browser."""
    ready = all(value is not None for value in store.results.values()) and all(
        value is not None for value in store.models.values()
    )
    return {
        "status": "ok",
        "ready": ready,
        "missing": list(store.errors),
        "citations": CITATIONS,
    }


@app.get("/api/dashboard")
def dashboard() -> dict:
    """KPI cards and the monthly revenue trend."""
    return store.require("dashboard")


# --------------------------------------------------------------------------
# 5.1 Customer Groups
# --------------------------------------------------------------------------


@app.get("/api/customer-groups")
def customer_groups() -> dict:
    """Group summary, scatter sample and the group table."""
    payload = dict(store.require("customer_groups"))
    # The per-customer lookup is large and only needed by the search box
    payload.pop("customers", None)
    payload.pop("no_completed_orders", None)
    return payload


def _customer_key(raw: str) -> str:
    """Turn what the user typed into the key used by the lookup.

    " 17967 " -> "17967", "17967.0" -> "17967", "017967" -> "17967".
    """
    text = raw.strip()
    if text.endswith(".0"):
        text = text[:-2]
    return text.lstrip("0") or text


@app.get("/api/customer-groups/{customer_id}")
def one_customer(customer_id: str) -> dict:
    """One customer's group and scores."""
    payload = store.require("customer_groups")
    customers = payload.get("customers", {})
    typed = customer_id.strip()
    key = _customer_key(typed)
    record = customers.get(key) or customers.get(typed)
    if record is not None:
        return {"customer_id": key, **record}

    if key in payload.get("no_completed_orders", []):
        raise HTTPException(
            status_code=404,
            detail=(
                f"Customer {key} has no completed orders (only cancellations), "
                "so there is no group to show."
            ),
        )

    lookup_customers = payload.get("lookup_customers")
    lookup_min = payload.get("lookup_min")
    lookup_max = payload.get("lookup_max")
    if lookup_customers and lookup_min and lookup_max:
        scope = payload.get("lookup_scope", "sample")
        where = (
            f"all {lookup_customers:,} customers in the online-retail file"
            if scope == "full"
            else f"the {lookup_customers:,} customers in the dashboard's sample"
        )
        detail = (
            f"No customer with that ID. The lookup covers {where} "
            f"(IDs {lookup_min} to {lookup_max})."
        )
    else:
        detail = "No customer with that ID."
    raise HTTPException(status_code=404, detail=detail)


# --------------------------------------------------------------------------
# 5.2 Buy Chance
# --------------------------------------------------------------------------


@app.get("/api/buy-chance/info")
def buy_chance_info() -> dict:
    """Form defaults, key factors and model metrics."""
    return store.require("buy_chance")


@app.post("/api/buy-chance/predict")
def buy_chance_predict(request: BuyChanceRequest) -> dict:
    """Purchase probability for one visitor."""
    info = store.require("buy_chance")
    model = store.require_model("buy_chance")
    defaults = info.get("defaults", {})

    row = {
        "ProductRelated": request.products_viewed,
        "ProductRelated_Duration": request.minutes_browsing * 60.0,
        "BounceRates": (
            request.bounce_rate
            if request.bounce_rate is not None
            else defaults.get("bounce_rate", 0.0)
        ),
        "ExitRates": (
            request.exit_rate
            if request.exit_rate is not None
            else defaults.get("exit_rate", 0.0)
        ),
        "PageValues": (
            defaults.get("page_value_yes", 0.0) if request.high_value_pages else 0.0
        ),
        "SpecialDay": (
            request.special_day
            if request.special_day is not None
            else defaults.get("special_day", 0.0)
        ),
        "Weekend": int(bool(request.weekend)),
        "Month": request.month,
        "VisitorType": request.visitor,
    }
    frame = pd.DataFrame([row])
    probability = float(model.predict_proba(frame)[0, 1])

    level = level_for(probability)
    if level == "High":
        sentence = (
            "This visitor looks very likely to buy. "
            "Offer help early and make checkout easy."
        )
    elif level == "Medium":
        sentence = (
            "This visitor might buy. A small nudge such as free shipping could tip them."
        )
    else:
        sentence = (
            "This visitor is unlikely to buy. "
            "A friendly reminder or a small offer may help."
        )

    return {
        "probability": round(probability * 100, 1),
        "level": level,
        "sentence": sentence,
        "base_rate": info.get("base_rate"),
    }


# --------------------------------------------------------------------------
# 5.3 Lost Carts
# --------------------------------------------------------------------------


@app.get("/api/lost-carts")
def lost_carts() -> dict:
    """The honest session funnel and its breakdowns."""
    return store.require("lost_carts")


# --------------------------------------------------------------------------
# 5.4 Return Risk
# --------------------------------------------------------------------------


@app.get("/api/return-risk/info")
def return_risk_info() -> dict:
    """Rates, risky products and the product list for the form."""
    payload = dict(store.require("return_risk"))
    # The full training rate map is an internal detail
    payload.pop("model_product_rates", None)
    return payload


@app.post("/api/return-risk/predict")
def return_risk_predict(request: ReturnRiskRequest) -> dict:
    """Cancellation probability for one order line."""
    info = store.require("return_risk")
    model = store.require_model("return_risk")
    defaults = info.get("defaults", {})

    rates = info.get("model_product_rates", {})
    overall = float(info.get("model_overall_rate", 0.0))
    product_rate = float(rates.get(request.product, overall))

    row = {
        "abs_quantity": int(request.quantity),
        "UnitPrice": float(request.unit_price),
        "product_cancel_rate": product_rate,
        "month": int(
            request.month if request.month is not None else defaults.get("month", 6)
        ),
        "weekday": int(
            request.weekday
            if request.weekday is not None
            else defaults.get("weekday", 2)
        ),
        "hour": int(request.hour if request.hour is not None else defaults.get("hour", 12)),
        "country_group": (
            "United Kingdom" if request.country == "United Kingdom" else "Other"
        ),
    }
    frame = pd.DataFrame([row])
    probability = float(model.predict_proba(frame)[0, 1])

    level = level_for(probability)
    if level == "High":
        sentence = (
            "This order line has a high chance of being cancelled. "
            "Check the details before it ships."
        )
    elif level == "Medium":
        sentence = (
            "This order line has a moderate chance of being cancelled. "
            "A quick confirmation is worth it."
        )
    else:
        sentence = "This order line is unlikely to be cancelled."

    return {
        "probability": round(probability * 100, 1),
        "level": level,
        "sentence": sentence,
        "product_rate": round(product_rate * 100, 1),
        "overall_rate": info.get("overall_rate"),
    }


# --------------------------------------------------------------------------
# 5.5 Bought Together
# --------------------------------------------------------------------------


@app.get("/api/bought-together")
def bought_together() -> dict:
    """Rules and the co-occurrence heatmap."""
    return store.require("bought_together")


@app.get("/api/bought-together/{product}")
def bought_together_partners(product: str) -> dict:
    """Top 5 partners for one product."""
    payload = store.require("bought_together")
    partners = payload.get("partners", {})
    if product not in partners:
        # Product names arrive lower-cased from some browsers
        match = next((name for name in partners if name.lower() == product.lower()), None)
        if match is None:
            raise HTTPException(
                status_code=404, detail="No partners found for that product."
            )
        product = match
    return {"product": product, "partners": partners[product][:5]}


# --------------------------------------------------------------------------
# 6. Insights
# --------------------------------------------------------------------------


@app.get("/api/insights")
def insights() -> dict:
    """All 14 statistics topics."""
    return store.require("insights")


@app.post("/api/insights/binomial")
def insights_binomial(request: BinomialRequest) -> dict:
    """Interactive binomial calculator."""
    from stats_module import binomial_calc

    payload = store.require("insights")
    p = request.p if request.p is not None else float(payload.get("buy_rate", 0.15))
    return binomial_calc(request.n, request.k, p)


@app.post("/api/insights/poisson")
def insights_poisson(request: PoissonRequest) -> dict:
    """Interactive Poisson calculator."""
    from stats_module import poisson_calc

    payload = store.require("insights")
    lam = request.lam
    if lam is None:
        topic = _topic(payload, "poisson")
        lam = float(topic.get("calculation", {}).get("lambda", 1.0))
    return poisson_calc(request.k, lam)


@app.post("/api/insights/bayes")
def insights_bayes(request: BayesRequest) -> dict:
    """Interactive Bayes calculator."""
    from stats_module import bayes_calc

    return bayes_calc(request.prior, request.likelihood, request.false_rate)


def _topic(payload: dict, topic_id: str) -> dict:
    """Find one topic by id inside the insights payload."""
    for topic in payload.get("topics", []):
        if topic.get("id") == topic_id:
            return topic
    raise HTTPException(status_code=404, detail=f"No topic named {topic_id}.")


# --------------------------------------------------------------------------
# Static frontend (built once, served from the same process)
# --------------------------------------------------------------------------

if (FRONTEND_DIST / "assets").is_dir():
    app.mount(
        "/assets",
        StaticFiles(directory=str(FRONTEND_DIST / "assets")),
        name="assets",
    )


@app.get("/{full_path:path}", include_in_schema=False)
def spa(full_path: str):
    """Serve the built React app, falling back to index.html for routes."""
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Unknown API route.")

    if FRONTEND_DIST.is_dir():
        candidate = (FRONTEND_DIST / full_path).resolve()
        # Never serve anything outside the dist folder
        if (
            full_path
            and candidate.is_file()
            and str(candidate).startswith(str(FRONTEND_DIST.resolve()))
        ):
            return FileResponse(candidate)
        index = FRONTEND_DIST / "index.html"
        if index.is_file():
            return FileResponse(index)

    return JSONResponse(
        status_code=503,
        content={
            "detail": (
                "The frontend has not been built yet. "
                "Run `npm run build` in the frontend folder."
            )
        },
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)

