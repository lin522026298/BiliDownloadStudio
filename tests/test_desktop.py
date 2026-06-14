import tkinter as tk
from pathlib import Path
from urllib.request import urlopen

from bili_web_downloader.desktop import DesktopApp
from bili_web_downloader.settings import save_settings


def test_desktop_app_builds_views_and_controls_webui(tmp_path, monkeypatch):
    monkeypatch.setenv("BILI_DOWNLOAD_STUDIO_HOME", str(tmp_path))
    save_settings({"enableWebUi": False, "webUiPort": 8898, "openWebUiOnStart": False})
    root = tk.Tk()
    root.withdraw()
    app = DesktopApp(root)

    assert {"download", "tasks", "settings", "help"}.issubset(app.frames)
    assert app.vars["enableWebUi"].get() is False
    assert app.webui.is_running() is False
    assert app.settings_dirty is False

    app.vars["downloadRoot"].set("changed-downloads")
    assert app.settings_dirty is True
    app.discard_settings_changes()
    assert app.settings_dirty is False
    assert app.vars["downloadRoot"].get() == "downloads"

    app.show_view("settings")
    app.vars["downloadRoot"].set("pending-downloads")
    monkeypatch.setattr("bili_web_downloader.desktop.messagebox.askyesnocancel", lambda *_args: None)
    app.show_view("download")
    assert app.current_view == "settings"

    monkeypatch.setattr("bili_web_downloader.desktop.messagebox.askyesnocancel", lambda *_args: False)
    app.show_view("download")
    assert app.current_view == "download"
    assert app.settings_dirty is False
    assert app.vars["downloadRoot"].get() == "downloads"

    app.vars["enableWebUi"].set(True)
    assert app.enable_webui_toggle.indicator_text() == "✓"
    assert "×" not in app.enable_webui_toggle.indicator_text()
    assert "Chrome 登录状态" not in app.credential_display_values()

    app.vars["language"].set("en-US")
    app.preview_language()
    assert app.header.cget("text") == "Download"

    app.vars["theme"].set("dark")
    app.apply_theme()
    assert root.cget("bg") == "#111820"

    app.vars["keepRunning"].set(True)
    app.on_close()
    assert str(root.state()) in {"iconic", "withdrawn"}
    root.deiconify()

    app.load_doc("TECHNICAL_HANDOFF.md")
    assert "GET /api/health" in app.help_text.get("1.0", "end")

    exported = []

    class FakeService:
        def export_browser_cookies(self, target: Path, *, browser: str = "chrome") -> None:
            exported.append((target, browser))
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("# Netscape HTTP Cookie File\n", encoding="utf-8")

    app.service = FakeService()
    monkeypatch.setattr("bili_web_downloader.desktop.messagebox.showinfo", lambda *_args: None)
    app.export_browser_cookies("firefox")
    assert exported and exported[0][1] == "firefox"
    assert app.selected_credential_mode() == "cookiesFile"
    assert app.vars["cookiesFile"].get().endswith("firefox-cookies.txt")

    app.start_webui(open_browser=False)
    assert app.webui.is_running() is True
    with urlopen(f"{app.webui.url}/api/health", timeout=5) as response:
        assert response.status == 200

    app.stop_webui()
    assert app.webui.is_running() is False
    app.exit_app()
