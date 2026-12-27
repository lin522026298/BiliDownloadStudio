from __future__ import annotations

import os
import queue
import threading
import time
import tkinter as tk
import webbrowser
import ctypes
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Any

import yt_dlp.version

from . import __version__
from .core import build_template_from_tokens, extract_entries, first_entry_with_formats, friendly_download_error, list_video_formats
from .server import TASKS, create_server, newest_media_file, prepare_runtime
from .service import YtDlpService
from .settings import (
    SUPPORTED_LANGUAGES,
    app_paths,
    load_settings,
    default_cookies_file,
    chrome_extension_root,
    resolve_download_root,
    save_settings,
)



TEXT = {
    "zh-CN": {
        "app": "Bili Download Studio",
        "download": "下载",
        "tasks": "任务",
        "settings": "设置",
        "help": "帮助",
        "url": "视频链接",
        "parse": "解析",
        "startDownload": "开始下载",
        "credentialMode": "登录凭据",
        "credential_none": "不使用登录态",
        "credential_chrome": "Chrome 登录状态",
        "credential_edge": "Edge 登录状态",
        "credential_firefox": "Firefox 登录状态",
        "credential_cookiesFile": "cookies.txt 文件",
        "cookiesFile": "cookies.txt 文件",
        "chooseCookies": "选择 cookies.txt",
        "credentialHelp": "登录态说明",
        "exportChromeCookies": "尝试从 Chrome 导出 cookies.txt",
        "exportFirefoxCookies": "从 Firefox 导出 cookies.txt",
        "exportEdgeCookies": "尝试从 Edge 导出 cookies.txt",
        "openChromeHelperFolder": "打开 Chrome 助手文件夹",
        "chromeHelperGuide": "Chrome 助手安装说明",
        "chromeHelperGuideText": "这是 Chrome 主力用户的推荐方案：\n1. 保持本应用运行，并确认 WebUI 端口是当前端口。\n2. 点击“打开 Chrome 助手文件夹”。\n3. 在 Chrome 打开 chrome://extensions，开启“开发者模式”。\n4. 点击“加载已解压的扩展程序”，选择刚打开的 chrome-extension 文件夹。\n5. 在 Chrome 登录 B 站并打开目标视频页，点击扩展图标。\n6. 首选点击“读取当前页清晰度”，选择 1080P/4K 等清晰度后点击“下载当前页到本机应用”。任务会出现在 WebUI 任务页，成品会按应用命名模板保存。\n7. 备用：点击“发送 B 站 Cookie 到本机应用”，让应用保存本机 cookies.txt 后再回到下载页粘贴链接解析。这个扩展只声明 bilibili.com、当前活动标签页和本机 127.0.0.1 通信权限。",
        "credentialHelpText": "粘贴链接解析建议先用不使用登录态；需要登录权益时用 Firefox 登录状态或 cookies.txt。Chrome 用户请优先使用下面的 Chrome 助手当前页下载。",
        "cookieGuideTitle": "登录态和 cookies.txt 指引",
        "cookieGuideText": "推荐顺序：\n1. 公开视频先用“不使用登录态”。\n2. Chrome 主力用户不要再选本地 Chrome 登录态：新版 Chrome 在 Windows 上常会阻止外部程序解密 Cookie。请使用“Chrome 助手安装说明”，在已登录的视频页直接创建下载任务。\n3. 如果你想粘贴链接解析并复用登录态，建议在 Firefox 登录 B 站后选择“Firefox 登录状态”，或点击“从 Firefox 导出 cookies.txt”。\n4. 已有 Netscape 格式 cookies.txt 时，直接在这里选择文件。\n5. cookies.txt 等同账号登录凭据，只保存在本机，不要发给别人。失效后重新导出即可。",
        "exportCookieDone": "已导出 cookies.txt，并切换为 cookies.txt 文件模式。",
        "part": "分 P",
        "quality": "清晰度",
        "template": "文件名模板",
        "mergeFormat": "合并格式",
        "retries": "重试次数",
        "downloadRoot": "下载目录",
        "defaultQuality": "默认清晰度",
        "bestAvailable": "最佳可用",
        "manualSelect": "每次手选",
        "autoOpenDone": "下载完成后打开下载目录",
        "choose": "选择",
        "save": "保存设置",
        "language": "语言",
        "theme": "主题",
        "light": "浅色",
        "dark": "深色",
        "system": "跟随系统",
        "webUiSection": "WebUI 与后台运行",
        "enableWebUi": "启动应用时自动启用 WebUI",
        "webUiPort": "WebUI 端口",
        "openWebUiOnStart": "启动 WebUI 后自动打开浏览器",
        "keepBackground": "关闭窗口时最小化到后台运行",
        "webUiRuntimeHelp": "保存后影响下次启动；下面的立即按钮只影响当前运行状态。",
        "startWebUi": "立即启动 WebUI",
        "stopWebUi": "立即停止 WebUI",
        "openWebUi": "打开 WebUI",
        "openDownloads": "打开下载目录",
        "exit": "退出程序",
        "recentTasks": "最近任务",
        "refresh": "刷新",
        "userGuide": "用户帮助",
        "techHandoff": "技术交接",
        "ready": "就绪",
        "parsing": "解析中...",
        "downloading": "下载中...",
        "done": "完成",
        "error": "错误",
        "saved": "设置已保存",
        "unsavedTitle": "设置未保存",
        "unsavedMessage": "设置页有未保存的更改。是否保存后再离开？",
        "saveNow": "保存",
        "discard": "不保存",
        "selectFirst": "请先解析并选择清晰度。",
        "webUiStopped": "WebUI 未运行",
        "webUiRunning": "WebUI 运行中",
        "templateBuilder": "命名模板构建器",
        "templateTokens": "点击添加字段",
        "selectedTemplateTokens": "当前顺序",
        "moveUp": "上移",
        "moveDown": "下移",
        "remove": "删除",
        "generateTemplate": "生成表达式",
        "token_uploader": "UP 主",
        "token_title": "标题",
        "token_id": "视频 ID",
        "token_playlist_index": "分 P 序号",
        "token_upload_date": "发布日期",
        "token_ext": "扩展名",
    },
    "zh-TW": {
        "app": "Bili Download Studio",
        "download": "下載",
        "tasks": "任務",
        "settings": "設定",
        "help": "說明",
        "url": "影片連結",
        "parse": "解析",
        "startDownload": "開始下載",
        "credentialMode": "登入憑證",
        "credential_none": "不使用登入狀態",
        "credential_chrome": "Chrome 登入狀態",
        "credential_edge": "Edge 登入狀態",
        "credential_firefox": "Firefox 登入狀態",
        "credential_cookiesFile": "cookies.txt 檔案",
        "cookiesFile": "cookies.txt 檔案",
        "chooseCookies": "選擇 cookies.txt",
        "credentialHelp": "登入狀態說明",
        "exportChromeCookies": "嘗試從 Chrome 匯出 cookies.txt",
        "exportFirefoxCookies": "從 Firefox 匯出 cookies.txt",
        "exportEdgeCookies": "嘗試從 Edge 匯出 cookies.txt",
        "openChromeHelperFolder": "開啟 Chrome 助手資料夾",
        "chromeHelperGuide": "Chrome 助手安裝說明",
        "chromeHelperGuideText": "這是 Chrome 主力使用者的建議方案：\n1. 保持本應用程式執行，並確認 WebUI 連接埠是目前連接埠。\n2. 點擊「開啟 Chrome 助手資料夾」。\n3. 在 Chrome 開啟 chrome://extensions，開啟「開發人員模式」。\n4. 點擊「載入未封裝項目」，選擇剛開啟的 chrome-extension 資料夾。\n5. 在 Chrome 登入 B 站並開啟目標影片頁，點擊擴充功能圖示。\n6. 首選讀取目前頁畫質，選擇 1080P/4K 後建立本機下載任務；成品會按應用程式命名模板保存。\n7. 備用：傳送 B 站 Cookie 到本機應用程式，再回下載頁貼上連結解析。",
        "credentialHelpText": "貼上連結解析建議先用不使用登入狀態；需要登入權益時用 Firefox 登入狀態或 cookies.txt。Chrome 使用者請優先使用下方的 Chrome 助手目前頁下載。",
        "cookieGuideTitle": "登入狀態與 cookies.txt 指引",
        "cookieGuideText": "建議順序：\n1. 公開影片先用「不使用登入狀態」。\n2. Chrome 主力使用者不要再選本機 Chrome 登入狀態：新版 Chrome 在 Windows 上常會阻止外部程式解密 Cookie。請使用「Chrome 助手安裝說明」，在已登入的影片頁直接建立下載任務。\n3. 如果要貼上連結解析並沿用登入狀態，建議在 Firefox 登入 B 站後選擇「Firefox 登入狀態」，或點擊「從 Firefox 匯出 cookies.txt」。\n4. 已有 Netscape 格式 cookies.txt 時，直接在這裡選擇檔案。\n5. cookies.txt 等同帳號登入憑證，只保存在本機，不要傳給別人。失效後重新匯出即可。",
        "exportCookieDone": "已匯出 cookies.txt，並切換為 cookies.txt 檔案模式。",
        "part": "分 P",
        "quality": "畫質",
        "template": "檔名模板",
        "mergeFormat": "合併格式",
        "retries": "重試次數",
        "downloadRoot": "下載資料夾",
        "defaultQuality": "預設畫質",
        "bestAvailable": "最佳可用",
        "manualSelect": "每次手選",
        "autoOpenDone": "下載完成後開啟資料夾",
        "choose": "選擇",
        "save": "儲存設定",
        "language": "語言",
        "theme": "主題",
        "light": "淺色",
        "dark": "深色",
        "system": "跟隨系統",
        "webUiSection": "WebUI 與背景執行",
        "enableWebUi": "啟動應用程式時自動啟用 WebUI",
        "webUiPort": "WebUI 連接埠",
        "openWebUiOnStart": "啟動 WebUI 後自動開啟瀏覽器",
        "keepBackground": "關閉視窗時最小化到背景",
        "webUiRuntimeHelp": "儲存後影響下次啟動；下方立即按鈕只影響目前執行狀態。",
        "startWebUi": "立即啟動 WebUI",
        "stopWebUi": "立即停止 WebUI",
        "openWebUi": "開啟 WebUI",
        "openDownloads": "開啟下載資料夾",
        "exit": "結束程式",
        "recentTasks": "最近任務",
        "refresh": "重新整理",
        "userGuide": "使用說明",
        "techHandoff": "技術交接",
        "ready": "就緒",
        "parsing": "解析中...",
        "downloading": "下載中...",
        "done": "完成",
        "error": "錯誤",
        "saved": "設定已儲存",
        "unsavedTitle": "設定未儲存",
        "unsavedMessage": "設定頁有未儲存的變更。是否先儲存再離開？",
        "saveNow": "儲存",
        "discard": "不儲存",
        "selectFirst": "請先解析並選擇畫質。",
        "webUiStopped": "WebUI 未執行",
        "webUiRunning": "WebUI 執行中",
        "templateBuilder": "命名模板建構器",
        "templateTokens": "點擊加入欄位",
        "selectedTemplateTokens": "目前順序",
        "moveUp": "上移",
        "moveDown": "下移",
        "remove": "刪除",
        "generateTemplate": "產生表達式",
        "token_uploader": "UP 主",
        "token_title": "標題",
        "token_id": "影片 ID",
        "token_playlist_index": "分 P 序號",
        "token_upload_date": "發布日期",
        "token_ext": "副檔名",
    },
    "en-US": {
        "app": "Bili Download Studio",
        "download": "Download",
        "tasks": "Tasks",
        "settings": "Settings",
        "help": "Help",
        "url": "Video URL",
        "parse": "Parse",
        "startDownload": "Start download",
        "credentialMode": "Login credentials",
        "credential_none": "No login",
        "credential_chrome": "Chrome login",
        "credential_edge": "Edge login",
        "credential_firefox": "Firefox login",
        "credential_cookiesFile": "cookies.txt file",
        "cookiesFile": "cookies.txt file",
        "chooseCookies": "Choose cookies.txt",
        "credentialHelp": "Credential guide",
        "exportChromeCookies": "Try exporting cookies.txt from Chrome",
        "exportFirefoxCookies": "Export cookies.txt from Firefox",
        "exportEdgeCookies": "Try exporting cookies.txt from Edge",
        "openChromeHelperFolder": "Open Chrome helper folder",
        "chromeHelperGuide": "Chrome helper setup",
        "chromeHelperGuideText": "Recommended for Chrome-first users:\n1. Keep this app running and confirm the WebUI port.\n2. Click Open Chrome helper folder.\n3. Open chrome://extensions in Chrome and enable Developer mode.\n4. Click Load unpacked and choose the chrome-extension folder.\n5. Log into Bilibili in Chrome and open the target video page.\n6. Prefer Read current page qualities, choose 1080P/4K, then create the local download task. The final file uses the app filename template.\n7. Fallback: send Bilibili cookies to the local app, then paste the link in the app and parse again.",
        "credentialHelpText": "For pasted-link parsing, start with No login. Use Firefox login or cookies.txt when login-only quality is needed. Chrome users should use the Chrome helper current-page download below.",
        "cookieGuideTitle": "Login credentials and cookies.txt",
        "cookieGuideText": "Recommended order:\n1. Use No login for public videos.\n2. Chrome-first users should not use local Chrome login here. Newer Chrome on Windows often blocks external cookie decryption. Use Chrome helper setup and create the task from the logged-in video page instead.\n3. For pasted-link parsing with login state, log into Bilibili in Firefox and choose Firefox login, or export cookies.txt from Firefox.\n4. If you already have a Netscape-format cookies.txt, choose it here.\n5. cookies.txt is equivalent to account credentials. Keep it local and re-export when it expires.",
        "exportCookieDone": "cookies.txt exported and cookies.txt mode selected.",
        "part": "Part",
        "quality": "Quality",
        "template": "Filename template",
        "mergeFormat": "Merge format",
        "retries": "Retries",
        "downloadRoot": "Download folder",
        "defaultQuality": "Default quality",
        "bestAvailable": "Best available",
        "manualSelect": "Manual each time",
        "autoOpenDone": "Open folder after completion",
        "choose": "Choose",
        "save": "Save settings",
        "language": "Language",
        "theme": "Theme",
        "light": "Light",
        "dark": "Dark",
        "system": "System",
        "webUiSection": "WebUI and background",
        "enableWebUi": "Auto-enable WebUI when the app starts",
        "webUiPort": "WebUI port",
        "openWebUiOnStart": "Open browser after WebUI starts",
        "keepBackground": "Minimize to background when closing",
        "webUiRuntimeHelp": "Saved settings apply to the next app start; the instant buttons below only affect the current run.",
        "startWebUi": "Start WebUI now",
        "stopWebUi": "Stop WebUI now",
        "openWebUi": "Open WebUI",
        "openDownloads": "Open downloads",
        "exit": "Exit app",
        "recentTasks": "Recent tasks",
        "refresh": "Refresh",
        "userGuide": "User guide",
        "techHandoff": "Technical handoff",
        "ready": "Ready",
        "parsing": "Parsing...",
        "downloading": "Downloading...",
        "done": "Done",
        "error": "Error",
        "saved": "Settings saved",
        "unsavedTitle": "Unsaved settings",
        "unsavedMessage": "Settings have unsaved changes. Save before leaving?",
        "saveNow": "Save",
        "discard": "Discard",
        "selectFirst": "Parse a video and select a quality first.",
        "webUiStopped": "WebUI stopped",
        "webUiRunning": "WebUI running",
        "templateBuilder": "Filename template builder",
        "templateTokens": "Click to add fields",
        "selectedTemplateTokens": "Current order",
        "moveUp": "Move up",
        "moveDown": "Move down",
        "remove": "Remove",
        "generateTemplate": "Generate expression",
        "token_uploader": "Uploader",
        "token_title": "Title",
        "token_id": "Video ID",
        "token_playlist_index": "Part index",
        "token_upload_date": "Upload date",
        "token_ext": "Extension",
    },
    "ja-JP": {},
    "ko-KR": {},
}
TEXT["ja-JP"] = TEXT["en-US"] | {"download": "ダウンロード", "tasks": "タスク", "settings": "設定", "help": "ヘルプ"}
TEXT["ko-KR"] = TEXT["en-US"] | {"download": "다운로드", "tasks": "작업", "settings": "설정", "help": "도움말"}


