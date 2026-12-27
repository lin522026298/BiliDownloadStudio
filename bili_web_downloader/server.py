from __future__ import annotations

import argparse
import json
import mimetypes
import os
import threading
import time
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

import yt_dlp.version

from . import __version__
from .core import DEFAULT_TEMPLATE, extract_entries, first_entry_with_formats, friendly_download_error, list_video_formats, write_netscape_cookie_file
from .service import YtDlpService
from .settings import app_paths, chrome_extension_root, client_settings_payload, default_cookies_file, load_settings, resolve_download_root, save_settings
from .tasks import TaskManager


SERVICE = YtDlpService()
TASKS = TaskManager()


def credential_payload(payload: dict, settings: dict[str, object]) -> tuple[str, str, bool]:
    if payload.get("credentialMode") is not None:
        mode = str(payload.get("credentialMode") or "none")
    elif payload.get("useBrowserCookies") is not None:
        mode = "chrome" if bool(payload.get("useBrowserCookies")) else "none"
    else:
        mode = str(settings.get("credentialMode") or "none")
    if mode not in {"none", "chrome", "edge", "firefox", "cookiesFile"}:
        mode = "none"
    cookies_file = str(payload.get("cookiesFile") or settings.get("cookiesFile") or "")
    return mode, cookies_file, mode == "chrome"


