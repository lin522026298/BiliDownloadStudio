from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


APP_NAME = "BiliDownloadStudio"
ENV_HOME = "BILI_DOWNLOAD_STUDIO_HOME"

SUPPORTED_LANGUAGES = [
    {"code": "zh-CN", "label": "简体中文"},
    {"code": "zh-TW", "label": "繁體中文"},
    {"code": "en-US", "label": "English"},
    {"code": "ja-JP", "label": "日本語"},
    {"code": "ko-KR", "label": "한국어"},
]

DEFAULT_SETTINGS: dict[str, Any] = {
    "theme": "system",
    "language": "zh-CN",
    "downloadRoot": "downloads",
    "filenameTemplate": "%(uploader)s/%(title)s [%(id)s].%(ext)s",
    "filenameTemplateTokens": ["uploader", "title", "id", "ext"],
    "useBrowserCookies": False,
    "credentialMode": "none",
    "cookiesFile": "",
    "defaultFormat": "best",
    "mergeFormat": "mp4",
    "retries": 3,
    "openBrowserOnStart": True,
    "autoOpenDownloadsWhenDone": False,
    "enableWebUi": True,
    "webUiPort": 8765,
    "openWebUiOnStart": False,
    "keepRunningInBackground": False,
}

SUPPORTED_CREDENTIAL_MODES = {"none", "chrome", "edge", "firefox", "cookiesFile"}
SUPPORTED_TEMPLATE_TOKENS = {
    "uploader",
    "title",
    "id",
    "playlist_index",
    "upload_date",
    "ext",
}


@dataclass(frozen=True)
class AppPaths:
    resource_root: Path
    app_home: Path
    settings_file: Path
    static_root: Path
    docs_root: Path
    bundled_bin: Path


def _source_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _resource_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    return _source_root()


def _app_home() -> Path:
    override = os.environ.get(ENV_HOME)
    if override:
        return Path(override).expanduser().resolve()
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "data"
    return _source_root()


def app_paths() -> AppPaths:
    resource_root = _resource_root()
    app_home = _app_home()
    return AppPaths(
        resource_root=resource_root,
        app_home=app_home,
        settings_file=app_home / "settings.json",
        static_root=resource_root / "static",
        docs_root=resource_root / "docs",
        bundled_bin=resource_root / "bin",
    )


def normalize_settings(raw: dict[str, Any] | None) -> dict[str, Any]:
    raw = raw or {}
    settings = DEFAULT_SETTINGS.copy()
    settings["filenameTemplateTokens"] = list(DEFAULT_SETTINGS["filenameTemplateTokens"])
    for key in DEFAULT_SETTINGS:
        if key in raw:
            settings[key] = raw[key]

    if settings["theme"] not in {"system", "light", "dark"}:
        settings["theme"] = DEFAULT_SETTINGS["theme"]

    language_codes = {item["code"] for item in SUPPORTED_LANGUAGES}
    if settings["language"] not in language_codes:
        settings["language"] = DEFAULT_SETTINGS["language"]

    if settings["mergeFormat"] not in {"mp4", "mkv"}:
        settings["mergeFormat"] = DEFAULT_SETTINGS["mergeFormat"]

    try:
        retries = int(settings["retries"])
    except (TypeError, ValueError):
        retries = DEFAULT_SETTINGS["retries"]
    settings["retries"] = min(max(retries, 0), 10)

    try:
        web_ui_port = int(settings["webUiPort"])
    except (TypeError, ValueError):
        web_ui_port = DEFAULT_SETTINGS["webUiPort"]
    settings["webUiPort"] = min(max(web_ui_port, 1024), 65535)

    for key in ("downloadRoot", "filenameTemplate", "defaultFormat"):
        if not isinstance(settings[key], str) or not settings[key].strip():
            settings[key] = DEFAULT_SETTINGS[key]
        else:
            settings[key] = settings[key].strip()

    if "credentialMode" not in raw and raw.get("useBrowserCookies"):
        settings["credentialMode"] = "chrome"
    if settings["credentialMode"] not in SUPPORTED_CREDENTIAL_MODES:
        settings["credentialMode"] = DEFAULT_SETTINGS["credentialMode"]
    settings["useBrowserCookies"] = settings["credentialMode"] == "chrome"

    if not isinstance(settings["cookiesFile"], str) or not settings["cookiesFile"].strip():
        settings["cookiesFile"] = ""
    else:
        settings["cookiesFile"] = settings["cookiesFile"].strip()

    tokens = settings.get("filenameTemplateTokens")
    if not isinstance(tokens, list):
        tokens = DEFAULT_SETTINGS["filenameTemplateTokens"]
    settings["filenameTemplateTokens"] = [
        str(token) for token in tokens if str(token) in SUPPORTED_TEMPLATE_TOKENS
    ]
    if not settings["filenameTemplateTokens"]:
        settings["filenameTemplateTokens"] = list(DEFAULT_SETTINGS["filenameTemplateTokens"])

    for key in (
        "openBrowserOnStart",
        "autoOpenDownloadsWhenDone",
        "enableWebUi",
        "openWebUiOnStart",
        "keepRunningInBackground",
    ):
        settings[key] = bool(settings[key])

    return settings


def load_settings() -> dict[str, Any]:
    paths = app_paths()
    if not paths.settings_file.exists():
        return normalize_settings(DEFAULT_SETTINGS.copy())
    try:
        raw = json.loads(paths.settings_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return DEFAULT_SETTINGS.copy()
    return normalize_settings(raw)


def save_settings(changes: dict[str, Any]) -> dict[str, Any]:
    paths = app_paths()
    current = load_settings()
    merged = current | {key: value for key, value in changes.items() if key in DEFAULT_SETTINGS}
    if "credentialMode" in changes:
        merged["useBrowserCookies"] = changes["credentialMode"] == "chrome"
    elif "useBrowserCookies" in changes:
        merged["credentialMode"] = "chrome" if changes["useBrowserCookies"] else "none"
    normalized = normalize_settings(merged)
    paths.app_home.mkdir(parents=True, exist_ok=True)
    paths.settings_file.write_text(
        json.dumps(normalized, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return normalized


def resolve_download_root(settings: dict[str, Any] | None = None) -> Path:
    settings = normalize_settings(settings or load_settings())
    raw_root = Path(settings["downloadRoot"]).expanduser()
    if raw_root.is_absolute():
        return raw_root
    return app_paths().app_home / raw_root


def default_cookies_file(browser: str = "chrome") -> Path:
    safe_browser = browser if browser in {"chrome", "edge", "firefox"} else "chrome"
    return app_paths().app_home / "cookies" / f"{safe_browser}-cookies.txt"


def chrome_extension_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "chrome-extension"
    return _source_root() / "chrome_extension"


def client_settings_payload() -> dict[str, Any]:
    settings = load_settings()
    paths = app_paths()
    return {
        "settings": settings,
        "paths": {
            "appHome": str(paths.app_home),
            "settingsFile": str(paths.settings_file),
            "downloadRoot": str(resolve_download_root(settings)),
            "resourceRoot": str(paths.resource_root),
            "chromeExtension": str(chrome_extension_root()),
        },
        "languages": SUPPORTED_LANGUAGES,
    }