class WebUiRuntime:
    def __init__(self) -> None:
        self.server = None
        self.thread: threading.Thread | None = None
        self.url = ""

    def start(self, port: int) -> str:
        if self.server:
            return self.url
        self.server, self.url = create_server(port=port)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        return self.url

    def stop(self) -> None:
        if not self.server:
            return
        self.server.shutdown()
        self.server.server_close()
        self.server = None
        self.thread = None
        self.url = ""

    def is_running(self) -> bool:
        return self.server is not None


TEMPLATE_TOKEN_ORDER = ("uploader", "title", "id", "playlist_index", "upload_date", "ext")
CREDENTIAL_MODES = ("none", "firefox", "cookiesFile")


def enable_dpi_awareness() -> None:
    if os.name != "nt":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            return


class ToggleRow(ttk.Frame):
    def __init__(self, master: tk.Misc, *, variable: tk.BooleanVar, text: str = "", command: Any | None = None):
        super().__init__(master)
        self.variable = variable
        self.command = command
        self.button = ttk.Button(self, width=3, command=self.toggle)
        self.button.grid(row=0, column=0, sticky="w")
        self.label = ttk.Label(self, text=text)
        self.label.grid(row=0, column=1, sticky="w", padx=(8, 0))
        self.variable.trace_add("write", lambda *_args: self.refresh())
        self.refresh()

    def set_text(self, text: str) -> None:
        self.label.configure(text=text)

    def indicator_text(self) -> str:
        return str(self.button.cget("text"))

    def toggle(self) -> None:
        self.variable.set(not bool(self.variable.get()))
        if self.command:
            self.command()

    def refresh(self) -> None:
        self.button.configure(text="✓" if self.variable.get() else "")