class Handler(BaseHTTPRequestHandler):
    server_version = "BiliWebDownloader/1.0"

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._send_common_headers()
        self.end_headers()

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._serve_file(app_paths().static_root / "index.html", app_paths().static_root)
            return
        if path == "/api/health":
            payload = client_settings_payload()
            self._json(
                {
                    "ok": True,
                    "appVersion": __version__,
                    "ytDlpVersion": yt_dlp.version.__version__,
                    "defaultTemplate": DEFAULT_TEMPLATE,
                    **payload,
                }
            )
            return
        if path == "/api/settings":
            self._json(client_settings_payload())
            return
        if path == "/api/tasks":
            self._json({"tasks": TASKS.list()})
            return
        if path.startswith("/api/tasks/"):
            task_id = unquote(path.rsplit("/", 1)[-1])
            state = TASKS.get(task_id)
            if state is None:
                self._json({"error": "Task not found"}, status=404)
            else:
                self._json(state)
            return
        if path.startswith("/static/"):
            self._serve_file(app_paths().static_root / path.removeprefix("/static/"), app_paths().static_root)
            return
        if path.startswith("/docs/"):
            self._serve_file(app_paths().docs_root / path.removeprefix("/docs/"), app_paths().docs_root)
            return
        self._json({"error": "Not found"}, status=404)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/info":
            self._handle_info()
            return
        if path == "/api/download":
            self._handle_download()
            return
        if path == "/api/page-download":
            self._handle_page_download()
            return
        if path == "/api/settings":
            self._handle_settings()
            return
        if path == "/api/export-cookies":
            self._handle_export_cookies()
            return
        if path == "/api/import-cookies":
            self._handle_import_cookies()
            return
        if path == "/api/open-downloads":
            self._handle_open_downloads()
            return
        if path == "/api/open-chrome-helper":
            self._handle_open_chrome_helper()
            return
        if path == "/api/shutdown":
            self._handle_shutdown()
            return
        self._json({"error": "Not found"}, status=404)

    def _handle_info(self) -> None:
        payload = self._read_json()
        settings = load_settings()
        url = str(payload.get("url") or "").strip()
        if not url:
            self._json({"error": "Missing URL"}, status=400)
            return
        credential_mode, cookies_file, use_browser_cookies = credential_payload(payload, settings)
        try:
            info = SERVICE.extract_info(
                url,
                use_browser_cookies=use_browser_cookies,
                credential_mode=credential_mode,
                cookies_file=cookies_file,
            )
            format_source = first_entry_with_formats(info)
            self._json(
                {
                    "title": info.get("title") or format_source.get("title") or "Video",
                    "id": info.get("id") or format_source.get("id") or "",
                    "webpageUrl": info.get("webpage_url") or url,
                    "entries": extract_entries(info),
                    "formats": list_video_formats(format_source),
                    "defaultTemplate": DEFAULT_TEMPLATE,
                }
            )
        except Exception as exc:
            self._json({"error": friendly_download_error(exc)}, status=500)

    def _handle_download(self) -> None:
        payload = self._read_json()
        settings = load_settings()
        url = str(payload.get("url") or "").strip()
        if not url:
            self._json({"error": "Missing URL"}, status=400)
            return

        format_id = str(payload.get("formatId") or settings["defaultFormat"] or "best")
        template = str(payload.get("template") or settings["filenameTemplate"] or DEFAULT_TEMPLATE)
        merge_format = str(payload.get("mergeFormat") or settings["mergeFormat"])
        retries = int(payload.get("retries") if payload.get("retries") is not None else settings["retries"])
        credential_mode, cookies_file, use_browser_cookies = credential_payload(payload, settings)
        entry_index = payload.get("entryIndex")
        try:
            entry_index = int(entry_index) if entry_index else None
        except (TypeError, ValueError):
            self._json({"error": "Invalid part selection"}, status=400)
            return

        def worker(task_id: str) -> None:
            download_root = resolve_download_root(settings)
            download_root.mkdir(parents=True, exist_ok=True)
            started_at = time.time()
            try:
                SERVICE.download(
                    url=url,
                    download_root=download_root,
                    format_id=format_id,
                    template=template,
                    entry_index=entry_index,
                    use_browser_cookies=use_browser_cookies,
                    credential_mode=credential_mode,
                    cookies_file=cookies_file,
                    merge_format=merge_format,
                    retries=retries,
                    progress_hook=TASKS.progress_hook(task_id),
                    log=lambda message: TASKS.append_log(task_id, message),
                )
            except Exception as exc:
                raise RuntimeError(friendly_download_error(exc)) from exc
            final_file = newest_media_file(download_root, since=started_at)
            if final_file:
                TASKS.update(task_id, filename=str(final_file))

        state = TASKS.start(worker)
        self._json({"taskId": state.id})

    def _handle_page_download(self) -> None:
        payload = self._read_json()
        settings = load_settings()
        if payload.get("source") == "chrome-page-playinfo":
            self._json({"error": "请重新加载新版 Chrome 扩展，重新读取当前视频。"}, status=400)
            return
        selected = payload.get("selected") or {}
        mode = str(payload.get("mode") or "full")
        if mode not in {"full", "audio", "video"}:
            mode = "full"
            payload["mode"] = mode
        if not isinstance(selected, dict):
            self._json({"error": "Missing selected streams"}, status=400)
            return
        if mode == "full" and (not selected.get("video") or not selected.get("audio")):
            self._json({"error": "Missing selected video/audio streams"}, status=400)
            return
        if mode == "audio" and not selected.get("audio"):
            self._json({"error": "Missing selected audio stream"}, status=400)
            return
        if mode == "video" and not selected.get("video"):
            self._json({"error": "Missing selected video stream"}, status=400)
            return

        template = str(payload.get("template") or settings["filenameTemplate"] or DEFAULT_TEMPLATE)
        merge_format = str(payload.get("mergeFormat") or settings["mergeFormat"])

        def worker(task_id: str) -> None:
            download_root = resolve_download_root(settings)
            download_root.mkdir(parents=True, exist_ok=True)
            try:
                final_path = SERVICE.download_direct_media(
                    payload=payload,
                    download_root=download_root,
                    template=template,
                    merge_format=merge_format,
                    task_id=task_id,
                    progress_hook=TASKS.progress_hook(task_id),
                    log=lambda message: TASKS.append_log(task_id, message),
                )
            except Exception as exc:
                raise RuntimeError(friendly_download_error(exc)) from exc
            TASKS.update(task_id, filename=str(final_path))

        state = TASKS.start(worker)
        self._json({"taskId": state.id})

    def _handle_settings(self) -> None:
        payload = self._read_json()
        settings = save_settings(payload)
        self._json(client_settings_payload() | {"settings": settings})

    def _handle_export_cookies(self) -> None:
        payload = self._read_json()
        browser = str(payload.get("browser") or "chrome")
        if browser not in {"chrome", "edge", "firefox"}:
            self._json({"error": "Only Chrome, Edge, and Firefox export are currently supported"}, status=400)
            return
        target = default_cookies_file()
        try:
            SERVICE.export_browser_cookies(target, browser=browser)
        except Exception as exc:
            self._json({"error": friendly_download_error(exc)}, status=500)
            return
        settings = save_settings({"credentialMode": "cookiesFile", "cookiesFile": str(target)})
        self._json(client_settings_payload() | {"settings": settings, "cookiesFile": str(target)})

    def _handle_import_cookies(self) -> None:
        payload = self._read_json()
        cookies = payload.get("cookies")
        if not isinstance(cookies, list):
            self._json({"error": "Missing cookies"}, status=400)
            return
        target = default_cookies_file("chrome")
        count = write_netscape_cookie_file([cookie for cookie in cookies if isinstance(cookie, dict)], target)
        if count == 0:
            self._json({"error": "No Bilibili cookies were received from Chrome"}, status=400)
            return
        settings = save_settings({"credentialMode": "cookiesFile", "cookiesFile": str(target)})
        self._json(client_settings_payload() | {"settings": settings, "cookiesFile": str(target), "cookieCount": count})

    def _handle_open_downloads(self) -> None:
        download_root = resolve_download_root(load_settings())
        download_root.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(download_root)  # type: ignore[attr-defined]
        except OSError as exc:
            self._json({"error": str(exc)}, status=500)
            return
        self._json({"ok": True, "path": str(download_root)})

    def _handle_open_chrome_helper(self) -> None:
        helper_root = chrome_extension_root()
        if not helper_root.exists():
            self._json({"error": f"Chrome helper folder not found: {helper_root}"}, status=404)
            return
        try:
            os.startfile(helper_root)  # type: ignore[attr-defined]
        except OSError as exc:
            self._json({"error": str(exc)}, status=500)
            return
        self._json({"ok": True, "path": str(helper_root)})

    def _handle_shutdown(self) -> None:
        self._json({"ok": True})
        threading.Thread(target=self.server.shutdown, daemon=True).start()

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or "0")
        raw = self.rfile.read(length) if length else b"{}"
        return json.loads(raw.decode("utf-8"))

    def _serve_file(self, path: Path, root: Path) -> None:
        resolved = path.resolve()
        root = root.resolve()
        if not resolved.is_file() or (root not in resolved.parents and resolved != root):
            self._json({"error": "Not found"}, status=404)
            return
        body = resolved.read_bytes()
        content_type = mimetypes.guess_type(str(resolved))[0] or "application/octet-stream"
        self.send_response(200)
        self._send_common_headers()
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload: dict, *, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self._send_common_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_common_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Cache-Control", "no-store")

    def log_message(self, format: str, *args: object) -> None:
        return


