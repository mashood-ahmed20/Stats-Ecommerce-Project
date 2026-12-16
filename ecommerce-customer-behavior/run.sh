#!/usr/bin/env bash
# ---------------------------------------------------------------------
#  E-Commerce Customer Behavior - one-click launcher for macOS and Linux
# ---------------------------------------------------------------------
set -e
cd "$(dirname "$0")"

echo
echo "============================================================"
echo "  E-Commerce Customer Behavior"
echo "============================================================"
echo

# 1. Find Python
if command -v python3 >/dev/null 2>&1; then
    PY=python3
elif command -v python >/dev/null 2>&1; then
    PY=python
else
    echo "[ERROR] Python was not found. Install Python 3.10 or newer."
    exit 1
fi

# 2. Create the virtual environment on first run
if [ ! -x ".venv/bin/python" ]; then
    echo "[1/4] Setting up a private Python environment (first run only)..."
    "$PY" -m venv .venv
    echo "     Done."
    echo
fi

# 3. Install the packages
echo "[2/4] Checking the required packages..."
.venv/bin/python -m pip install --upgrade pip --quiet
.venv/bin/python -m pip install -r requirements.txt --quiet
echo "     Done."
echo

# 4. Download the data and train the models if anything is missing
NEEDS_SETUP=0
[ -f "backend/models/buy_chance.joblib" ] || NEEDS_SETUP=1
[ -f "backend/models/return_risk.joblib" ] || NEEDS_SETUP=1
[ -f "backend/results/insights.json" ] || NEEDS_SETUP=1
[ -f "backend/data/clean/retail_sample.csv.gz" ] || NEEDS_SETUP=1

if [ "$NEEDS_SETUP" = "1" ]; then
    echo "[3/4] First run: preparing the data and training the models."
    echo "      This takes a few minutes. Please wait..."
    echo
    if [ ! -f "backend/data/raw/online_retail.xlsx" ] && [ ! -f "backend/data/raw/online_retail.csv" ]; then
        .venv/bin/python backend/scripts/download_data.py
    fi
    .venv/bin/python backend/data_prep.py
    .venv/bin/python backend/train.py
    echo
else
    echo "[3/4] Models and data are ready."
    echo
fi

# 5. Start the app
echo "[4/4] Starting the app. Your browser will open in a moment..."
echo
exec .venv/bin/python launcher.py
