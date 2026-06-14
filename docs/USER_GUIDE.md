# Bili Download Studio 用户帮助

## 你会拿到什么
Bili Download Studio 是一个本地 Windows 应用。打包后会放在 `D:\tools\BiliDownloadStudio`，里面有 `BiliDownloadStudio.exe`、帮助文档、Chrome 助手扩展和用户数据目录。

当前版本是免安装的便携版：不用安装向导，双击 `BiliDownloadStudio.exe` 就能打开。要发给别人用时，可以发 `D:\tools\BiliDownloadStudio.zip`，对方解压后运行 exe。

## 第一次启动
1. 双击 `BiliDownloadStudio.exe`。
2. 打开后会看到正常的 Windows 桌面窗口，左侧有 `下载`、`任务`、`设置`、`帮助`。
3. 默认下载目录是程序同级的 `data/downloads`。你可以在 `设置` 里改成自己的文件夹。
4. WebUI 是可选入口。桌面 App 可以独立下载；Chrome 助手和浏览器 WebUI 需要本地 App 正在运行。

## 最推荐：Chrome 已登录页面直接下载
这是给 Chrome 主力用户的路径，也就是你这次验证能跑通的路径。它不让本地程序解密 Chrome Cookie，而是由 Chrome 扩展在当前已登录的视频页读取播放清单，再交给本地 App 下载。

1. 先保持 Bili Download Studio 运行。
2. 进入 `设置`，点击 `打开 Chrome 助手文件夹`。
3. 在 Chrome 地址栏打开 `chrome://extensions`。
4. 打开右上角 `开发者模式`。
5. 点击 `加载已解压的扩展程序`，选择刚打开的 `chrome-extension` 文件夹。
6. 在 Chrome 登录 B 站，打开要下载的视频页。
7. 点击 Chrome 工具栏里的 Bili Download Studio 扩展图标。
8. 点击 `读取当前页清晰度`。
9. 在 `下载内容` 里选择 `完整视频`、`仅音频` 或 `仅视频`。
10. 需要完整视频或仅视频时，再选择清晰度，例如 1080P、1080P60 或 4K。
11. 点击 `下载当前页到本机应用`。
12. 回到桌面 App 或 WebUI 的 `任务` 页面看进度，完成后到下载目录查看文件。

这个路径会使用设置里的 `下载目录` 和 `文件名模板`。如果模板是：

```text
%(title)s %(uploader)s [%(id)s].%(ext)s
```

最终文件名会尽量包含标题、UP 主和 BV 号。UP 主来自 B 站页面数据；如果页面数据缺失，程序会回退为空字符串，但当前扩展已经会从多个位置读取 UP 主名。

## 普通链接下载
如果只是公开视频，或者不需要 Chrome 的登录权益，可以直接在桌面 App 或 WebUI 里操作：

1. 进入 `下载` 页面。
2. 粘贴 B 站视频链接。
3. `登录凭据` 先选 `不使用登录态`。
4. 点击 `解析`。
5. 选择分 P、清晰度、合并格式和文件名模板。
6. 点击 `开始下载`。

如果你想在粘贴链接解析时使用登录权益，建议用 `Firefox 登录状态` 或手动选择 `cookies.txt 文件`。Chrome 登录态已经不再作为普通 UI 入口展示，因为新版 Chrome 在 Windows 上经常会阻止外部程序解密 Cookie。

## 三个界面分别做什么
- 桌面 App：主入口。适合普通下载、设置、查看任务和阅读帮助。
- WebUI：浏览器里的同一个本地控制台。你可以在设置里选择是否启动、是否开机后自动打开浏览器。
- Chrome 助手扩展：只负责 Chrome 已登录视频页的当前页下载，以及备用的 Cookie 发送。它必须配合本地 App 使用。

纯浏览器扩展不能稳定完成同样功能，因为 B 站音视频合并、文件命名、临时目录清理和 FFmpeg 合并都需要本地程序处理。

## 设置怎么用
- `启动应用时自动启用 WebUI`：只影响下次启动。下面的 `立即启动 WebUI`、`立即停止 WebUI`、`打开 WebUI` 只影响当前运行状态。
- `关闭窗口时最小化到后台运行`：点窗口关闭按钮时不退出，下载和 WebUI 会继续运行。要完全退出请点 `退出程序`。
- `下载目录`：成品保存位置。可以用绝对路径，也可以用相对路径。
- `默认清晰度`：`最佳可用` 会默认选最高；`每次手选` 会让你解析后自己选。
- `合并格式`：MP4 兼容性更好，MKV 对部分编码更宽容。
- `登录凭据`：普通链接解析用。Chrome 用户优先走 Chrome 助手；链接解析需要登录时用 Firefox 或 cookies.txt。
- `下载完成后打开下载目录`：任务完成后自动弹出保存文件夹。

切出设置页前如果有未保存修改，App 会询问你保存、丢弃或取消离开。

## 文件名模板
下载页可以直接手写模板；设置页有交互式模板构建器。你可以点击字段、调整顺序，上方会自动生成表达式，也可以再手动改。

常用字段：
- `%(title)s`：视频标题。
- `%(uploader)s`：UP 主。
- `%(id)s`：BV 号或视频 ID。
- `%(upload_date)s`：发布日期。
- `%(ext)s`：最终扩展名。

示例：

```text
%(uploader)s/%(title)s [%(id)s].%(ext)s
```

这会按 UP 主创建子文件夹。如果最终文件已存在，程序会自动追加 `(1)`、`(2)`，不会覆盖旧文件。

## 临时文件会放在哪里
Chrome 当前页下载会先把分片放到下载目录下的隐藏中间目录：

```text
.bili-download-studio-tmp/<任务ID>/
```

完整视频会先下载视频轨和音频轨，再用 FFmpeg 合并。合并成功后，成品会移动到你的目标下载目录；原始分片和中间目录会自动删除。

仅音频和仅视频模式也会先写入中间目录，确认完成后再移动成品，避免下载失败时在目标目录留下半成品。

## 用户数据保存在哪里
打包版默认位置：
- 设置：`D:\tools\BiliDownloadStudio\data\settings.json`
- 下载：`D:\tools\BiliDownloadStudio\data\downloads`
- Cookie 文件：`D:\tools\BiliDownloadStudio\data\cookies`
- Chrome 助手扩展：`D:\tools\BiliDownloadStudio\chrome-extension`

Cookie 文件等同账号凭据，只保存在本机，不要发给别人。失效后重新导出或重新用 Chrome 助手发送即可。

## 常见问题
- 看不到 1080P/4K：先确认 Chrome 里登录后能播放该清晰度，再用 Chrome 助手读取当前页清晰度。
- Chrome 登录态报 DPAPI 或 App-Bound：这是 Chrome 的安全机制。不要反复关浏览器重试，改用 Chrome 助手当前页下载。
- 文件名没有 UP 主：刷新视频页后重新用扩展读取；如果 B 站页面本身没给出 UP 主字段，模板里的 `%(uploader)s` 会为空。
- 下载完成后有残留分片：当前版本会在中间目录合并并自动清理。如果任务失败，请检查下载目录下 `.bili-download-studio-tmp` 是否还有对应任务目录。
- 杀毒软件提示：这是 Python 应用打包成 exe 时可能出现的误报。可以从源码和本文档的打包命令复现。

## 合规提醒
请只下载你有权保存的内容，并遵守平台规则和版权要求。
