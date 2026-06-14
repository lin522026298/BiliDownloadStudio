from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


DEFAULT_TEMPLATE = "%(uploader)s - %(title)s [%(id)s].%(ext)s"
BILIBILI_HEADERS = {
    "Origin": "https://www.bilibili.com",
    "Referer": "https://www.bilibili.com",
}
TEMPLATE_TOKEN_FIELDS = {
    "uploader": "%(uploader)s",
    "title": "%(title)s",
    "id": "%(id)s",
    "playlist_index": "%(playlist_index)s",
    "upload_date": "%(upload_date)s",
    "ext": "%(ext)s",
}
BROWSER_CREDENTIAL_MODES = {"chrome", "edge", "firefox"}
ALLOWED_COOKIE_DOMAINS = ("bilibili.com",)
TEMPLATE_FIELD_RE = re.compile(r"%\(([^)]+)\)s")
WINDOWS_UNSAFE_CHARS_RE = re.compile(r'[<>:"\\|?*\x00-\x1f]')


@dataclass(frozen=True)
class DirectDownloadPaths:
    final_path: Path
    intermediate_dir: Path
    video_path: Path
    audio_path: Path
    merged_path: Path


def human_size(size: int | float | None) -> str:
    if not size:
        return ""
    value = float(size)
    for unit in ("B", "KiB", "MiB", "GiB"):
        if value < 1024 or unit == "GiB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return ""


def _format_sort_key(fmt: dict[str, Any]) -> tuple[int, float, float]:
    return (
        int(fmt.get("height") or 0),
        float(fmt.get("fps") or 0),
        float(fmt.get("tbr") or 0),
    )


def _format_label(fmt: dict[str, Any]) -> str:
    note = fmt.get("format_note") or fmt.get("resolution") or ""
    height = fmt.get("height")
    fps = fmt.get("fps")
    ext = fmt.get("ext")
    bitrate = fmt.get("tbr")
    size = fmt.get("filesize") or fmt.get("filesize_approx")

    parts = []
    if note:
        parts.append(str(note))
    elif height:
        parts.append(f"{height}p")
    else:
        parts.append(str(fmt.get("format_id", "unknown")))
    if fps:
        parts.append(f"{fps:g}fps")
    if bitrate:
        parts.append(f"{bitrate:g}kbps")
    if ext:
        parts.append(str(ext))
    readable_size = human_size(size)
    if readable_size:
        parts.append(readable_size)
    return " / ".join(parts)


