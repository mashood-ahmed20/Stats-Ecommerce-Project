"""Start E-Commerce Customer Behavior and open it in the browser.

Run directly:  python launcher.py

What it does (BRD section 10.2):
  * finds a free port starting at 8000,
  * starts uvicorn in this process (not as a subprocess),
  * waits until /api/health answers,
  * opens http://127.0.0.1:<port> in the default browser.

The same file is the entry point for the PyInstaller executable, so every path
goes through config.resource_path(), which understands sys._MEIPASS.
"""

from __future__ import annotations

import socket
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

BACKEND = Path(__file__).resolve().parent / "backend"
sys.path.insert(0, str(BACKEND))

HOST = "127.0.0.1"
START_PORT = 8000
PORT_TRIES = 20
HEALTH_TIMEOUT = 90  # seconds to wait for the server to answer


def find_free_port(start: int = START_PORT, tries: int = PORT_TRIES) -> int:
    """Return the first port from `start` that nothing is listening on."""
    for port in range(start, start + tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                probe.bind((HOST, port))
            except OSError:
                continue  # something else already uses this port
            return port
    raise SystemExit(
        f"No free port between {start} and {start + tries - 1}. "
        "Close other apps using those ports and try again."
    )


def wait_for_health(port: int, timeout: int = HEALTH_TIMEOUT) -> bool:
    """Poll /api/health until the server answers or the timeout runs out."""
    url = f"http://{HOST}:{port}/api/health"
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return True
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.4)
    return False


def open_browser(port: int) -> None:
    """Open the app once the server is ready."""
    if wait_for_health(port):
        webbrowser.open(f"http://{HOST}:{port}")
    else:
        print(
            "The server did not answer in time. "
            f"Try opening http://{HOST}:{port} in your browser."
        )


def main() -> int:
    import uvicorn

    from main import app

    port = find_free_port()
    print(f"Starting the app on http://{HOST}:{port} ...")

    # Open the browser from a second thread so the server keeps the main thread
    threading.Thread(target=open_browser, args=(port,), daemon=True).start()

    print("The app is running. Close this window to stop.")
    uvicorn.run(app, host=HOST, port=port, log_level="info")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
