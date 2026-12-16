"""Central paths and constants for E-Commerce Customer Behavior.

Every path in the project is derived from this module so the app works the
same whether it is started from source (`python launcher.py`) or from a
PyInstaller one-file executable (where data is unpacked to `sys._MEIPASS`).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# --------------------------------------------------------------------------
# Path resolution
# --------------------------------------------------------------------------


def resource_path(*parts: str) -> Path:
    """Return an absolute path to a bundled resource.

    Inside a PyInstaller executable the project files live in the temporary
    folder `sys._MEIPASS`. When running from source they live next to this
    file's parent (the project folder).
    """
    base = getattr(sys, "_MEIPASS", None)
    if base:
        root = Path(base)
    else:
        # config.py -> backend/ -> project root
        root = Path(__file__).resolve().parent.parent
    return root.joinpath(*parts)


# Project folders
BACKEND_DIR = resource_path("backend")
ROOT_DIR = resource_path()

DATA_DIR = BACKEND_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
CLEAN_DIR = DATA_DIR / "clean"
MODELS_DIR = BACKEND_DIR / "models"
RESULTS_DIR = BACKEND_DIR / "results"

# Built frontend served as static files by FastAPI
FRONTEND_DIST = resource_path("frontend", "dist")

# Raw file names (as downloaded from the UCI Machine Learning Repository)
RAW_RETAIL_CSV = RAW_DIR / "online_retail.csv"
# The same Online Retail data as a workbook. It is only 23 MB against 46 MB for
# the CSV, so it is the copy that ships with the project (BRD section 12.7).
RAW_RETAIL_XLSX = RAW_DIR / "online_retail.xlsx"
RAW_SESSIONS_CSV = RAW_DIR / "online_shoppers.csv"

# Cleaned files produced by data_prep.py
# They are gzip-compressed (.csv.gz) so the whole project stays under the
# 30 MB data budget of BRD section 12.7. pandas reads them transparently.
CLEAN_RETAIL_CSV = CLEAN_DIR / "retail_sample.csv.gz"
CLEAN_SESSIONS_CSV = CLEAN_DIR / "sessions.csv.gz"

# Model + result artefacts produced by train.py
BUY_CHANCE_MODEL = MODELS_DIR / "buy_chance.joblib"
RETURN_RISK_MODEL = MODELS_DIR / "return_risk.joblib"

BUY_CHANCE_JSON = RESULTS_DIR / "buy_chance.json"
RETURN_RISK_JSON = RESULTS_DIR / "return_risk.json"
CUSTOMER_GROUPS_JSON = RESULTS_DIR / "customer_groups.json"
LOST_CARTS_JSON = RESULTS_DIR / "lost_carts.json"
BOUGHT_TOGETHER_JSON = RESULTS_DIR / "bought_together.json"
DASHBOARD_JSON = RESULTS_DIR / "dashboard.json"
INSIGHTS_JSON = RESULTS_DIR / "insights.json"

ALL_RESULT_FILES = [
    BUY_CHANCE_JSON,
    RETURN_RISK_JSON,
    CUSTOMER_GROUPS_JSON,
    LOST_CARTS_JSON,
    BOUGHT_TOGETHER_JSON,
    DASHBOARD_JSON,
    INSIGHTS_JSON,
]

ALL_MODEL_FILES = [BUY_CHANCE_MODEL, RETURN_RISK_MODEL]

# --------------------------------------------------------------------------
# Dataset sources
# --------------------------------------------------------------------------

# (id, direct CSV URL, local file name, human readable name)
DATASETS = {
    "retail": {
        "uci_id": 352,
        "url": "https://archive.ics.uci.edu/static/public/352/data.csv",
        "xlsx_url": (
            "https://archive.ics.uci.edu/ml/machine-learning-databases/"
            "00352/Online%20Retail.xlsx"
        ),
        # archive.ics.uci.edu is often very slow (about 10 KB/s) and ignores
        # Range requests, so a byte-identical mirror of the same workbook is
        # tried first.
        "xlsx_mirror_url": (
            "https://huggingface.co/datasets/chiichann/online_retail/"
            "resolve/main/Online%20Retail.xlsx"
        ),
        "filename": RAW_RETAIL_CSV,
        "xlsx_filename": RAW_RETAIL_XLSX,
        "name": "Online Retail",
    },
    "sessions": {
        "uci_id": 468,
        "url": "https://archive.ics.uci.edu/static/public/468/data.csv",
        "filename": RAW_SESSIONS_CSV,
        "name": "Online Shoppers Purchasing Intention",
    },
}

# --------------------------------------------------------------------------
# Analysis constants
# --------------------------------------------------------------------------

RANDOM_SEED = 42
SAMPLE_CUSTOMERS = 1000          # Online Retail sample size (BRD section 4)
MAX_SCATTER_POINTS = 800         # cap for the customer scatter payload
TOP_PRODUCTS_BASKET = 100        # products used for market-basket analysis
TOP_PRODUCTS_HEATMAP = 15        # products in the co-occurrence heatmap
TOP_PRODUCTS_RISK = 10           # rows in the "risky products" table
TOP_PRODUCTS_FORM = 100          # products offered in the Return Risk form
MIN_SUPPORT = 0.02               # starting apriori min support (tuned down if needed)

# Gauge thresholds shared by Buy Chance and Return Risk
LEVEL_LOW = 0.30
LEVEL_HIGH = 0.60

# Data citations shown in the footer and README
CITATIONS = [
    {
        "authors": "Chen, D. (2015)",
        "title": "Online Retail [Dataset]. UCI Machine Learning Repository.",
        "doi": "https://doi.org/10.24432/C5BW33",
    },
    {
        "authors": "Sakar, C. & Kastro, Y. (2018)",
        "title": "Online Shoppers Purchasing Intention Dataset [Dataset]. "
        "UCI Machine Learning Repository.",
        "doi": "https://doi.org/10.24432/C5F88Q",
    },
]


def ensure_dirs() -> None:
    """Create the writable folders the pipeline needs."""
    for folder in (RAW_DIR, CLEAN_DIR, MODELS_DIR, RESULTS_DIR):
        folder.mkdir(parents=True, exist_ok=True)


def json_default(obj):
    """Fallback JSON serialiser for numpy/pandas scalars."""
    import numpy as np

    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    return str(obj)


__all__ = [
    "resource_path",
    "BACKEND_DIR",
    "ROOT_DIR",
    "DATA_DIR",
    "RAW_DIR",
    "CLEAN_DIR",
    "MODELS_DIR",
    "RESULTS_DIR",
    "FRONTEND_DIST",
    "ensure_dirs",
    "json_default",
    "os",
]