def list_video_formats(info: dict[str, Any]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    formats = []
    for fmt in info.get("formats") or []:
        format_id = fmt.get("format_id")
        if not format_id or fmt.get("vcodec") == "none" or format_id in seen:
            continue
        seen.add(str(format_id))
        formats.append(
            {
                "id": str(format_id),
                "label": _format_label(fmt),
                "height": fmt.get("height"),
                "fps": fmt.get("fps"),
                "ext": fmt.get("ext"),
            }
        )

    formats.sort(
        key=lambda item: (
            int(item.get("height") or 0),
            float(item.get("fps") or 0),
        ),
        reverse=True,
    )
    return [{"id": "best", "label": "Best available", "height": None, "fps": None, "ext": None}] + formats


def extract_entries(info: dict[str, Any]) -> list[dict[str, Any]]:
    entries = info.get("entries")
    if entries:
        result = []
        for index, entry in enumerate(entries, start=1):
            if not entry:
                continue
            result.append(
                {
                    "index": index,
                    "title": entry.get("title") or f"Part {index}",
                    "id": entry.get("id") or "",
                }
            )
        return result

    return [
        {
            "index": 1,
            "title": info.get("title") or "Video",
            "id": info.get("id") or "",
        }
    ]


def first_entry_with_formats(info: dict[str, Any]) -> dict[str, Any]:
    if info.get("formats"):
        return info
    for entry in info.get("entries") or []:
        if entry and entry.get("formats"):
            return entry
    return info


def safe_output_template(download_root: Path, template: str | None) -> str:
    root = download_root.resolve()
    raw_template = template or DEFAULT_TEMPLATE
    pieces = []
    for piece in raw_template.replace("\\", "/").split("/"):
        if piece in ("", ".", ".."):
            continue
        pieces.append(piece)
    if not pieces:
        pieces = [DEFAULT_TEMPLATE]
    return str(root.joinpath(*pieces))


def sanitize_path_part(value: object) -> str:
    text = str(value or "").replace("/", "_")
    text = WINDOWS_UNSAFE_CHARS_RE.sub("_", text)
    text = re.sub(r"\s+", " ", text).strip(" .")
    return text or "_"


def render_direct_output_path(download_root: Path, template: str | None, metadata: dict[str, Any]) -> Path:
    root = download_root.resolve()
    values = dict(metadata)
    values.setdefault("title", "Video")
    values.setdefault("id", "")
    values.setdefault("uploader", "")
    values.setdefault("ext", "mp4")

    raw_template = template or DEFAULT_TEMPLATE
    pieces: list[str] = []
    for piece in raw_template.replace("\\", "/").split("/"):
        if piece in ("", ".", ".."):
            continue

        def replace_field(match: re.Match[str]) -> str:
            return str(values.get(match.group(1)) or "")

        rendered = TEMPLATE_FIELD_RE.sub(replace_field, piece)
        safe_piece = sanitize_path_part(rendered)
        if safe_piece:
            pieces.append(safe_piece)

    if not pieces:
        pieces = [sanitize_path_part(f"{values['title']} [{values['id']}].{values['ext']}")]

    ext = sanitize_path_part(values.get("ext") or "mp4").lstrip(".") or "mp4"
    if "%(ext)s" not in raw_template and not pieces[-1].lower().endswith(f".{ext.lower()}"):
        pieces[-1] = f"{pieces[-1]}.{ext}"

    candidate = root.joinpath(*pieces).resolve()
    if root != candidate and root not in candidate.parents:
        candidate = root / sanitize_path_part(candidate.name)
    return candidate


def unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    stem = path.stem
    suffix = path.suffix
    parent = path.parent
    counter = 1
    while True:
        candidate = parent / f"{stem} ({counter}){suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def build_direct_download_paths(
    download_root: Path,
    template: str | None,
    metadata: dict[str, Any],
    *,
    task_id: str,
) -> DirectDownloadPaths:
    final_path = unique_path(render_direct_output_path(download_root, template, metadata))
    intermediate_dir = download_root.resolve() / ".bili-download-studio-tmp" / sanitize_path_part(task_id)
    return DirectDownloadPaths(
        final_path=final_path,
        intermediate_dir=intermediate_dir,
        video_path=intermediate_dir / "video.m4s",
        audio_path=intermediate_dir / "audio.m4s",
        merged_path=intermediate_dir / final_path.name,
    )


def build_template_from_tokens(tokens: list[str] | tuple[str, ...]) -> str:
    clean_tokens = []
    for token in tokens:
        if token in TEMPLATE_TOKEN_FIELDS and token not in clean_tokens:
            clean_tokens.append(token)
    if "ext" not in clean_tokens:
        clean_tokens.append("ext")

    file_tokens = [token for token in clean_tokens if token != "ext"]
    folder_parts = []
    if len(file_tokens) > 1 and file_tokens[0] == "uploader":
        folder_parts.append(TEMPLATE_TOKEN_FIELDS["uploader"])
        file_tokens = file_tokens[1:]

    name_parts = []
    for token in file_tokens:
        if token == "id":
            name_parts.append(f"[{TEMPLATE_TOKEN_FIELDS[token]}]")
        elif token == "upload_date":
            name_parts.append(f"[{TEMPLATE_TOKEN_FIELDS[token]}]")
        elif token == "playlist_index":
            name_parts.append(f"P{TEMPLATE_TOKEN_FIELDS[token]}")
        else:
            name_parts.append(TEMPLATE_TOKEN_FIELDS[token])

    filename = " ".join(name_parts).strip() or TEMPLATE_TOKEN_FIELDS["title"]
    return "/".join(folder_parts + [f"{filename}.{TEMPLATE_TOKEN_FIELDS['ext']}"])


def apply_credential_options(
    options: dict[str, Any],
    *,
    use_browser_cookies: bool = False,
    credential_mode: str | None = None,
    cookies_file: str | None = None,
) -> dict[str, Any]:
    mode = credential_mode or ("chrome" if use_browser_cookies else "none")
    if mode == "cookiesFile" and cookies_file:
        options["cookiefile"] = str(cookies_file)
    elif mode in BROWSER_CREDENTIAL_MODES:
        options["cookiesfrombrowser"] = (mode,)
    elif use_browser_cookies:
        options["cookiesfrombrowser"] = ("chrome",)
    return options


