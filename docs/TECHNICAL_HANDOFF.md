# Bili Download Studio 技术交接文档

## 产品目标
这是一个本地 Windows B 站下载应用。主入口是 Tk/ttk 桌面 GUI；WebUI 是可选本地服务；Chrome 助手扩展用于已登录 Chrome 视频页的高清下载。打包目标是 `D:\tools\BiliDownloadStudio` 和 `D:\tools\BiliDownloadStudio.zip`。

## 目录结构
- `bili_web_downloader/core.py`：B 站请求头、格式列表、凭据参数、文件名模板、当前页直连下载路径和友好错误。
- `bili_web_downloader/service.py`：`yt-dlp` 解析/下载、Chrome 当前页直连下载、FFmpeg 合并。
- `bili_web_downloader/server.py`：HTTP API、静态资源、任务创建。
- `bili_web_downloader/desktop.py`：Windows 桌面 GUI、WebUI 启停、设置页、帮助页。
- `bili_web_downloader/settings.py`：默认设置、用户数据路径、源码/打包路径解析。
- `bili_web_downloader/tasks.py`：后台任务状态。
- `chrome_extension/`：Manifest V3 Chrome 助手。
- `static/`：WebUI。
- `docs/`：用户帮助和交接文档。
- `tests/`：行为测试。
- `app.manifest`：Windows DPI 感知 manifest，打包时嵌入 exe。
- `Build-Windows.ps1`：构建并复制到 `D:\tools`。

## 源码运行
```powershell
cd "C:\Users\lin52\Documents\Bilibili Download"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m bili_web_downloader.launcher
```

只跑 WebUI：

```powershell
.\.venv\Scripts\python.exe -m bili_web_downloader.server --host 127.0.0.1 --port 8765 --open-browser
```

## 推荐用户路径
Chrome 主力用户不要走 `yt-dlp cookiesfrombrowser=chrome` 的普通 UI 路径。新版 Chrome 在 Windows 上可能触发 DPAPI/App-Bound 解密失败。

推荐路径是 Chrome 助手当前页下载：
1. 本地 App 运行。
2. 用户在 Chrome 已登录 B 站视频页点击扩展。
3. 扩展读取 `window.__playinfo__` 和 `window.__INITIAL_STATE__`。
4. 用户选择 `完整视频`、`仅音频` 或 `仅视频`，再选择清晰度。
5. 扩展 POST 到 `/api/page-download`。
6. 本地服务下载、合并、命名、清理临时文件。

普通链接解析仍由桌面 App/WebUI 调 `/api/info` 和 `/api/download`，可用 `none`、`firefox`、`cookiesFile`。`chrome`、`edge` 仍在后端保留为兼容能力，但普通 UI 不再展示。

## API
- `GET /api/health`：版本、设置、路径和语言列表。
- `GET /api/settings`：读取设置。
- `POST /api/settings`：保存设置。
- `POST /api/info`：用 `yt-dlp` 解析链接。支持 `credentialMode`、`cookiesFile`。
- `POST /api/download`：用 `yt-dlp` 创建普通下载任务。
- `POST /api/page-download`：Chrome 助手提交当前页播放清单，创建直连下载任务。
- `POST /api/export-cookies`：从指定浏览器导出 cookies.txt。UI 目前只暴露 Firefox。
- `POST /api/import-cookies`：Chrome 助手发送 B 站 Cookie，保存到本机 cookies.txt。
- `GET /api/tasks` / `GET /api/tasks/{taskId}`：查看任务。
- `POST /api/open-downloads`：打开下载目录。
- `POST /api/open-chrome-helper`：打开 Chrome 助手文件夹。
- `POST /api/shutdown`：关闭本地服务。

## Chrome 当前页下载链路
扩展核心函数在 `chrome_extension/popup.js`：
- `extractBiliPagePlan()`：注入到当前 tab，读取播放清单和元数据。
- UP 主读取顺序包含 `videoData.owner.name`、`videoData.owner.uname`、`videoData.author`、`initial.upData.name`、`staff[0].name`、作者 meta 和 UP 主链接文本。
- `renderPageFormats()`：把视频轨按清晰度/帧率/码率渲染到 popup。
- `downloadCurrentPage()`：根据 `mode=full|audio|video` 发送对应音视频轨。

服务端：
- `server._handle_page_download()` 按模式校验 payload。`full` 需要 video+audio，`audio` 只需要 audio，`video` 只需要 video。
- `service.download_direct_media()` 负责实际下载。
- `core.build_direct_download_paths()` 生成最终路径和临时路径。

