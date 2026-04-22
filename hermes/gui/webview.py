"""PyWebView wrapper — launches a native Windows window wrapping the FastAPI SPA.

Uses Edge WebView2 on Windows 10/11 (no Chromium bundle). If PyWebView isn't
installed, we fall back to opening the system browser at the server URL.
"""
from __future__ import annotations

import threading
import time
import webbrowser

from hermes.gui.server import serve


def launch(host: str = "127.0.0.1", port: int = 8765, use_webview: bool = True) -> None:
    url = f"http://{host}:{port}"
    server_thread = threading.Thread(
        target=serve, kwargs={"host": host, "port": port}, daemon=True
    )
    server_thread.start()
    time.sleep(0.8)

    if use_webview:
        try:
            import webview  # type: ignore

            webview.create_window("Hermes Agent", url, width=1280, height=860)
            webview.start()
            return
        except ModuleNotFoundError:
            print("pywebview not installed — opening in system browser")

    webbrowser.open(url)
    server_thread.join()