def build_cookie_export_options(*, browser: str, output_path: Path) -> dict[str, Any]:
    return {
        "cookiesfrombrowser": (browser,),
        "cookiefile": str(output_path),
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
    }


def _clean_cookie_field(value: object) -> str:
    return str(value or "").replace("\t", " ").replace("\r", "").replace("\n", "")


def write_netscape_cookie_file(cookies: list[dict[str, Any]], output_path: Path) -> int:
    lines = ["# Netscape HTTP Cookie File", "# Generated by Bili Download Studio Chrome helper"]
    count = 0
    for cookie in cookies:
        domain = _clean_cookie_field(cookie.get("domain")).lower()
        normalized_domain = domain.lstrip(".")
        if not any(normalized_domain == allowed or normalized_domain.endswith(f".{allowed}") for allowed in ALLOWED_COOKIE_DOMAINS):
            continue
        name = _clean_cookie_field(cookie.get("name"))
        if not name:
            continue
        value = _clean_cookie_field(cookie.get("value"))
        path = _clean_cookie_field(cookie.get("path")) or "/"
        include_subdomains = "TRUE" if domain.startswith(".") else "FALSE"
        secure = "TRUE" if cookie.get("secure") else "FALSE"
        try:
            expires = int(float(cookie.get("expirationDate") or 0))
        except (TypeError, ValueError):
            expires = 0
        lines.append(f"{domain}\t{include_subdomains}\t{path}\t{secure}\t{expires}\t{name}\t{value}")
        count += 1

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return count


def friendly_download_error(error: object) -> str:
    message = str(error)
    if "Could not copy Chrome cookie database" in message:
        return (
            "无法读取 Chrome Cookie 数据库。通常是 Chrome 正在运行、Cookie 数据库被锁定，"
            "或当前用户无权复制该文件。请先关闭 Chrome 后重试；如果仍然失败，"
            "在设置里改用 cookies.txt 文件登录凭据。\n\n"
            f"原始错误: {message}"
        )
    if "Failed to decrypt with DPAPI" in message:
        return (
            "Chrome Cookie 已复制到临时位置，但 Windows/Chrome 的 DPAPI 或 App-Bound 加密无法被当前程序解开。"
            "这通常不是浏览器没关干净，而是新版 Chrome 的安全保护：外部程序即使用同一 Windows 用户运行，也可能无法读取主 Chrome 登录态。\n\n"
            "可行做法：\n"
            "1. 在设置里改用 Firefox 登录状态，然后在 Firefox 登录 B 站后重新解析；\n"
            "2. 或用可信浏览器扩展手动导出 Netscape 格式 cookies.txt，再在设置里选择该文件；\n"
            "3. Edge 有时可用，但 Chromium 系浏览器也可能遇到类似加密限制。\n\n"
            f"原始错误: {message}"
        )
    return message


def build_download_options(
    *,
    download_root: Path,
    format_id: str,
    template: str,
    entry_index: int | None,
    use_browser_cookies: bool,
    credential_mode: str | None = None,
    cookies_file: str | None = None,
    merge_format: str = "mp4",
    retries: int = 3,
    progress_hook: Callable[[dict[str, Any]], None] | None,
) -> dict[str, Any]:
    selected_format = "bestvideo+bestaudio/best" if format_id == "best" else f"{format_id}+bestaudio/best"
    normalized_merge_format = merge_format if merge_format in {"mp4", "mkv"} else "mp4"
    options: dict[str, Any] = {
        "format": selected_format,
        "outtmpl": safe_output_template(download_root, template),
        "merge_output_format": normalized_merge_format,
        "windowsfilenames": True,
        "ignoreerrors": False,
        "quiet": True,
        "no_warnings": False,
        "retries": max(int(retries), 0),
        "http_headers": BILIBILI_HEADERS.copy(),
    }
    if entry_index:
        options["playlist_items"] = str(entry_index)
    apply_credential_options(
        options,
        use_browser_cookies=use_browser_cookies,
        credential_mode=credential_mode,
        cookies_file=cookies_file,
    )
    if progress_hook:
        options["progress_hooks"] = [progress_hook]
    return options
