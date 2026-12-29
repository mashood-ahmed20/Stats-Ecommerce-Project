"""Cloud entrypoint (Railpack / Railway) for the backend API.

Railpack detects FastAPI projects and starts:
    uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}

backend/main.py stays the single source of truth. Importing it directly as
``main`` would collide with this file's own module name, so it is loaded via
importlib under the private name ``_backend_main``.
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parent / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

_spec = importlib.util.spec_from_file_location("_backend_main", _BACKEND_DIR / "main.py")
if _spec is None or _spec.loader is None:  # pragma: no cover - defensive
    raise RuntimeError(f"Could not load backend entrypoint from {_BACKEND_DIR / 'main.py'}")
_backend_main = importlib.util.module_from_spec(_spec)
sys.modules["_backend_main"] = _backend_main
_spec.loader.exec_module(_backend_main)

app = _backend_main.app


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
