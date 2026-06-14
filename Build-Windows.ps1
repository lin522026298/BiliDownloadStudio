$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $root ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    python -m venv (Join-Path $root ".venv")
}

& $python -m pip install -r (Join-Path $root "requirements.txt")
& $python -m pip install -r (Join-Path $root "requirements-build.txt")

$ffmpeg = (Get-Command ffmpeg.exe -ErrorAction Stop).Source
$ffprobe = (Get-Command ffprobe.exe -ErrorAction Stop).Source
$dist = Join-Path $root "dist"
$build = Join-Path $root "build"

& $python -m PyInstaller `
    --noconfirm `
    --clean `
    --onedir `
    --windowed `
    --manifest (Join-Path $root "app.manifest") `
    --name BiliDownloadStudio `
    --collect-submodules yt_dlp `
    --add-data "static;static" `
    --add-data "docs;docs" `
    --add-binary "$ffmpeg;bin" `
    --add-binary "$ffprobe;bin" `
    --distpath $dist `
    --workpath $build `
    --specpath $root `
    "bili_web_downloader\launcher.py"

$targetRoot = "D:\tools"
$target = Join-Path $targetRoot "BiliDownloadStudio"
New-Item -ItemType Directory -Path $targetRoot -Force | Out-Null

$dataBackup = $null
if (Test-Path $target) {
    $existingData = Join-Path $target "data"
    if (Test-Path $existingData) {
        $dataBackup = Join-Path $env:TEMP ("BiliDownloadStudio-data-" + [guid]::NewGuid().ToString("N"))
        Move-Item -LiteralPath $existingData -Destination $dataBackup
    }
    Remove-Item -LiteralPath $target -Recurse -Force
}

Copy-Item -Path (Join-Path $dist "BiliDownloadStudio") -Destination $target -Recurse
Copy-Item -Path (Join-Path $root "docs") -Destination (Join-Path $target "docs-source") -Recurse
Copy-Item -Path (Join-Path $root "chrome_extension") -Destination (Join-Path $target "chrome-extension") -Recurse
if ($dataBackup -and (Test-Path $dataBackup)) {
    Move-Item -LiteralPath $dataBackup -Destination (Join-Path $target "data")
}

$readme = @"
Bili Download Studio
====================

启动:
  双击 BiliDownloadStudio.exe 打开 Windows 桌面窗口

WebUI:
  在桌面窗口的 设置 > WebUI 与后台运行 中启用或关闭
  默认地址 http://127.0.0.1:8765

默认数据:
  data\settings.json
  data\downloads

文档:
  应用内 Help 页面
  docs-source\USER_GUIDE.md
  docs-source\TECHNICAL_HANDOFF.md

Chrome 登录助手:
  chrome-extension\
  在 Chrome 打开 chrome://extensions，开启开发者模式，加载此文件夹
  推荐在已登录的视频页点击扩展: 读取当前页清晰度 -> 选择清晰度 -> 下载当前页到本机应用
  发送 B 站 Cookie 是备用方案

如果 WebUI 的 8765 端口被占用，程序会自动尝试后续端口。
"@

Set-Content -Path (Join-Path $target "README_START_HERE.txt") -Value $readme -Encoding UTF8

$zip = Join-Path $targetRoot "BiliDownloadStudio.zip"
if (Test-Path $zip) {
    Remove-Item -LiteralPath $zip -Force
}
$zipStage = Join-Path $env:TEMP ("BiliDownloadStudio-zip-" + [guid]::NewGuid().ToString("N"))
Copy-Item -Path $target -Destination $zipStage -Recurse
$zipStageApp = Join-Path $zipStage "BiliDownloadStudio"
Remove-Item -LiteralPath (Join-Path $zipStageApp "data") -Recurse -Force -ErrorAction SilentlyContinue
Compress-Archive -Path $zipStageApp -DestinationPath $zip
Remove-Item -LiteralPath $zipStage -Recurse -Force -ErrorAction SilentlyContinue

Write-Host "Packaged to $target"
Write-Host "Zip created at $zip"