临时文件：
- 固定在下载目录 `.bili-download-studio-tmp/<taskId>/`。
- 完整视频下载 `video.m4s` 和 `audio.m4s`，FFmpeg `-c copy` 合并到中间文件，再移动到最终文件。
- 仅音频输出 `m4a`，仅视频输出 `mp4`。
- `finally` 会清理该任务临时目录，避免残留分片。

## 命名模板
普通 `yt-dlp` 下载直接使用 `outtmpl`。

Chrome 当前页直连下载不经过 `yt-dlp` 模板渲染，因此 `core.render_direct_output_path()` 手动支持常用字段：
- `%(title)s`
- `%(uploader)s`
- `%(id)s`
- `%(upload_date)s`
- `%(ext)s`
- `%(playlist_index)s`

`core.unique_path()` 负责重名追加 `(1)`、`(2)`。路径会被限制在下载目录内，Windows 非法字符会替换。

## 桌面 GUI 行为
- `ToggleRow` 自绘布尔控件，选中显示对号，避免 ttk 在部分主题下显示叉号。
- 设置页离开前会检查 `settings_dirty`，通过 `askyesnocancel` 询问保存、丢弃或取消。
- `enableWebUi` 文案为“启动应用时自动启用 WebUI”，只影响下次启动。
- `立即启动 WebUI`、`立即停止 WebUI`、`打开 WebUI` 只影响当前运行状态。
- `keepRunningInBackground=true` 时关闭窗口会最小化；设置页 `退出程序` 才真正退出。
- 主题色与 WebUI 对齐：背景、面板、主按钮、导航选中态、列表和文本框都在 `apply_theme()` 中配置。
- `enable_dpi_awareness()` 在创建 Tk root 前运行；打包还会嵌入 `app.manifest` 的 PerMonitorV2 DPI 设置。

## WebUI 行为
WebUI 使用 `static/index.html`、`static/app.js`、`static/styles.css`。普通 UI 只展示 `none`、`firefox`、`cookiesFile` 三种凭据。Chrome 用户入口是设置页的 `打开 Chrome 助手文件夹`。

## 设置与数据位置
源码运行默认用户数据在项目根；打包运行默认在 exe 同级 `data`。可用环境变量 `BILI_DOWNLOAD_STUDIO_HOME` 覆盖。

关键文件：
- 设置：`data/settings.json`
- 下载：`data/downloads`
- Cookie：`data/cookies/*.txt`
- Chrome 扩展：打包后为 `chrome-extension`

## 打包
```powershell
powershell -ExecutionPolicy Bypass -File .\Build-Windows.ps1
```

脚本会：
- 安装 `requirements.txt` 和 `requirements-build.txt`。
- 查找系统 `ffmpeg.exe`、`ffprobe.exe`。
- PyInstaller onedir 打包，加入 `static`、`docs`、FFmpeg/FFprobe 和 `app.manifest`。
- 复制产物到 `D:\tools\BiliDownloadStudio`。
- 复制源码版 `docs` 到 `docs-source`，复制扩展到 `chrome-extension`。
- 保留已有 `data` 目录。
- 生成 `D:\tools\BiliDownloadStudio.zip`。

## 验证清单
开发完成前至少跑：

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m compileall bili_web_downloader
node --check static\app.js
node --check chrome_extension\popup.js
powershell -ExecutionPolicy Bypass -File .\Build-Windows.ps1
```

功能验证：
- 桌面 App 四个页面可打开，设置页未保存切走会弹窗。
- 选中态显示对号，不显示叉号。
- 普通 UI 不再展示 Chrome 登录态。
- WebUI 能访问 `/api/health`。
- Chrome 助手能读取当前页清晰度。
- Chrome 助手可分别创建完整视频、仅音频、仅视频任务。
- `%(title)s %(uploader)s [%(id)s].%(ext)s` 在当前页下载中能渲染标题、UP 主和 BV 号。
- 完整视频合并后中间 `.m4s` 文件被清理。
- 打包 exe 在高 DPI 屏幕不明显发糊。

## 维护建议
- B 站解析异常时优先升级 `yt-dlp`。
- 412 或请求被拒时检查 `BILIBILI_HEADERS`。
- Chrome 登录态问题优先改扩展当前页链路，不要把失败的本地 Chrome Cookie 解密流程重新暴露到普通 UI。
- 扩展字段读取失效时优先更新 `extractBiliPagePlan()` 的元数据读取策略。
