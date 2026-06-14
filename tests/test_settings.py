from pathlib import Path

from bili_web_downloader.settings import (
    DEFAULT_SETTINGS,
    SUPPORTED_LANGUAGES,
    app_paths,
    chrome_extension_root,
    default_cookies_file,
    load_settings,
    resolve_download_root,
    save_settings,
)


def test_load_settings_creates_defaults_under_app_home(tmp_path, monkeypatch):
    monkeypatch.setenv("BILI_DOWNLOAD_STUDIO_HOME", str(tmp_path))

    settings = load_settings()
    paths = app_paths()

    assert settings["theme"] == DEFAULT_SETTINGS["theme"]
    assert settings["language"] == "zh-CN"
    assert paths.app_home == tmp_path
    assert paths.settings_file == tmp_path / "settings.json"


def test_save_settings_merges_known_values_and_filters_unknowns(tmp_path, monkeypatch):
    monkeypatch.setenv("BILI_DOWNLOAD_STUDIO_HOME", str(tmp_path))

    saved = save_settings(
        {
            "theme": "dark",
            "language": "en-US",
            "downloadRoot": "custom-downloads",
            "unknown": "ignored",
        }
    )

    assert saved["theme"] == "dark"
    assert saved["language"] == "en-US"
    assert saved["downloadRoot"] == "custom-downloads"
    assert "unknown" not in saved
    assert load_settings()["theme"] == "dark"


def test_invalid_settings_fall_back_to_safe_values(tmp_path, monkeypatch):
    monkeypatch.setenv("BILI_DOWNLOAD_STUDIO_HOME", str(tmp_path))

    saved = save_settings(
        {
            "theme": "laser",
            "language": "xx",
            "mergeFormat": "avi",
            "retries": "NaN",
            "webUiPort": "not-a-port",
        }
    )

    assert saved["theme"] == DEFAULT_SETTINGS["theme"]
    assert saved["language"] == DEFAULT_SETTINGS["language"]
    assert saved["mergeFormat"] == DEFAULT_SETTINGS["mergeFormat"]
    assert saved["retries"] == DEFAULT_SETTINGS["retries"]
    assert saved["webUiPort"] == DEFAULT_SETTINGS["webUiPort"]


def test_resolve_download_root_supports_relative_and_absolute_paths(tmp_path, monkeypatch):
    monkeypatch.setenv("BILI_DOWNLOAD_STUDIO_HOME", str(tmp_path / "home"))

    relative = resolve_download_root({"downloadRoot": "downloads"})
    absolute = resolve_download_root({"downloadRoot": str(tmp_path / "abs")})

    assert relative == app_paths().app_home / "downloads"
    assert absolute == tmp_path / "abs"


def test_supported_languages_include_mainstream_choices():
    codes = {item["code"] for item in SUPPORTED_LANGUAGES}

    assert {"zh-CN", "zh-TW", "en-US", "ja-JP", "ko-KR"}.issubset(codes)


def test_desktop_webui_settings_are_saved_and_normalized(tmp_path, monkeypatch):
    monkeypatch.setenv("BILI_DOWNLOAD_STUDIO_HOME", str(tmp_path))

    saved = save_settings(
        {
            "enableWebUi": False,
            "webUiPort": 8899,
            "openWebUiOnStart": False,
            "keepRunningInBackground": True,
        }
    )

    assert saved["enableWebUi"] is False
    assert saved["webUiPort"] == 8899
    assert saved["openWebUiOnStart"] is False
    assert saved["keepRunningInBackground"] is True


def test_credential_and_template_settings_are_saved_and_normalized(tmp_path, monkeypatch):
    monkeypatch.setenv("BILI_DOWNLOAD_STUDIO_HOME", str(tmp_path))

    saved = save_settings(
        {
            "credentialMode": "cookiesFile",
            "cookiesFile": str(tmp_path / "cookies.txt"),
            "filenameTemplateTokens": ["uploader", "title", "id", "ext"],
        }
    )

    assert saved["credentialMode"] == "cookiesFile"
    assert saved["cookiesFile"] == str(tmp_path / "cookies.txt")
    assert saved["filenameTemplateTokens"] == ["uploader", "title", "id", "ext"]

    normalized = save_settings(
        {
            "credentialMode": "brave",
            "cookiesFile": "  ",
            "filenameTemplateTokens": ["title", "unknown", "ext"],
        }
    )

    assert normalized["credentialMode"] == "none"
    assert normalized["cookiesFile"] == ""
    assert normalized["filenameTemplateTokens"] == ["title", "ext"]


def test_default_cookies_file_lives_under_app_home(tmp_path, monkeypatch):
    monkeypatch.setenv("BILI_DOWNLOAD_STUDIO_HOME", str(tmp_path))

    assert default_cookies_file() == tmp_path / "cookies" / "chrome-cookies.txt"
    assert default_cookies_file("firefox") == tmp_path / "cookies" / "firefox-cookies.txt"


def test_chrome_extension_root_points_to_source_folder():
    assert chrome_extension_root().name == "chrome_extension"
