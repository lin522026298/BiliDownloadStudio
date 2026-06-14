from pathlib import Path

from bili_web_downloader.core import (
    DEFAULT_TEMPLATE,
    build_cookie_export_options,
    build_template_from_tokens,
    build_direct_download_paths,
    build_download_options,
    extract_entries,
    friendly_download_error,
    list_video_formats,
    render_direct_output_path,
    safe_output_template,
    write_netscape_cookie_file,
)


def test_list_video_formats_keeps_best_and_sorts_by_quality():
    info = {
        "formats": [
            {"format_id": "audio", "acodec": "mp4a", "vcodec": "none", "height": None},
            {
                "format_id": "720p",
                "format_note": "720P",
                "ext": "mp4",
                "vcodec": "avc1",
                "acodec": "none",
                "height": 720,
                "fps": 30,
                "tbr": 1800,
                "filesize": 10_000_000,
            },
            {
                "format_id": "1080p",
                "format_note": "1080P",
                "ext": "mp4",
                "vcodec": "avc1",
                "acodec": "none",
                "height": 1080,
                "fps": 60,
                "tbr": 3200,
                "filesize_approx": 20_000_000,
            },
        ]
    }

    formats = list_video_formats(info)

    assert [item["id"] for item in formats] == ["best", "1080p", "720p"]
    assert formats[0]["label"] == "Best available"
    assert "1080P" in formats[1]["label"]
    assert "60fps" in formats[1]["label"]
    assert "19.1 MiB" in formats[1]["label"]


def test_extract_entries_reports_single_and_playlist_entries():
    single = {"id": "BV1", "title": "Single title"}
    playlist = {
        "entries": [
            {"id": "BV1-1", "title": "Part 1"},
            None,
            {"id": "BV1-3", "title": "Part 3"},
        ]
    }

    assert extract_entries(single) == [{"index": 1, "title": "Single title", "id": "BV1"}]
    assert extract_entries(playlist) == [
        {"index": 1, "title": "Part 1", "id": "BV1-1"},
        {"index": 3, "title": "Part 3", "id": "BV1-3"},
    ]


def test_safe_output_template_stays_under_download_root(tmp_path):
    root = tmp_path / "downloads"

    result = safe_output_template(root, r"..\escape\%(title)s.%(ext)s")

    assert result == str(root / "escape" / "%(title)s.%(ext)s")


def test_build_download_options_uses_selected_format_part_and_template(tmp_path):
    root = tmp_path / "downloads"

    options = build_download_options(
        download_root=root,
        format_id="1080p",
        template=DEFAULT_TEMPLATE,
        entry_index=2,
        use_browser_cookies=True,
        merge_format="mkv",
        retries=7,
        progress_hook=lambda _: None,
    )

    assert options["format"] == "1080p+bestaudio/best"
    assert options["playlist_items"] == "2"
    assert options["cookiesfrombrowser"] == ("chrome",)
    assert options["http_headers"]["Origin"] == "https://www.bilibili.com"
    assert options["http_headers"]["Referer"] == "https://www.bilibili.com"
    assert options["merge_output_format"] == "mkv"
    assert options["retries"] == 7
    assert Path(options["outtmpl"]).is_relative_to(root)


def test_build_download_options_supports_cookie_file_credentials(tmp_path):
    root = tmp_path / "downloads"
    cookies_file = tmp_path / "cookies.txt"

    options = build_download_options(
        download_root=root,
        format_id="best",
        template=DEFAULT_TEMPLATE,
        entry_index=None,
        use_browser_cookies=False,
        credential_mode="cookiesFile",
        cookies_file=str(cookies_file),
        merge_format="mp4",
        retries=3,
        progress_hook=None,
    )

    assert options["cookiefile"] == str(cookies_file)
    assert "cookiesfrombrowser" not in options


def test_build_download_options_supports_firefox_browser_credentials(tmp_path):
    options = build_download_options(
        download_root=tmp_path,
        format_id="best",
        template=DEFAULT_TEMPLATE,
        entry_index=None,
        use_browser_cookies=False,
        credential_mode="firefox",
        merge_format="mp4",
        retries=3,
        progress_hook=None,
    )

    assert options["cookiesfrombrowser"] == ("firefox",)


def test_friendly_download_error_explains_locked_chrome_cookie_database():
    message = friendly_download_error("ERROR: Could not copy Chrome cookie database. See issue 7271")

    assert "Chrome Cookie" in message
    assert "cookies.txt" in message
    assert "关闭 Chrome" in message


def test_friendly_download_error_explains_chrome_dpapi_failure():
    message = friendly_download_error("ERROR: Failed to decrypt with DPAPI. See issue 10927")

    assert "Chrome" in message
    assert "DPAPI" in message
    assert "Firefox" in message


def test_build_template_from_tokens_creates_ordered_expression_and_keeps_extension():
    template = build_template_from_tokens(["uploader", "title", "id"])

    assert template == "%(uploader)s/%(title)s [%(id)s].%(ext)s"
    assert build_template_from_tokens(["title", "unknown", "ext"]) == "%(title)s.%(ext)s"


def test_render_direct_output_path_applies_template_metadata_and_sanitizes(tmp_path):
    root = tmp_path / "downloads"

    path = render_direct_output_path(
        root,
        "%(uploader)s/%(title)s [%(id)s].%(ext)s",
        {
            "uploader": "UP:主",
            "title": "标题/含?非法*字符",
            "id": "BV1",
            "ext": "mp4",
        },
    )

    assert path == root / "UP_主" / "标题_含_非法_字符 [BV1].mp4"


def test_build_direct_download_paths_uses_intermediate_directory(tmp_path):
    paths = build_direct_download_paths(
        tmp_path,
        "%(title)s [%(id)s].%(ext)s",
        {"title": "Video", "id": "BV1", "ext": "mp4"},
        task_id="task123",
    )

    assert paths.final_path == tmp_path / "Video [BV1].mp4"
    assert paths.intermediate_dir == tmp_path / ".bili-download-studio-tmp" / "task123"
    assert paths.video_path.parent == paths.intermediate_dir
    assert paths.audio_path.parent == paths.intermediate_dir


def test_build_cookie_export_options_uses_browser_and_cookie_file(tmp_path):
    target = tmp_path / "cookies" / "chrome-cookies.txt"

    options = build_cookie_export_options(browser="chrome", output_path=target)

    assert options["cookiesfrombrowser"] == ("chrome",)
    assert options["cookiefile"] == str(target)
    assert options["quiet"] is True


def test_write_netscape_cookie_file_filters_to_bilibili(tmp_path):
    target = tmp_path / "cookies.txt"

    count = write_netscape_cookie_file(
        [
            {
                "domain": ".bilibili.com",
                "path": "/",
                "secure": True,
                "expirationDate": 1999999999,
                "name": "SESSDATA",
                "value": "abc",
            },
            {
                "domain": ".example.com",
                "path": "/",
                "secure": False,
                "name": "bad",
                "value": "skip",
            },
        ],
        target,
    )

    text = target.read_text(encoding="utf-8")
    assert count == 1
    assert ".bilibili.com\tTRUE\t/\tTRUE\t1999999999\tSESSDATA\tabc" in text
    assert "example.com" not in text
