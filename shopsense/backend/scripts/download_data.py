"""Download the two UCI datasets into backend/data/raw/.

Run directly:  python backend/scripts/download_data.py

Behaviour (BRD section 3):
  * Skip any dataset whose file is already present.
  * Online Retail is saved as the original .xlsx workbook (23 MB) rather than
    the 46 MB CSV, so the project stays small. data_prep.py reads either one.
  * The workbook is fetched from a fast mirror first, because archive.ics.uci.edu
    often serves at about 10 KB/s and ignores Range requests.
  * Online Shoppers is fetched as CSV, falling back to the `ucimlrepo` package.
  * Print row counts and real column names so the rest of the pipeline can
    be checked against the actual data.
"""

from __future__ import annotations

import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path

# Allow running this file directly from the project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import DATASETS, ensure_dirs  # noqa: E402

TIMEOUT = 120  # seconds


def _download_direct(url: str, target: Path) -> bool:
    """Download `url` to `target` in chunks. Return True on success."""
    print(f"    trying direct URL: {url}", flush=True)
    temp = target.with_suffix(target.suffix + ".part")
    try:
        request = urllib.request.Request(
            url, headers={"User-Agent": "EcommerceCustomerBehavior/1.0"}
        )
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            total = int(response.headers.get("Content-Length") or 0)
            downloaded = 0
            next_report = 5 * 1024 * 1024  # report every 5 MB
            with open(temp, "wb") as handle:
                while True:
                    chunk = response.read(1024 * 256)
                    if not chunk:
                        break
                    handle.write(chunk)
                    downloaded += len(chunk)
                    if downloaded >= next_report:
                        if total:
                            print(
                                f"    ... {downloaded / 1048576:.0f} MB "
                                f"of {total / 1048576:.0f} MB",
                                flush=True,
                            )
                        else:
                            print(f"    ... {downloaded / 1048576:.0f} MB", flush=True)
                        next_report += 5 * 1024 * 1024

        if not temp.exists() or temp.stat().st_size == 0:
            print("    direct URL returned an empty file", flush=True)
            temp.unlink(missing_ok=True)
            return False

        temp.replace(target)
        size_mb = target.stat().st_size / (1024 * 1024)
        print(f"    saved {target.name} ({size_mb:.1f} MB)", flush=True)
        return True
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        print(f"    direct download failed: {exc}", flush=True)
        temp.unlink(missing_ok=True)
        return False


def _download_ucimlrepo(uci_id: int, target: Path) -> bool:
    """Download via the ucimlrepo package. Return True on success."""
    print(f"    trying ucimlrepo (id={uci_id})", flush=True)
    try:
        from ucimlrepo import fetch_ucirepo
    except ImportError:
        print("    ucimlrepo is not installed, skipping this fallback", flush=True)
        return False

    try:
        dataset = fetch_ucirepo(id=uci_id)
        frame = dataset.data.original
        if frame is None or frame.empty:
            print("    ucimlrepo returned no rows", flush=True)
            return False
        frame.to_csv(target, index=False)
        print(f"    saved {target.name} via ucimlrepo ({len(frame):,} rows)", flush=True)
        return True
    except Exception as exc:  # noqa: BLE001 - the package raises many types
        print(f"    ucimlrepo download failed: {exc}", flush=True)
        return False


def _download_xlsx(url: str, target: Path) -> bool:
    """Download a UCI .xlsx workbook and save it as-is. Return True on success."""
    print(f"    trying spreadsheet URL: {url}", flush=True)
    temp = target.with_suffix(target.suffix + ".part")
    try:
        request = urllib.request.Request(
            url, headers={"User-Agent": "EcommerceCustomerBehavior/1.0"}
        )
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            data = response.read()
        if not data:
            print("    spreadsheet URL returned an empty file", flush=True)
            return False

        temp.write_bytes(data)
        temp.replace(target)
        size_mb = target.stat().st_size / (1024 * 1024)
        print(f"    saved {target.name} ({size_mb:.1f} MB)", flush=True)
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"    spreadsheet download failed: {exc}", flush=True)
        temp.unlink(missing_ok=True)
        return False


def _describe(target: Path) -> None:
    """Print row count and column names for a freshly downloaded file."""
    try:
        import pandas as pd

        if target.suffix.lower() in (".xlsx", ".xls"):
            frame = pd.read_excel(target)
            rows = len(frame)
        else:
            frame = pd.read_csv(target, nrows=5)
            with open(target, "rb") as handle:
                rows = sum(1 for _ in handle) - 1
        print(f"    rows: {rows:,}")
        print(f"    columns: {list(frame.columns)}")
    except Exception as exc:  # noqa: BLE001
        print(f"    could not inspect file: {exc}")


def _fetch_retail(info: dict) -> Path | None:
    """Fetch Online Retail, preferring the compact workbook over the CSV."""
    workbook: Path = info["xlsx_filename"]
    csv_target: Path = info["filename"]

    if workbook.exists() and workbook.stat().st_size > 0:
        print(f"    already present: {workbook} (skipping download)")
        return workbook
    if csv_target.exists() and csv_target.stat().st_size > 0:
        print(f"    already present: {csv_target} (skipping download)")
        return csv_target

    # The mirror serves the identical workbook quickly; UCI is the slow fallback
    for url in (info.get("xlsx_mirror_url"), info.get("xlsx_url")):
        if url and _download_xlsx(url, workbook):
            return workbook

    if _download_direct(info["url"], csv_target):
        return csv_target
    if _download_ucimlrepo(info["uci_id"], csv_target):
        return csv_target
    return None


def main() -> int:
    ensure_dirs()
    failures = []

    for key, info in DATASETS.items():
        print(f"\n[{key}] {info['name']}")

        if info.get("xlsx_filename"):
            saved = _fetch_retail(info)
        else:
            target: Path = info["filename"]
            if target.exists() and target.stat().st_size > 0:
                print(f"    already present: {target} (skipping download)")
                saved = target
            elif _download_direct(info["url"], target) or _download_ucimlrepo(
                info["uci_id"], target
            ):
                saved = target
            else:
                saved = None
                # Remove a partially written file so the next run retries cleanly
                if target.exists():
                    target.unlink()

        if saved is None:
            failures.append(key)
            continue

        _describe(saved)

    if failures:
        print("\nFAILED to download: " + ", ".join(failures))
        print("Check your internet connection and run this script again.")
        return 1

    print("\nAll datasets are ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