def add_bundled_bin_to_path() -> None:
    bundled_bin = app_paths().bundled_bin
    if bundled_bin.exists():
        os.environ["PATH"] = str(bundled_bin) + os.pathsep + os.environ.get("PATH", "")


def newest_media_file(root: Path, *, since: float) -> Path | None:
    candidates = []
    for pattern in ("*.mp4", "*.mkv"):
        candidates.extend(path for path in root.rglob(pattern) if path.stat().st_mtime >= since)
    if not candidates:
        return None
    return max(candidates, key=lambda path: path.stat().st_mtime)


def build_server(host: str, preferred_port: int) -> tuple[ThreadingHTTPServer, int]:
    for port in range(preferred_port, preferred_port + 20):
        try:
            return ThreadingHTTPServer((host, port), Handler), port
        except OSError:
            continue
    return ThreadingHTTPServer((host, 0), Handler), 0


def prepare_runtime() -> None:
    add_bundled_bin_to_path()
    paths = app_paths()
    paths.app_home.mkdir(parents=True, exist_ok=True)
    if getattr(sys, "frozen", False):
        TASKS.use_history(paths.app_home / "recent-tasks.json")
    resolve_download_root(load_settings()).mkdir(parents=True, exist_ok=True)


def create_server(host: str = "127.0.0.1", port: int = 8765) -> tuple[ThreadingHTTPServer, str]:
    prepare_runtime()
    server, actual_port = build_server(host, port)
    actual_port = int(server.server_address[1]) if actual_port == 0 else actual_port
    url = f"http://{host}:{actual_port}"
    return server, url


def serve(host: str = "127.0.0.1", port: int = 8765, *, open_browser: bool = False) -> None:
    server, url = create_server(host, port)
    print(f"Bili Download Studio: {url}")
    print(f"App data: {app_paths().app_home}")
    print(f"Downloads: {resolve_download_root(load_settings())}")
    if open_browser:
        webbrowser.open(url)
    server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open-browser", action="store_true")
    args = parser.parse_args()

    serve(args.host, args.port, open_browser=args.open_browser)


if __name__ == "__main__":
    main()