def system_theme() -> str:
    if os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
                return "light" if winreg.QueryValueEx(key, "AppsUseLightTheme")[0] else "dark"
        except OSError:
            pass
    return "light"


class DesktopApp:
    def __init__(self, root: tk.Tk):
        prepare_runtime()
        self.root = root
        self.settings = load_settings()
        self.service = YtDlpService()
        self.tasks = TASKS
        self._opened_task = ""
        self.webui = WebUiRuntime()
        self.queue: queue.Queue[tuple[str, Any]] = queue.Queue()
        self.info: dict[str, Any] | None = None
        self.formats: list[dict[str, Any]] = []
        self.entries: list[dict[str, Any]] = []
        self.template_tokens: list[str] = []
        self.selected_task_id = ""
        self.force_exit = False
        self.settings_dirty = False
        self._loading_settings = False

        self.vars: dict[str, tk.Variable] = {}
        self.labels: dict[str, Any] = {}
        self.frames: dict[str, ttk.Frame] = {}

        self.root.title("Bili Download Studio")
        self.configure_dpi_scaling()
        scale = max(1, self.root.winfo_fpixels("1i") / 96)
        width = min(int(1130 * scale), self.root.winfo_screenwidth() - 60)
        height = min(int(740 * scale), self.root.winfo_screenheight() - 100)
        self.root.geometry(f"{width}x{height}")
        self.root.minsize(980, 660)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.build_ui()
        self.apply_theme()
        self.apply_language()
        self.load_settings_into_form()
        self.track_settings_dirty()
        self.refresh_paths()
        self.show_view("download")
        self.root.after(200, self.process_queue)
        self.root.after(1000, lambda: self.refresh_task_views(reschedule=True))

        if self.settings.get("enableWebUi"):
            self.start_webui(open_browser=bool(self.settings.get("openWebUiOnStart")))

    def text(self, key: str) -> str:
        language = self.settings.get("language", "zh-CN")
        return (TEXT.get(language) or TEXT["zh-CN"]).get(key) or TEXT["zh-CN"].get(key) or key

    def configure_dpi_scaling(self) -> None:
        try:
            dpi = float(self.root.winfo_fpixels("1i"))
            self.root.tk.call("tk", "scaling", max(1.0, dpi / 72.0))
        except tk.TclError:
            return

    def build_ui(self) -> None:
        self.style = ttk.Style()
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(0, weight=1)
        self.sidebar = ttk.Frame(self.root, padding=18, style="Sidebar.TFrame")
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.main = ttk.Frame(self.root, padding=20, style="App.TFrame")
        self.main.grid(row=0, column=1, sticky="nsew")
        self.main.columnconfigure(0, weight=1)
        self.main.rowconfigure(1, weight=1)

        title = ttk.Label(self.sidebar, text="Bili Download Studio", style="Brand.TLabel")
        title.pack(anchor="w", pady=(0, 20))
        self.nav_buttons = {}
        for view, key in (("download", "download"), ("tasks", "tasks"), ("settings", "settings"), ("help", "help")):
            button = ttk.Button(self.sidebar, command=lambda item=view: self.show_view(item), style="Nav.TButton")
            button.pack(fill="x", pady=5)
            self.nav_buttons[view] = (button, key)
        ttk.Separator(self.sidebar).pack(fill="x", pady=16)
        self.webui_status = ttk.Label(self.sidebar, wraplength=220)
        self.webui_status.pack(anchor="w")
        self.engine_label = ttk.Label(self.sidebar, text=f"yt-dlp {yt_dlp.version.__version__}\nApp {__version__}", wraplength=220)
        self.engine_label.pack(anchor="w", pady=(12, 0))

        self.header = ttk.Label(self.main, style="Header.TLabel")
        self.header.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        self.content = ttk.Frame(self.main, style="App.TFrame")
        self.content.grid(row=1, column=0, sticky="nsew")
        self.content.rowconfigure(0, weight=1)
        self.content.columnconfigure(0, weight=1)

        self.build_download_view()
        self.build_tasks_view()
        self.build_settings_view()
        self.build_help_view()

    def build_download_view(self) -> None:
        frame = ttk.Frame(self.content, style="App.TFrame")
        frame.grid(row=0, column=0, sticky="nsew")
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(2, weight=1)
        self.frames["download"] = frame

        url_box = ttk.LabelFrame(frame, padding=14)
        url_box.grid(row=0, column=0, sticky="ew")
        url_box.columnconfigure(1, weight=1)
        self.labels["urlFrame"] = (url_box, "url")
        self.labels["urlLabel"] = ttk.Label(url_box)
        self.labels["urlLabel"].grid(row=0, column=0, sticky="w", padx=(0, 10))
        self.vars["url"] = tk.StringVar()
        ttk.Entry(url_box, textvariable=self.vars["url"]).grid(row=0, column=1, sticky="ew")
        self.parse_button = ttk.Button(url_box, command=self.parse_video, style="Accent.TButton")
        self.parse_button.grid(row=0, column=2, padx=(10, 0))
        self.labels["credentialLabel"] = (ttk.Label(url_box), "credentialMode")
        self.labels["credentialLabel"][0].grid(row=1, column=0, sticky="w", padx=(0, 10), pady=(10, 0))
        self.vars["credentialMode"] = tk.StringVar()
        self.credential_combo = ttk.Combobox(url_box, textvariable=self.vars["credentialMode"], state="readonly", width=24)
        self.credential_combo.grid(row=1, column=1, sticky="w", pady=(10, 0))

        options = ttk.LabelFrame(frame, padding=14)
        options.grid(row=1, column=0, sticky="ew", pady=12)
        options.columnconfigure(1, weight=1)
        options.columnconfigure(3, weight=1)
        self.labels["optionsFrame"] = (options, "settings")

        self.labels["partLabel"] = ttk.Label(options)
        self.labels["partLabel"].grid(row=0, column=0, sticky="w")
        self.vars["entry"] = tk.StringVar()
        self.entry_combo = ttk.Combobox(options, textvariable=self.vars["entry"], state="readonly")
        self.entry_combo.grid(row=0, column=1, sticky="ew", padx=(8, 18))

        self.labels["mergeFormatLabel"] = ttk.Label(options)
        self.labels["mergeFormatLabel"].grid(row=0, column=2, sticky="w")
        self.vars["mergeFormat"] = tk.StringVar()
        self.merge_combo = ttk.Combobox(options, textvariable=self.vars["mergeFormat"], values=["mp4", "mkv"], state="readonly", width=8)
        self.merge_combo.grid(row=0, column=3, sticky="ew", padx=(8, 18))

        self.labels["retriesLabel"] = ttk.Label(options)
        self.labels["retriesLabel"].grid(row=0, column=4, sticky="w")
        self.vars["retries"] = tk.IntVar()
        ttk.Spinbox(options, from_=0, to=10, textvariable=self.vars["retries"], width=6).grid(row=0, column=5, padx=(8, 0))

        self.labels["templateLabel"] = ttk.Label(options)
        self.labels["templateLabel"].grid(row=1, column=0, sticky="w", pady=(12, 0))
        self.vars["template"] = tk.StringVar()
        ttk.Entry(options, textvariable=self.vars["template"]).grid(row=1, column=1, columnspan=5, sticky="ew", padx=(8, 0), pady=(12, 0))

        split = ttk.PanedWindow(frame, orient=tk.HORIZONTAL)
        split.grid(row=2, column=0, sticky="nsew")
        quality_box = ttk.LabelFrame(split, padding=12)
        self.labels["qualityFrame"] = (quality_box, "quality")
        self.quality_list = tk.Listbox(quality_box, width=39, height=12, exportselection=False)
        self.quality_list.pack(fill="both", expand=True)
        task_box = ttk.LabelFrame(split, padding=12)
        self.labels["activeFrame"] = (task_box, "tasks")
        self.progress = ttk.Progressbar(task_box, maximum=100)
        self.progress.pack(fill="x", pady=(0, 10))
        self.task_status = ttk.Label(task_box)
        self.task_status.pack(anchor="w")
        self.log_text = tk.Text(task_box, width=32, height=16, wrap="word")
        self.log_text.pack(fill="both", expand=True, pady=(8, 0))
        split.add(quality_box, weight=1)
        split.add(task_box, weight=2)

        actions = ttk.Frame(frame)
        actions.grid(row=3, column=0, sticky="ew", pady=(12, 0))
        self.download_button = ttk.Button(actions, command=self.start_download, style="Accent.TButton")
        self.download_button.pack(side="left")
        self.open_downloads_button = ttk.Button(actions, command=self.open_downloads)
        self.open_downloads_button.pack(side="left", padx=10)

    def build_tasks_view(self) -> None:
        frame = ttk.Frame(self.content, style="App.TFrame")
        frame.grid(row=0, column=0, sticky="nsew")
        frame.rowconfigure(1, weight=1)
        frame.columnconfigure(0, weight=1)
        self.frames["tasks"] = frame
        top = ttk.Frame(frame)
        top.grid(row=0, column=0, sticky="ew")
        self.refresh_tasks_button = ttk.Button(top, command=self.refresh_task_views)
        self.refresh_tasks_button.pack(side="right")
        self.task_tree = ttk.Treeview(frame, columns=("status", "progress", "file"), show="headings")
        self.task_tree.heading("status", text="Status")
        self.task_tree.heading("progress", text="Progress")
        self.task_tree.heading("file", text="File")
        self.task_tree.column("status", width=110, anchor="w")
        self.task_tree.column("progress", width=90, anchor="w")
        self.task_tree.column("file", width=720, anchor="w")
        self.task_tree.grid(row=1, column=0, sticky="nsew", pady=(12, 0))

    def build_settings_view(self) -> None:
        outer = ttk.Frame(self.content, style="App.TFrame")
        outer.grid(row=0, column=0, sticky="nsew")
        outer.rowconfigure(0, weight=1)
        outer.columnconfigure(0, weight=1)
        self.frames["settings"] = outer
        self.settings_canvas = tk.Canvas(outer, highlightthickness=0)
        self.settings_canvas.grid(row=0, column=0, sticky="nsew")
        settings_scrollbar = ttk.Scrollbar(outer, orient=tk.VERTICAL, command=self.settings_canvas.yview)
        settings_scrollbar.grid(row=0, column=1, sticky="ns")
        self.settings_canvas.configure(yscrollcommand=settings_scrollbar.set)
        frame = ttk.Frame(self.settings_canvas, style="App.TFrame")
        frame.columnconfigure(0, weight=1)
        self.settings_canvas_window = self.settings_canvas.create_window((0, 0), window=frame, anchor="nw")
        frame.bind("<Configure>", lambda _event: self.settings_canvas.configure(scrollregion=self.settings_canvas.bbox("all")))
        self.settings_canvas.bind(
            "<Configure>",
            lambda event: self.settings_canvas.itemconfigure(self.settings_canvas_window, width=event.width),
        )

        web = ttk.LabelFrame(frame, padding=16)
        web.grid(row=0, column=0, sticky="ew")
        web.columnconfigure(1, weight=1)
        self.labels["webFrame"] = (web, "webUiSection")
        self.vars["enableWebUi"] = tk.BooleanVar()
        self.vars["openWebUiOnStart"] = tk.BooleanVar()
        self.vars["keepRunning"] = tk.BooleanVar()
        self.vars["webUiPort"] = tk.IntVar()
        self.enable_webui_toggle = ToggleRow(web, variable=self.vars["enableWebUi"])
        self.enable_webui_toggle.grid(row=0, column=0, sticky="w")
        self.open_webui_start_toggle = ToggleRow(web, variable=self.vars["openWebUiOnStart"])
        self.open_webui_start_toggle.grid(row=1, column=0, columnspan=2, sticky="w", pady=6)
        self.keep_running_toggle = ToggleRow(web, variable=self.vars["keepRunning"])
        self.keep_running_toggle.grid(row=2, column=0, columnspan=2, sticky="w")
        self.labels["webUiPortLabel"] = ttk.Label(web)
        self.labels["webUiPortLabel"].grid(row=0, column=1, sticky="e", padx=(10, 8))
        ttk.Spinbox(web, from_=1024, to=65535, textvariable=self.vars["webUiPort"], width=8).grid(row=0, column=2, sticky="w")
        self.webui_help = ttk.Label(web, wraplength=760)
        self.webui_help.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(10, 0))
        self.start_webui_button = ttk.Button(web, command=lambda: self.start_webui(open_browser=False))
        self.start_webui_button.grid(row=4, column=0, sticky="ew", pady=(12, 0))
        self.stop_webui_button = ttk.Button(web, command=self.stop_webui)
        self.stop_webui_button.grid(row=4, column=1, sticky="ew", padx=8, pady=(12, 0))
        self.open_webui_button = ttk.Button(web, command=self.open_webui)
        self.open_webui_button.grid(row=4, column=2, sticky="ew", pady=(12, 0))

        general = ttk.LabelFrame(frame, padding=16)
        general.grid(row=1, column=0, sticky="ew", pady=12)
        general.columnconfigure(1, weight=1)
        self.labels["generalFrame"] = (general, "settings")
        self.labels["languageLabel"] = ttk.Label(general)
        self.labels["languageLabel"].grid(row=0, column=0, sticky="w")
        self.vars["language"] = tk.StringVar()
        language_values = [item["code"] for item in SUPPORTED_LANGUAGES]
        self.language_combo = ttk.Combobox(general, textvariable=self.vars["language"], values=language_values, state="readonly")
        self.language_combo.grid(row=0, column=1, sticky="ew", padx=(10, 0))
        self.language_combo.bind("<<ComboboxSelected>>", lambda _event: self.preview_language())
        self.labels["themeLabel"] = ttk.Label(general)
        self.labels["themeLabel"].grid(row=1, column=0, sticky="w", pady=(10, 0))
        self.vars["theme"] = tk.StringVar()
        self.theme_combo = ttk.Combobox(general, textvariable=self.vars["theme"], values=["system", "light", "dark"], state="readonly")
        self.theme_combo.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=(10, 0))
        self.theme_combo.bind("<<ComboboxSelected>>", lambda _event: self.apply_theme())
        self.labels["downloadRootLabel"] = ttk.Label(general)
        self.labels["downloadRootLabel"].grid(row=2, column=0, sticky="w", pady=(10, 0))
        self.vars["downloadRoot"] = tk.StringVar()
        ttk.Entry(general, textvariable=self.vars["downloadRoot"]).grid(row=2, column=1, sticky="ew", padx=(10, 0), pady=(10, 0))
        self.choose_button = ttk.Button(general, command=self.choose_download_root)
        self.choose_button.grid(row=2, column=2, padx=(8, 0), pady=(10, 0))
        self.labels["defaultQualityLabel"] = ttk.Label(general)
        self.labels["defaultQualityLabel"].grid(row=3, column=0, sticky="w", pady=(10, 0))
        self.vars["defaultFormat"] = tk.StringVar()
        self.default_format_combo = ttk.Combobox(general, textvariable=self.vars["defaultFormat"], values=["best", "manual"], state="readonly")
        self.default_format_combo.grid(row=3, column=1, sticky="ew", padx=(10, 0), pady=(10, 0))
        self.labels["settingsCredentialLabel"] = (ttk.Label(general), "credentialMode")
        self.labels["settingsCredentialLabel"][0].grid(row=4, column=0, sticky="w", pady=(10, 0))
        self.settings_credential_combo = ttk.Combobox(general, textvariable=self.vars["credentialMode"], state="readonly")
        self.settings_credential_combo.grid(row=4, column=1, sticky="ew", padx=(10, 0), pady=(10, 0))
        self.labels["cookiesFileLabel"] = (ttk.Label(general), "cookiesFile")
        self.labels["cookiesFileLabel"][0].grid(row=5, column=0, sticky="w", pady=(10, 0))
        self.vars["cookiesFile"] = tk.StringVar()
        ttk.Entry(general, textvariable=self.vars["cookiesFile"]).grid(row=5, column=1, sticky="ew", padx=(10, 0), pady=(10, 0))
        self.choose_cookies_button = ttk.Button(general, command=self.choose_cookies_file)
        self.choose_cookies_button.grid(row=5, column=2, padx=(8, 0), pady=(10, 0))
        self.credential_help_label = ttk.Label(general, wraplength=760)
        self.credential_help_label.grid(row=6, column=1, columnspan=2, sticky="ew", padx=(10, 0), pady=(4, 0))
        credential_actions = ttk.Frame(general)
        credential_actions.grid(row=7, column=1, columnspan=2, sticky="ew", padx=(10, 0), pady=(10, 0))
        self.credential_help_button = ttk.Button(credential_actions, command=self.show_cookie_guide)
        self.credential_help_button.grid(row=1, column=0, sticky="ew", padx=3, pady=3)
        self.export_firefox_cookies_button = ttk.Button(credential_actions, command=lambda: self.export_browser_cookies("firefox"))
        self.export_firefox_cookies_button.grid(row=1, column=1, sticky="ew", padx=3, pady=3)
        self.chrome_helper_guide_button = ttk.Button(credential_actions, command=self.show_chrome_helper_guide)
        self.chrome_helper_guide_button.grid(row=0, column=0, sticky="ew", padx=3, pady=3)
        self.open_chrome_helper_button = ttk.Button(credential_actions, command=self.open_chrome_helper_folder, style="Accent.TButton")
        self.open_chrome_helper_button.grid(row=0, column=1, sticky="ew", padx=3, pady=3)
        self.vars["autoOpenDone"] = tk.BooleanVar()
        self.auto_open_done_toggle = ToggleRow(general, variable=self.vars["autoOpenDone"])
        self.auto_open_done_toggle.grid(row=8, column=1, sticky="w", padx=(10, 0), pady=(10, 0))
        self.save_button = ttk.Button(general, command=self.save_settings, style="Accent.TButton")
        self.save_button.grid(row=9, column=1, sticky="e", pady=(14, 0))
        self.exit_button = ttk.Button(general, command=self.exit_app)
        self.exit_button.grid(row=9, column=2, sticky="e", padx=(8, 0), pady=(14, 0))

        template_box = ttk.LabelFrame(frame, padding=16)
        template_box.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        template_box.columnconfigure(1, weight=1)
        self.labels["templateBuilderFrame"] = (template_box, "templateBuilder")
        self.labels["settingsTemplateLabel"] = (ttk.Label(template_box), "template")
        self.labels["settingsTemplateLabel"][0].grid(row=0, column=0, sticky="w")
        ttk.Entry(template_box, textvariable=self.vars["template"]).grid(row=0, column=1, sticky="ew", padx=(10, 0))
        self.labels["templateTokensLabel"] = (ttk.Label(template_box), "templateTokens")
        self.labels["templateTokensLabel"][0].grid(row=1, column=0, sticky="nw", pady=(14, 0))
        token_buttons = ttk.Frame(template_box)
        token_buttons.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=(10, 0))
        self.template_token_buttons = {}
        for index, token in enumerate(TEMPLATE_TOKEN_ORDER):
            button = ttk.Button(token_buttons, command=lambda item=token: self.add_template_token(item))
            button.grid(row=index // 3, column=index % 3, sticky="ew", padx=(0 if index % 3 == 0 else 8, 0), pady=4)
            token_buttons.columnconfigure(index % 3, weight=1)
            self.template_token_buttons[token] = button
        self.labels["selectedTemplateTokensLabel"] = (ttk.Label(template_box), "selectedTemplateTokens")
        self.labels["selectedTemplateTokensLabel"][0].grid(row=2, column=0, sticky="nw", pady=(10, 0))
        token_order_frame = ttk.Frame(template_box)
        token_order_frame.grid(row=2, column=1, sticky="ew", padx=(10, 0), pady=(10, 0))
        token_order_frame.columnconfigure(0, weight=1)
        self.template_token_list = tk.Listbox(token_order_frame, height=4, exportselection=False)
        self.template_token_list.grid(row=0, column=0, rowspan=4, sticky="ew")
        self.move_up_button = ttk.Button(token_order_frame, command=lambda: self.move_template_token(-1))
        self.move_up_button.grid(row=0, column=1, sticky="ew", padx=(8, 0))
        self.move_down_button = ttk.Button(token_order_frame, command=lambda: self.move_template_token(1))
        self.move_down_button.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=(6, 0))
        self.remove_token_button = ttk.Button(token_order_frame, command=self.remove_template_token)
        self.remove_token_button.grid(row=2, column=1, sticky="ew", padx=(8, 0), pady=(6, 0))
        self.generate_template_button = ttk.Button(token_order_frame, command=self.generate_template_from_tokens)
        self.generate_template_button.grid(row=3, column=1, sticky="ew", padx=(8, 0), pady=(6, 0))
        self.path_label = ttk.Label(frame, wraplength=820)
        self.path_label.grid(row=3, column=0, sticky="ew")

    def build_help_view(self) -> None:
        frame = ttk.Frame(self.content, style="App.TFrame")
        frame.grid(row=0, column=0, sticky="nsew")
        frame.rowconfigure(1, weight=1)
        frame.columnconfigure(0, weight=1)
        self.frames["help"] = frame
        buttons = ttk.Frame(frame)
        buttons.grid(row=0, column=0, sticky="ew")
        self.user_doc_button = ttk.Button(buttons, command=lambda: self.load_doc("USER_GUIDE.md"))
        self.user_doc_button.pack(side="left")
        self.tech_doc_button = ttk.Button(buttons, command=lambda: self.load_doc("TECHNICAL_HANDOFF.md"))
        self.tech_doc_button.pack(side="left", padx=8)
        self.help_text = tk.Text(frame, wrap="word")
        self.help_text.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        self.load_doc("USER_GUIDE.md")

    def apply_theme(self) -> None:
        theme = self.vars.get("theme").get() if "theme" in self.vars else ""
        theme = theme or self.settings.get("theme", "light")
        if theme == "system":
            theme = system_theme()
        self._theme = theme
        colors = {
            "light": {
                "bg": "#eef3f8",
                "surface": "#ffffff",
                "surface_soft": "#f7f9fc",
                "text": "#182230",
                "muted": "#667085",
                "line": "#d5dde8",
                "accent": "#0969da",
                "accent_strong": "#0557b8",
                "accent_text": "#ffffff",
            },
            "dark": {
                "bg": "#111820",
                "surface": "#18212b",
                "surface_soft": "#202b36",
                "text": "#edf2f7",
                "muted": "#a3afbf",
                "line": "#344250",
                "accent": "#58a6ff",
                "accent_strong": "#80bdff",
                "accent_text": "#07111c",
            },
        }[theme]
        self.root.configure(bg=colors["bg"])
        self.style.theme_use("clam")
        self.style.configure(
            ".",
            background=colors["surface"],
            foreground=colors["text"],
            fieldbackground=colors["surface"],
            bordercolor=colors["line"],
            lightcolor=colors["line"],
            darkcolor=colors["line"],
            troughcolor=colors["surface_soft"],
        )
        self.style.configure("App.TFrame", background=colors["bg"])
        self.style.configure("TFrame", background=colors["surface"])
        self.style.configure("Sidebar.TFrame", background=colors["surface"])
        self.style.configure("TLabel", background=colors["surface"], foreground=colors["text"])
        self.style.configure("Brand.TLabel", font=("Segoe UI", 15, "bold"), background=colors["surface"])
        self.style.configure("Header.TLabel", font=("Segoe UI", 22, "bold"), background=colors["bg"], foreground=colors["text"])
        self.style.configure("TButton", padding=(12, 8), background=colors["surface_soft"], foreground=colors["text"], bordercolor=colors["line"])
        self.style.map("TButton", background=[("active", colors["surface_soft"])], foreground=[("disabled", colors["muted"])])
        self.style.configure("Accent.TButton", background=colors["accent"], foreground=colors["accent_text"], bordercolor=colors["accent"])
        self.style.map(
            "Accent.TButton",
            background=[("active", colors["accent_strong"]), ("pressed", colors["accent_strong"]), ("disabled", colors["line"])],
            foreground=[("disabled", colors["muted"])],
        )
        self.style.configure("Nav.TButton", anchor="w", padding=(12, 10), background=colors["surface"], foreground=colors["text"], bordercolor=colors["surface"])
        self.style.configure("Active.Nav.TButton", anchor="w", padding=(12, 10), background=colors["surface_soft"], foreground=colors["accent"], bordercolor=colors["surface_soft"])
        self.style.map("Nav.TButton", background=[("active", colors["surface_soft"])], foreground=[("active", colors["accent"])])
        self.style.configure("TEntry", fieldbackground=colors["surface"], foreground=colors["text"], insertcolor=colors["text"], bordercolor=colors["line"])
        self.style.configure("TCombobox", fieldbackground=colors["surface"], foreground=colors["text"], arrowcolor=colors["text"], bordercolor=colors["line"])
        self.style.configure("TSpinbox", fieldbackground=colors["surface"], foreground=colors["text"], arrowcolor=colors["text"], bordercolor=colors["line"])
        self.style.configure("TLabelframe", background=colors["surface"], foreground=colors["text"], bordercolor=colors["line"])
        self.style.configure("TLabelframe.Label", background=colors["surface"], foreground=colors["accent"], font=("Segoe UI", 10, "bold"))
        self.style.map("TCombobox", fieldbackground=[("readonly", colors["surface_soft"])],
                       foreground=[("readonly", colors["text"])])
        self.style.configure("Horizontal.TProgressbar", background=colors["accent"])
        self.style.configure("Treeview", rowheight=int(self.root.winfo_fpixels("0.32i")), background=colors["surface"], fieldbackground=colors["surface"], foreground=colors["text"], bordercolor=colors["line"])
        self.style.configure("Treeview.Heading", background=colors["surface_soft"], foreground=colors["text"], font=("Segoe UI", 10, "bold"))
        if getattr(self, "settings_canvas", None):
            self.settings_canvas.configure(bg=colors["bg"])
        for widget in (
            getattr(self, "log_text", None),
            getattr(self, "help_text", None),
            getattr(self, "quality_list", None),
            getattr(self, "template_token_list", None),
        ):
            if widget:
                widget.configure(
                    bg=colors["surface"],
                    fg=colors["text"],
                    selectbackground=colors["accent"],
                    selectforeground=colors["accent_text"],
                    highlightthickness=1,
                    highlightbackground=colors["line"],
                    borderwidth=0,
                )
                if isinstance(widget, tk.Text):
                    widget.configure(insertbackground=colors["text"])

    def apply_language(self) -> None:
        self.root.title(self.text("app"))
        for view, (button, key) in self.nav_buttons.items():
            button.configure(text=self.text(key))
        self.header.configure(text=self.text(getattr(self, "current_view", "download")))
        for key, value in self.labels.items():
            if isinstance(value, tuple):
                widget, text_key = value
                widget.configure(text=self.text(text_key))
            else:
                value.configure(text=self.text(key.replace("Label", "")))
        self.parse_button.configure(text=self.text("parse"))
        selected_credential = self.selected_credential_mode()
        credential_values = self.credential_display_values()
        self.credential_combo.configure(values=credential_values)
        self.settings_credential_combo.configure(values=credential_values)
        self.set_credential_mode(selected_credential)
        self.download_button.configure(text=self.text("startDownload"))
        self.open_downloads_button.configure(text=self.text("openDownloads"))
        self.refresh_tasks_button.configure(text=self.text("refresh"))
        self.enable_webui_toggle.set_text(self.text("enableWebUi"))
        self.open_webui_start_toggle.set_text(self.text("openWebUiOnStart"))
        self.keep_running_toggle.set_text(self.text("keepBackground"))
        self.webui_help.configure(text=self.text("webUiRuntimeHelp"))
        self.start_webui_button.configure(text=self.text("startWebUi"))
        self.stop_webui_button.configure(text=self.text("stopWebUi"))
        self.open_webui_button.configure(text=self.text("openWebUi"))
        self.choose_button.configure(text=self.text("choose"))
        self.choose_cookies_button.configure(text=self.text("chooseCookies"))
        self.credential_help_label.configure(text=self.text("credentialHelpText"))
        self.credential_help_button.configure(text=self.text("credentialHelp"))
        self.export_firefox_cookies_button.configure(text=self.text("exportFirefoxCookies"))
        self.chrome_helper_guide_button.configure(text=self.text("chromeHelperGuide"))
        self.open_chrome_helper_button.configure(text=self.text("openChromeHelperFolder"))
        self.save_button.configure(text=self.text("save"))
        self.exit_button.configure(text=self.text("exit"))
        self.auto_open_done_toggle.set_text(self.text("autoOpenDone"))
        for token, button in self.template_token_buttons.items():
            button.configure(text=self.text(f"token_{token}"))
        self.move_up_button.configure(text=self.text("moveUp"))
        self.move_down_button.configure(text=self.text("moveDown"))
        self.remove_token_button.configure(text=self.text("remove"))
        self.generate_template_button.configure(text=self.text("generateTemplate"))
        self.render_template_tokens()
        self.user_doc_button.configure(text=self.text("userGuide"))
        self.tech_doc_button.configure(text=self.text("techHandoff"))
        self.task_tree.heading("status", text=self.text("tasks"))
        self.task_tree.heading("progress", text="%")
        self.task_tree.heading("file", text=self.text("template"))
        self.update_webui_status()

    def credential_display(self, mode: str) -> str:
        if mode not in CREDENTIAL_MODES:
            mode = "none"
        return self.text(f"credential_{mode}")

    def credential_display_values(self) -> list[str]:
        return [self.credential_display(mode) for mode in CREDENTIAL_MODES]

    def selected_credential_mode(self) -> str:
        value = self.vars.get("credentialMode").get() if "credentialMode" in self.vars else ""
        for mode in CREDENTIAL_MODES:
            if value in {mode, self.credential_display(mode)}:
                return mode
        saved_mode = str(self.settings.get("credentialMode") or "none")
        return saved_mode if saved_mode in CREDENTIAL_MODES else "none"

    def set_credential_mode(self, mode: str) -> None:
        if mode not in CREDENTIAL_MODES:
            mode = "none"
        previous_loading = self._loading_settings
        self._loading_settings = True
        self.vars["credentialMode"].set(self.credential_display(mode))
        self._loading_settings = previous_loading

    def token_label(self, token: str) -> str:
        return self.text(f"token_{token}")

    def render_template_tokens(self) -> None:
        if not getattr(self, "template_token_list", None):
            return
        selected = self.template_token_list.curselection()
        self.template_token_list.delete(0, tk.END)
        for token in self.template_tokens:
            self.template_token_list.insert(tk.END, self.token_label(token))
        if selected and selected[0] < len(self.template_tokens):
            self.template_token_list.selection_set(selected[0])

    def add_template_token(self, token: str) -> None:
        if token not in TEMPLATE_TOKEN_ORDER or token in self.template_tokens:
            return
        self.template_tokens.append(token)
        self.generate_template_from_tokens()

    def selected_template_token_index(self) -> int | None:
        selected = self.template_token_list.curselection()
        return selected[0] if selected else None

    def move_template_token(self, delta: int) -> None:
        index = self.selected_template_token_index()
        if index is None:
            return
        new_index = index + delta
        if new_index < 0 or new_index >= len(self.template_tokens):
            return
        self.template_tokens[index], self.template_tokens[new_index] = self.template_tokens[new_index], self.template_tokens[index]
        self.generate_template_from_tokens(select_index=new_index)

    def remove_template_token(self) -> None:
        index = self.selected_template_token_index()
        if index is None:
            return
        del self.template_tokens[index]
        self.generate_template_from_tokens(select_index=max(0, index - 1))

    def generate_template_from_tokens(self, *, select_index: int | None = None) -> None:
        self.vars["template"].set(build_template_from_tokens(self.template_tokens))
        self.render_template_tokens()
        if select_index is not None and self.template_tokens:
            self.template_token_list.selection_set(min(select_index, len(self.template_tokens) - 1))

    def mark_settings_dirty(self, *_args: object) -> None:
        if not self._loading_settings:
            self.settings_dirty = True

    def track_settings_dirty(self) -> None:
        for key in (
            "language",
            "theme",
            "downloadRoot",
            "defaultFormat",
            "template",
            "credentialMode",
            "cookiesFile",
            "mergeFormat",
            "retries",
            "enableWebUi",
            "webUiPort",
            "openWebUiOnStart",
            "keepRunning",
            "autoOpenDone",
        ):
            self.vars[key].trace_add("write", self.mark_settings_dirty)

    def discard_settings_changes(self) -> None:
        self.settings = load_settings()
        self.load_settings_into_form()
        self.apply_theme()
        self.apply_language()

    def confirm_leave_settings(self) -> bool:
        if not self.settings_dirty:
            return True
        answer = messagebox.askyesnocancel(self.text("unsavedTitle"), self.text("unsavedMessage"))
        if answer is None:
            return False
        if answer:
            self.save_settings(show_message=False)
            return True
        self.discard_settings_changes()
        return True

    def show_view(self, view: str) -> None:
        current_view = getattr(self, "current_view", "")
        if current_view == "settings" and view != "settings" and not self.confirm_leave_settings():
            return
        self.current_view = view
        for frame in self.frames.values():
            frame.grid_remove()
        self.frames[view].grid()
        self.header.configure(text=self.text(view))
        for item, (button, _key) in self.nav_buttons.items():
            button.configure(style="Active.Nav.TButton" if item == view else "Nav.TButton")

    def load_settings_into_form(self) -> None:
        self._loading_settings = True
        self.set_credential_mode(str(self.settings["credentialMode"]))
        self.vars["cookiesFile"].set(self.settings["cookiesFile"])
        self.vars["mergeFormat"].set(self.settings["mergeFormat"])
        self.vars["retries"].set(self.settings["retries"])
        self.vars["template"].set(self.settings["filenameTemplate"])
        self.vars["enableWebUi"].set(self.settings["enableWebUi"])
        self.vars["openWebUiOnStart"].set(self.settings["openWebUiOnStart"])
        self.vars["keepRunning"].set(self.settings["keepRunningInBackground"])
        self.vars["webUiPort"].set(self.settings["webUiPort"])
        self.vars["language"].set(self.settings["language"])
        self.vars["theme"].set(self.settings["theme"])
        self.vars["downloadRoot"].set(self.settings["downloadRoot"])
        self.vars["defaultFormat"].set(self.settings["defaultFormat"])
        self.vars["autoOpenDone"].set(self.settings["autoOpenDownloadsWhenDone"])
        self.template_tokens = list(self.settings["filenameTemplateTokens"])
        self.render_template_tokens()
        self._loading_settings = False
        self.settings_dirty = False

    def refresh_paths(self) -> None:
        paths = app_paths()
        self.path_label.configure(
            text=f"Data: {paths.app_home}\nSettings: {paths.settings_file}\nDownloads: {resolve_download_root(self.settings)}"
        )

    def parse_video(self) -> None:
        url = self.vars["url"].get().strip()
        if not url:
            messagebox.showwarning(self.text("app"), self.text("url"))
            return
        self.parse_button.configure(state="disabled")
        self.task_status.configure(text=self.text("parsing"))
        credential_mode = self.selected_credential_mode()
        cookies_file = self.vars["cookiesFile"].get().strip()
        threading.Thread(target=self._parse_worker, args=(url, credential_mode, cookies_file), daemon=True).start()

    def _parse_worker(self, url: str, credential_mode: str, cookies_file: str) -> None:
        try:
            info = self.service.extract_info(
                url,
                use_browser_cookies=credential_mode == "chrome",
                credential_mode=credential_mode,
                cookies_file=cookies_file,
            )
            source = first_entry_with_formats(info)
            payload = {
                "info": info,
                "entries": extract_entries(info),
                "formats": list_video_formats(source),
            }
            self.queue.put(("parsed", payload))
        except Exception as exc:
            self.queue.put(("error", friendly_download_error(exc)))

    def render_parsed(self, payload: dict[str, Any]) -> None:
        self.info = payload["info"]
        self.entries = payload["entries"]
        self.formats = payload["formats"]
        self.entry_combo.configure(values=[f"{entry['index']}. {entry['title']}" for entry in self.entries])
        if self.entries:
            self.entry_combo.current(0)
        self.quality_list.delete(0, tk.END)
        for item in self.formats:
            self.quality_list.insert(tk.END, f"{item['id']}  {item['label']}")
        if self.formats:
            self.quality_list.selection_set(0)
        self.task_status.configure(text=self.text("ready"))

    def selected_format_id(self) -> str:
        selected = self.quality_list.curselection()
        if not selected:
            return ""
        return self.formats[selected[0]]["id"]

    def selected_entry_index(self) -> int | None:
        value = self.vars["entry"].get()
        if not value:
            return None
        return int(value.split(".", 1)[0])

    def start_download(self) -> None:
        format_id = self.selected_format_id()
        if not self.info or not format_id:
            messagebox.showwarning(self.text("app"), self.text("selectFirst"))
            return
        settings = load_settings()
        download_root = resolve_download_root(settings)
        download_root.mkdir(parents=True, exist_ok=True)
        url = self.vars["url"].get().strip()
        started_at = time.time()
        credential_mode = self.selected_credential_mode()
        cookies_file = self.vars["cookiesFile"].get().strip()

        def worker(task_id: str) -> None:
            try:
                self.service.download(
                    url=url,
                    download_root=download_root,
                    format_id=format_id,
                    template=self.vars["template"].get(),
                    entry_index=self.selected_entry_index(),
                    use_browser_cookies=credential_mode == "chrome",
                    credential_mode=credential_mode,
                    cookies_file=cookies_file,
                    merge_format=self.vars["mergeFormat"].get(),
                    retries=self.vars["retries"].get(),
                    progress_hook=self.tasks.progress_hook(task_id),
                    log=lambda message: self.tasks.append_log(task_id, message),
                )
            except Exception as exc:
                raise RuntimeError(friendly_download_error(exc)) from exc
            final_file = newest_media_file(download_root, since=started_at)
            if final_file:
                self.tasks.update(task_id, filename=str(final_file))

        task = self.tasks.start(worker)
        self.selected_task_id = task.id
        self.task_status.configure(text=self.text("downloading"))
        self.log_text.delete("1.0", tk.END)
        self.refresh_task_views()

    def process_queue(self) -> None:
        while True:
            try:
                kind, payload = self.queue.get_nowait()
            except queue.Empty:
                break
            if kind == "parsed":
                self.parse_button.configure(state="normal")
                self.render_parsed(payload)
            elif kind == "error":
                self.parse_button.configure(state="normal")
                self.task_status.configure(text=self.text("error"))
                messagebox.showerror(self.text("error"), payload)
        self.root.after(200, self.process_queue)

    def refresh_task_views(self, *, reschedule: bool = False) -> None:
        if self.vars["theme"].get() == "system" and self._theme != system_theme():
            self.apply_theme()
        tasks = self.tasks.list()
        self.task_tree.delete(*self.task_tree.get_children())
        for task in tasks:
            self.task_tree.insert("", tk.END, values=(task["status"], f"{task['progress']}%", task["filename"] or task["id"]))
        if self.selected_task_id:
            state = self.tasks.get(self.selected_task_id)
            if state:
                self.progress.configure(value=state["progress"])
                status_text = f"{state['status']}  {state['progress']}%  {state['speed']}"
                if state["status"] == "error" and state.get("error"):
                    status_text = state["error"]
                self.task_status.configure(text=status_text)
                self.log_text.delete("1.0", tk.END)
                self.log_text.insert("1.0", "\n".join(state["logs"][-60:]))
                if state["status"] == "done" and self.settings.get("autoOpenDownloadsWhenDone") and self._opened_task != self.selected_task_id:
                    self._opened_task = self.selected_task_id
                    self.open_downloads()
        if reschedule:
            self.root.after(1000, lambda: self.refresh_task_views(reschedule=True))

    def save_settings(self, *, show_message: bool = True) -> None:
        payload = {
            "language": self.vars["language"].get(),
            "theme": self.vars["theme"].get(),
            "downloadRoot": self.vars["downloadRoot"].get(),
            "defaultFormat": self.vars["defaultFormat"].get(),
            "filenameTemplate": self.vars["template"].get(),
            "filenameTemplateTokens": self.template_tokens,
            "credentialMode": self.selected_credential_mode(),
            "cookiesFile": self.vars["cookiesFile"].get(),
            "mergeFormat": self.vars["mergeFormat"].get(),
            "retries": self.vars["retries"].get(),
            "enableWebUi": self.vars["enableWebUi"].get(),
            "webUiPort": self.vars["webUiPort"].get(),
            "openWebUiOnStart": self.vars["openWebUiOnStart"].get(),
            "keepRunningInBackground": self.vars["keepRunning"].get(),
            "autoOpenDownloadsWhenDone": self.vars["autoOpenDone"].get(),
        }
        self.settings = save_settings(payload)
        self.load_settings_into_form()
        self.refresh_paths()
        self.apply_theme()
        self.apply_language()
        self.settings_dirty = False
        if show_message:
            messagebox.showinfo(self.text("app"), self.text("saved"))

    def preview_language(self) -> None:
        self.settings = self.settings | {"language": self.vars["language"].get()}
        self.apply_language()

    def choose_download_root(self) -> None:
        chosen = filedialog.askdirectory(initialdir=str(resolve_download_root(self.settings)))
        if chosen:
            self.vars["downloadRoot"].set(chosen)

    def choose_cookies_file(self) -> None:
        chosen = filedialog.askopenfilename(
            title=self.text("chooseCookies"),
            filetypes=[("cookies.txt", "*.txt"), ("All files", "*.*")],
        )
        if chosen:
            self.vars["cookiesFile"].set(chosen)
            self.set_credential_mode("cookiesFile")

    def show_cookie_guide(self) -> None:
        messagebox.showinfo(self.text("cookieGuideTitle"), self.text("cookieGuideText"))

    def show_chrome_helper_guide(self) -> None:
        messagebox.showinfo(self.text("chromeHelperGuide"), self.text("chromeHelperGuideText"))

    def open_chrome_helper_folder(self) -> None:
        folder = chrome_extension_root()
        if folder.exists():
            os.startfile(folder)  # type: ignore[attr-defined]
        else:
            messagebox.showerror(self.text("error"), str(folder))

    def export_browser_cookies(self, browser: str) -> None:
        target = default_cookies_file(browser)
        try:
            self.service.export_browser_cookies(target, browser=browser)
        except Exception as exc:
            messagebox.showerror(self.text("error"), friendly_download_error(exc))
            return
        self.vars["cookiesFile"].set(str(target))
        self.set_credential_mode("cookiesFile")
        messagebox.showinfo(self.text("app"), f"{self.text('exportCookieDone')}\n{target}")

    def start_webui(self, *, open_browser: bool) -> None:
        try:
            url = self.webui.start(int(self.vars["webUiPort"].get()))
            if open_browser:
                webbrowser.open(url)
            self.update_webui_status()
        except Exception as exc:
            messagebox.showerror(self.text("error"), str(exc))

    def stop_webui(self) -> None:
        self.webui.stop()
        self.update_webui_status()

    def open_webui(self) -> None:
        if not self.webui.is_running():
            self.start_webui(open_browser=False)
        if self.webui.url:
            webbrowser.open(self.webui.url)

    def update_webui_status(self) -> None:
        running = self.webui.is_running()
        self.stop_webui_button.configure(state="normal" if running else "disabled")
        self.start_webui_button.configure(state="disabled" if running else "normal")
        if running:
            self.webui_status.configure(text=f"{self.text('webUiRunning')}: {self.webui.url}")
        else:
            self.webui_status.configure(text=self.text("webUiStopped"))

    def open_downloads(self) -> None:
        path = resolve_download_root(load_settings())
        path.mkdir(parents=True, exist_ok=True)
        os.startfile(path)  # type: ignore[attr-defined]

    def load_doc(self, name: str) -> None:
        path = app_paths().docs_root / name
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            text = str(exc)
        self.help_text.delete("1.0", tk.END)
        self.help_text.insert("1.0", text)

    def on_close(self) -> None:
        if self.force_exit:
            self.root.destroy()
            return
        if getattr(self, "current_view", "") == "settings" and not self.confirm_leave_settings():
            return
        if self.vars["keepRunning"].get():
            self.root.iconify()
        else:
            self.exit_app(confirm_settings=False)

    def exit_app(self, *, confirm_settings: bool = True) -> None:
        if confirm_settings and getattr(self, "current_view", "") == "settings" and not self.confirm_leave_settings():
            return
        self.force_exit = True
        self.webui.stop()
        self.root.destroy()


def main() -> None:
    enable_dpi_awareness()
    root = tk.Tk()
    DesktopApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
