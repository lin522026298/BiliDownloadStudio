# Bili Download Studio

自用的 B 站视频下载工具，也整理成了公开可用版本。它提供 Windows 桌面 App、本地 WebUI 和 Chrome 当前页助手扩展，重点解决已登录页面清晰度读取、文件命名、音视频合并和临时文件清理。

请只下载你有权保存的内容，并遵守 B 站规则和版权要求。

## 功能

- 桌面 App：粘贴 B 站链接解析、选择清晰度、查看任务、调整下载目录和命名模板。
- Chrome 助手：在已登录 B 站视频页读取当前播放清单，支持完整视频、仅音频、仅视频。
- WebUI：本机浏览器控制台，默认 `http://127.0.0.1:8765`。
- 文件名模板：支持 `%(title)s`、`%(uploader)s`、`%(id)s`、`%(upload_date)s`、`%(playlist_index)s`、`%(ext)s`。
- 临时目录：下载先写入 `.bili-download-studio-tmp/<taskId>/`，成功后移动成品并清理中间文件。
- Windows 高 DPI：打包时嵌入 PerMonitorV2 manifest。

## 最快安装

1. 到 GitHub Releases 下载 `BiliDownloadStudio.zip`。
2. 解压到任意目录，例如 `D:\tools\BiliDownloadStudio`。
3. 双击 `BiliDownloadStudio.exe`。
4. 如果 Windows SmartScreen 或杀毒软件提示，请确认来源是本仓库的 release；这是 Python 打包程序常见情况。

便携包里会包含：

```text
BiliDownloadStudio.exe
chrome-extension\
docs\
docs-source\
README_START_HERE.txt
data\              # 首次运行后生成，本地设置和下载文件
```

## Chrome 助手安装

Chrome 登录态不建议让本地程序直接读取。推荐使用助手扩展从当前已登录视频页创建下载任务：

1. 保持 Bili Download Studio 正在运行。
2. 在 App 设置页点击 `打开 Chrome 助手文件夹`。
3. Chrome 打开 `chrome://extensions`。
4. 开启右上角 `开发者模式`。
5. 点击 `加载已解压的扩展程序`，选择 `chrome-extension` 文件夹。
6. 在 Chrome 登录 B 站并打开目标视频页。
7. 点击扩展图标，先点 `读取当前页清晰度`。
8. 选择 `完整视频`、`仅音频` 或 `仅视频`，再点击 `下载当前页到本机应用`。

## 源码运行

需要 Python 3.11+、FFmpeg 和 FFprobe。Windows 上可以先安装 FFmpeg，并确保 `ffmpeg.exe`、`ffprobe.exe` 在 `PATH` 中。

```powershell
git clone https://github.com/lin522026298/BiliDownloadStudio.git
cd BiliDownloadStudio
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m bili_web_downloader.launcher
```

只启动 WebUI：

```powershell
.\.venv\Scripts\python.exe -m bili_web_downloader.server --host 127.0.0.1 --port 8765 --open-browser
```

## 打包

```powershell
powershell -ExecutionPolicy Bypass -File .\Build-Windows.ps1
```

脚本会安装依赖、运行 PyInstaller、拷贝 `static`、`docs`、`chrome_extension`、FFmpeg/FFprobe，并在本机生成：

```text
D:\tools\BiliDownloadStudio\
D:\tools\BiliDownloadStudio.zip
```

如果你不想输出到 `D:\tools`，可以改 `Build-Windows.ps1` 里的 `$targetRoot`。

## 文档

- 用户帮助：[docs/USER_GUIDE.md](docs/USER_GUIDE.md)
- 技术交接：[docs/TECHNICAL_HANDOFF.md](docs/TECHNICAL_HANDOFF.md)

## 开发验证

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m compileall bili_web_downloader
node --check static\app.js
node --check chrome_extension\popup.js
```

## 不要提交的内容

不要把 `data`、`downloads`、`cookies.txt`、浏览器 Cookie、账号凭据、下载成品、`.venv`、`build`、`dist` 提交到公开仓库。
