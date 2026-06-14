from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable
from urllib.request import Request, urlopen

from yt_dlp import YoutubeDL

from .core import BILIBILI_HEADERS, apply_credential_options, build_cookie_export_options, build_direct_download_paths, build_download_options


class ListLogger:
    def __init__(self, sink: Callable[[str], None]):
        self._sink = sink

    def debug(self, message: str) -> None:
        if message and not message.startswith("[debug]"):
            self._sink(message)

    def warning(self, message: str) -> None:
        self._sink(f"WARNING: {message}")

    def error(self, message: str) -> None:
        self._sink(f"ERROR: {message}")


class YtDlpService:
    def export_browser_cookies(self, output_path: Path, *, browser: str = "chrome") -> None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        options = build_cookie_export_options(browser=browser, output_path=output_path)
        with YoutubeDL(options) as ydl:
            _ = ydl.cookiejar
            ydl.save_cookies()

    def extract_info(
        self,
        url: str,
        *,
        use_browser_cookies: bool = False,
        credential_mode: str | None = None,
        cookies_file: str | None = None,
    ) -> dict[str, Any]:
        options: dict[str, Any] = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "http_headers": BILIBILI_HEADERS.copy(),
        }
        apply_credential_options(
            options,
            use_browser_cookies=use_browser_cookies,
            credential_mode=credential_mode,
            cookies_file=cookies_file,
        )
        with YoutubeDL(options) as ydl:
            return ydl.extract_info(url, download=False)

    def download(
        self,
        *,
        url: str,
        download_root: Path,
        format_id: str,
        template: str,
        entry_index: int | None,
        use_browser_cookies: bool,
        credential_mode: str | None = None,
        cookies_file: str | None = None,
        merge_format: str = "mp4",
        retries: int = 3,
        progress_hook: Callable[[dict[str, Any]], None],
        log: Callable[[str], None],
    ) -> None:
        options = build_download_options(
            download_root=download_root,
            format_id=format_id,
            template=template,
            entry_index=entry_index,
            use_browser_cookies=use_browser_cookies,
            credential_mode=credential_mode,
            cookies_file=cookies_file,
            merge_format=merge_format,
            retries=retries,
            progress_hook=progress_hook,
        )
        options["logger"] = ListLogger(log)
        with YoutubeDL(options) as ydl:
            ydl.download([url])

    def download_direct_media(
        self,
        *,
        payload: dict[str, Any],
        download_root: Path,
        template: str,
        merge_format: str,
        task_id: str,
        progress_hook: Callable[[dict[str, Any]], None] | None,
        log: Callable[[str], None],
    ) -> Path:
        mode = str(payload.get("mode") or "full")
        if mode not in {"full", "audio", "video"}:
            mode = "full"
        selected = payload.get("selected") or {}
        video = selected.get("video") or {}
        audio = selected.get("audio") or {}
        video_urls = _direct_media_urls(video)
        audio_urls = _direct_media_urls(audio)
        if mode == "full" and (not video_urls or not audio_urls):
            raise ValueError("Missing video or audio URL from Chrome page payload")
        if mode == "audio" and not audio_urls:
            raise ValueError("Missing audio URL from Chrome page payload")
        if mode == "video" and not video_urls:
            raise ValueError("Missing video URL from Chrome page payload")

        normalized_merge_format = merge_format if merge_format in {"mp4", "mkv"} else "mp4"
        metadata = dict(payload.get("metadata") or {})
        metadata.setdefault("title", payload.get("title") or "Video")
        metadata.setdefault("id", payload.get("id") or metadata.get("bvid") or "")
        if mode == "audio":
            metadata["ext"] = "m4a"
        elif mode == "video":
            metadata["ext"] = "mp4"
        else:
            metadata["ext"] = normalized_merge_format

        paths = build_direct_download_paths(download_root, template, metadata, task_id=task_id)
        headers = BILIBILI_HEADERS.copy()
        if payload.get("referer"):
            headers["Referer"] = str(payload["referer"])
        headers.setdefault(
            "User-Agent",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome Safari/537.36",
        )
        download_root.mkdir(parents=True, exist_ok=True)
        paths.intermediate_dir.mkdir(parents=True, exist_ok=True)

        try:
            if mode in {"full", "video"}:
                log(f"Downloading video stream to intermediate folder: {paths.video_path}")
                self._download_direct_file(
                    video_urls,
                    paths.video_path,
                    headers=headers,
                    progress_hook=progress_hook,
                    progress_base=0,
                    progress_span=60 if mode == "full" else 95,
                )
            if mode in {"full", "audio"}:
                log(f"Downloading audio stream to intermediate folder: {paths.audio_path}")
                self._download_direct_file(
                    audio_urls,
                    paths.audio_path,
                    headers=headers,
                    progress_hook=progress_hook,
                    progress_base=60 if mode == "full" else 0,
                    progress_span=30 if mode == "full" else 95,
                )

            paths.final_path.parent.mkdir(parents=True, exist_ok=True)
            if mode == "full":
                if progress_hook:
                    progress_hook({"status": "downloading", "downloaded_bytes": 95, "total_bytes": 100, "filename": str(paths.merged_path)})
                self._merge_direct_media(paths.video_path, paths.audio_path, paths.merged_path, merge_format=normalized_merge_format, log=log)
                shutil.move(str(paths.merged_path), str(paths.final_path))
            elif mode == "audio":
                shutil.move(str(paths.audio_path), str(paths.final_path))
            else:
                shutil.move(str(paths.video_path), str(paths.final_path))
            if progress_hook:
                progress_hook({"status": "finished", "filename": str(paths.final_path)})
            log(f"Saved final file: {paths.final_path}")
            return paths.final_path
        finally:
            shutil.rmtree(paths.intermediate_dir, ignore_errors=True)
            tmp_root = paths.intermediate_dir.parent
            try:
                tmp_root.rmdir()
            except OSError:
                pass

    def _download_direct_file(
        self,
        urls: list[str],
        target: Path,
        *,
        headers: dict[str, str],
        progress_hook: Callable[[dict[str, Any]], None] | None,
        progress_base: float,
        progress_span: float,
    ) -> None:
        last_error: Exception | None = None
        for url in urls:
            try:
                request = Request(url, headers=headers)
                with urlopen(request, timeout=30) as response:
                    total = int(response.headers.get("Content-Length") or 0)
                    downloaded = 0
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with target.open("wb") as handle:
                        while True:
                            chunk = response.read(1024 * 1024)
                            if not chunk:
                                break
                            handle.write(chunk)
                            downloaded += len(chunk)
                            if progress_hook:
                                fraction = (downloaded / total) if total else 0
                                scaled = progress_base + min(fraction, 1) * progress_span
                                progress_hook(
                                    {
                                        "status": "downloading",
                                        "downloaded_bytes": scaled,
                                        "total_bytes": 100,
                                        "filename": str(target),
                                    }
                                )
                if target.stat().st_size <= 0:
                    raise OSError(f"Downloaded file is empty: {target}")
                return
            except Exception as exc:
                last_error = exc
                target.unlink(missing_ok=True)
        raise RuntimeError(f"Unable to download media stream: {last_error}") from last_error

    def _merge_direct_media(
        self,
        video_path: Path,
        audio_path: Path,
        output_path: Path,
        *,
        merge_format: str,
        log: Callable[[str], None],
    ) -> None:
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise RuntimeError("FFmpeg was not found. Please keep the bundled bin folder with the app.")
        command = [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(video_path),
            "-i",
            str(audio_path),
            "-c",
            "copy",
        ]
        if merge_format == "mp4":
            command.extend(["-movflags", "+faststart"])
        command.append(str(output_path))
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        if result.returncode != 0:
            message = result.stderr.strip() or result.stdout.strip() or f"ffmpeg exited with {result.returncode}"
            raise RuntimeError(message)
        log(f"Merged streams with FFmpeg: {output_path}")


def _direct_media_urls(item: dict[str, Any]) -> list[str]:
    urls = []
    for value in (item.get("baseUrl"), item.get("base_url")):
        if isinstance(value, str) and value:
            urls.append(value)
    backups = item.get("backupUrl") or item.get("backup_url") or []
    if isinstance(backups, str):
        backups = [backups]
    for value in backups:
        if isinstance(value, str) and value:
            urls.append(value)
    return urls
