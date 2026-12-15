"""
CiteScope AI - Standalone Desktop Application Launcher
B.Tech 3rd Semester Mini Project

Starts the local FastAPI backend and serves the compiled React frontend on localhost,
then opens the application automatically in the default system browser.
"""

import mimetypes
import os
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path
from typing import Optional
from urllib.parse import unquote


# Ensure consistent web MIME types across all OS environments (including Windows registries)
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("application/javascript", ".mjs")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")
mimetypes.add_type("application/json", ".json")


def resolve_paths() -> Path:
    """Resolve bundled frontend assets and ensure backend modules are importable."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        bundle_dir = Path(sys._MEIPASS)
        if str(bundle_dir) not in sys.path:
            sys.path.insert(0, str(bundle_dir))
        return bundle_dir / "web_dist"

    repo_root = Path(__file__).resolve().parent
    backend_dir = repo_root / "backend"
    if str(backend_dir) not in sys.path:
        sys.path.insert(0, str(backend_dir))
    return repo_root / "web" / "dist"


WEB_DIST_DIR = resolve_paths()

import main as backend_main  # noqa: E402
import uvicorn  # noqa: E402
from fastapi.responses import FileResponse, JSONResponse  # noqa: E402
from starlette.types import Receive, Scope, Send  # noqa: E402


class DesktopASGIApp:
    """Routes /api and OpenAPI paths to FastAPI and all other GET requests to the React SPA."""

    def __init__(self, api_app, web_dist: Path):
        self.api_app = api_app
        self.web_dist = web_dist.resolve()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.api_app(scope, receive, send)
            return

        path = scope.get("path", "/")
        if (
            path == "/api"
            or path.startswith("/api/")
            or path == "/docs"
            or path.startswith("/docs/")
            or path in {"/redoc", "/openapi.json"}
        ):
            await self.api_app(scope, receive, send)
            return

        method = scope.get("method", "GET").upper()
        if method not in {"GET", "HEAD"}:
            resp = JSONResponse({"detail": "Method Not Allowed"}, status_code=405)
            await resp(scope, receive, send)
            return

        rel_path = unquote(path.lstrip("/"))
        target: Optional[Path] = None
        if rel_path:
            candidate = (self.web_dist / rel_path).resolve()
            try:
                if candidate.is_relative_to(self.web_dist) and candidate.is_file():
                    target = candidate
            except ValueError:
                target = None

        if target is None:
            index_file = self.web_dist / "index.html"
            if index_file.is_file():
                target = index_file

        if target is not None:
            mime_type, _ = mimetypes.guess_type(str(target))
            resp = FileResponse(path=target, media_type=mime_type)
            await resp(scope, receive, send)
            return

        resp = JSONResponse(
            {"detail": "Frontend bundle not found. Run 'cd web && npm run build'."},
            status_code=503,
        )
        await resp(scope, receive, send)


desktop_app = DesktopASGIApp(backend_main.app, WEB_DIST_DIR)


def find_available_port(preferred: int = 8000) -> int:
    """Bind preferred port if free; otherwise allocate an available local port."""
    for candidate in (preferred, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", candidate))
                return sock.getsockname()[1]
            except OSError:
                continue
    return 8000


def open_browser_when_ready(url: str) -> None:
    """Poll local health endpoint and open default browser once ready."""
    health_url = f"{url}/api/health"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(40):
        try:
            with opener.open(health_url, timeout=1.0) as res:
                if res.status == 200:
                    webbrowser.open(url)
                    return
        except Exception:
            time.sleep(0.25)
    webbrowser.open(url)


def launch() -> None:
    env_port = os.getenv("CITESCOPE_PORT")
    port = int(env_port) if env_port and env_port.isdigit() else find_available_port(8000)
    app_url = f"http://127.0.0.1:{port}"

    print("=" * 60)
    print("  CiteScope AI - B.Tech 3rd Semester Mini Project")
    print(f"  Running locally at: {app_url}")
    print(f"  API Docs:           {app_url}/docs")
    print("  Close this window or press Ctrl+C to stop the application.")
    print("=" * 60)

    if os.getenv("CITESCOPE_NO_BROWSER") != "1":
        threading.Thread(target=open_browser_when_ready, args=(app_url,), daemon=True).start()

    log_kwargs = {"log_level": "warning"}
    if sys.stdout is None:
        log_kwargs["log_config"] = None

    uvicorn.run(desktop_app, host="127.0.0.1", port=port, workers=1, **log_kwargs)


if __name__ == "__main__":
    launch()
