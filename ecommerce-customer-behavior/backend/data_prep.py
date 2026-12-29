"""Turn the two raw UCI CSVs into the small clean files used by the app.

Run directly:  python backend/data_prep.py

Online Retail  -> backend/data/clean/retail_sample.csv
    * drop rows without a CustomerID, parse dates, tidy Description
    * flag cancellations (InvoiceNo starts with "C")
    * remove rows with UnitPrice <= 0
    * sample ~1,000 customers (seed 42) and keep every one of their lines
    * add line_total for non-cancelled lines

clean_retail_full() runs the same rules over the whole file (no sampling) so
train.py can score every customer for the Customer Groups lookup.

Online Shoppers -> backend/data/clean/sessions.csv
    * keep all rows, convert Revenue and Weekend to 0/1
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import (  # noqa: E402
    CLEAN_RETAIL_CSV,
    CLEAN_SESSIONS_CSV,
    RANDOM_SEED,
    RAW_RETAIL_CSV,
    RAW_RETAIL_XLSX,
    RAW_SESSIONS_CSV,
    SAMPLE_CUSTOMERS,
    ensure_dirs,
)


def _require(path: Path) -> None:
    if not path.exists():
        raise FileNotFoundError(
            f"Missing raw file: {path}\n"
            "Run: python backend/scripts/download_data.py"
        )


def _read_retail_raw() -> pd.DataFrame:
    """Read the Online Retail raw data from whichever copy is present.

    The workbook ships with the project because it is half the size of the CSV
    (23 MB against 46 MB), so it is preferred when both exist.
    """
    if RAW_RETAIL_XLSX.exists():
        print(f"    source: {RAW_RETAIL_XLSX.name}")
        return pd.read_excel(RAW_RETAIL_XLSX)
    _require(RAW_RETAIL_CSV)
    print(f"    source: {RAW_RETAIL_CSV.name}")
    return pd.read_csv(RAW_RETAIL_CSV, encoding_errors="ignore")


def _clean_retail(frame: pd.DataFrame) -> pd.DataFrame:
    """Apply the Online Retail cleaning rules to a raw frame.

    Steps 1-3 of BRD section 4 plus the `line_total` column. Used for both the
    1,000-customer sample written by `prepare_retail` and the full-file pass
    that `train.py` runs for the customer lookup.
    """
    frame = frame.copy()

    # The UCI file may arrive as an .xlsx-style export; make sure names match
    frame.columns = [str(col).strip() for col in frame.columns]

    # 1. Drop rows with no CustomerID, parse dates, tidy Description
    frame = frame.dropna(subset=["CustomerID"]).copy()
    frame["CustomerID"] = frame["CustomerID"].astype(float).astype(int).astype(str)
    frame["InvoiceDate"] = pd.to_datetime(frame["InvoiceDate"], errors="coerce")
    frame = frame.dropna(subset=["InvoiceDate"])
    frame["Description"] = (
        frame["Description"].astype(str).str.strip().replace({"nan": "", "None": ""})
    )

    frame["Quantity"] = pd.to_numeric(frame["Quantity"], errors="coerce")
    frame["UnitPrice"] = pd.to_numeric(frame["UnitPrice"], errors="coerce")
    frame = frame.dropna(subset=["Quantity", "UnitPrice"])

    # 2. Flag cancellations
    frame["InvoiceNo"] = frame["InvoiceNo"].astype(str).str.strip()
    frame["is_cancel"] = frame["InvoiceNo"].str.upper().str.startswith("C").astype(int)

    # 3. Remove rows with a non-positive price
    before = len(frame)
    frame = frame[frame["UnitPrice"] > 0].copy()
    print(f"    removed {before - len(frame):,} rows with UnitPrice <= 0")

    # 5. line_total for non-cancelled lines only
    frame["line_total"] = 0.0
    ok = frame["is_cancel"] == 0
    frame.loc[ok, "line_total"] = frame.loc[ok, "Quantity"] * frame.loc[ok, "UnitPrice"]
    return frame


def clean_retail_full() -> pd.DataFrame:
    """Clean the complete Online Retail file without sampling customers.

    `train.py` uses this to score every customer in the dataset so the
    Customer Groups lookup accepts any ID from the file, not only the sampled
    ones. Nothing is written to disk.
    """
    print("\n[retail] reading the raw Online Retail data (full file)")
    frame = _read_retail_raw()
    print(f"    raw rows: {len(frame):,}")
    return _clean_retail(frame)


def prepare_retail() -> pd.DataFrame:
    """Clean the Online Retail data and save a customer sample."""
    print("\n[retail] reading the raw Online Retail data")

    frame = _read_retail_raw()
    print(f"    raw rows: {len(frame):,}")
    print(f"    raw columns: {list(frame.columns)}")

    frame = _clean_retail(frame)

    # 4. Sample customers (fixed seed) and keep all of their lines
    customers = frame["CustomerID"].unique()
    print(f"    customers available: {len(customers):,}")
    sample_size = min(SAMPLE_CUSTOMERS, len(customers))
    rng = pd.Series(customers).sample(n=sample_size, random_state=RANDOM_SEED)
    frame = frame[frame["CustomerID"].isin(set(rng))].copy()

    # Handy calendar columns used by several modules
    frame["month"] = frame["InvoiceDate"].dt.month
    frame["month_name"] = frame["InvoiceDate"].dt.month_name()
    frame["weekday"] = frame["InvoiceDate"].dt.dayofweek          # 0 = Monday
    frame["weekday_name"] = frame["InvoiceDate"].dt.day_name()
    frame["hour"] = frame["InvoiceDate"].dt.hour
    frame["country_group"] = frame["Country"].where(
        frame["Country"] == "United Kingdom", "Other"
    )

    frame = frame.sort_values("InvoiceDate").reset_index(drop=True)

    CLEAN_RETAIL_CSV.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(CLEAN_RETAIL_CSV, index=False, compression="gzip")
    size_mb = CLEAN_RETAIL_CSV.stat().st_size / (1024 * 1024)
    print(f"    wrote {CLEAN_RETAIL_CSV.name}: {len(frame):,} rows ({size_mb:.1f} MB)")
    print(f"    columns: {list(frame.columns)}")
    return frame


def prepare_sessions() -> pd.DataFrame:
    """Clean the Online Shoppers data and save all rows."""
    _require(RAW_SESSIONS_CSV)
    print(f"\n[sessions] reading {RAW_SESSIONS_CSV.name}")

    frame = pd.read_csv(RAW_SESSIONS_CSV)
    print(f"    raw rows: {len(frame):,}")
    print(f"    raw columns: {list(frame.columns)}")
    frame.columns = [str(col).strip() for col in frame.columns]

    # Convert the target and the weekend flag to plain 0/1 numbers
    for column in ("Revenue", "Weekend"):
        if frame[column].dtype == bool:
            frame[column] = frame[column].astype(int)
        else:
            frame[column] = (
                frame[column]
                .astype(str)
                .str.strip()
                .str.lower()
                .isin(["true", "1", "yes"])
                .astype(int)
            )

    CLEAN_SESSIONS_CSV.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(CLEAN_SESSIONS_CSV, index=False, compression="gzip")
    size_mb = CLEAN_SESSIONS_CSV.stat().st_size / (1024 * 1024)
    print(f"    wrote {CLEAN_SESSIONS_CSV.name}: {len(frame):,} rows ({size_mb:.1f} MB)")
    print(f"    columns: {list(frame.columns)}")
    return frame


def main() -> int:
    ensure_dirs()
    prepare_retail()
    prepare_sessions()
    print("\nData preparation finished.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
