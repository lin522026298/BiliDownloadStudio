from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_webui_does_not_expose_chrome_cookie_shortcut() -> None:
    index = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    app_js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert 'data-browser="chrome"' not in index
    assert 'const credentialModes = ["none", "firefox", "cookiesFile"]' in app_js


def test_user_guide_describes_current_chrome_helper_flow() -> None:
    guide = (ROOT / "docs" / "USER_GUIDE.md").read_text(encoding="utf-8")

    assert "下载内容" in guide
    assert "仅音频" in guide
    assert "Chrome 登录态已经不再作为普通 UI 入口展示" in guide
