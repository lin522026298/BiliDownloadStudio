from pathlib import Path

from bili_web_downloader.service import YtDlpService


class FakeDirectService(YtDlpService):
    def __init__(self):
        self.downloaded_targets = []
        self.merge_calls = []

    def _download_direct_file(self, urls, target, *, headers, progress_hook, progress_base, progress_span):
        self.downloaded_targets.append(target.name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"media")

    def _merge_direct_media(self, video_path, audio_path, output_path, *, merge_format, log):
        self.merge_calls.append((video_path.name, audio_path.name, output_path.name))
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(video_path.read_bytes() + audio_path.read_bytes())


def test_download_direct_media_uses_template_and_removes_intermediate_files(tmp_path):
    service = FakeDirectService()
    updates = []
    logs = []

    final_path = service.download_direct_media(
        payload={
            "metadata": {
                "title": "Chrome 页面标题",
                "id": "BV1abc",
                "uploader": "测试 UP",
                "ext": "mp4",
            },
            "referer": "https://www.bilibili.com/video/BV1abc/",
            "selected": {
                "video": {"baseUrl": "https://example.com/video.m4s", "backupUrl": []},
                "audio": {"baseUrl": "https://example.com/audio.m4s", "backupUrl": []},
            },
        },
        download_root=tmp_path,
        template="%(uploader)s/%(title)s [%(id)s].%(ext)s",
        merge_format="mp4",
        task_id="task123",
        progress_hook=updates.append,
        log=logs.append,
    )

    assert final_path == tmp_path / "测试 UP" / "Chrome 页面标题 [BV1abc].mp4"
    assert final_path.read_bytes() == b"mediamedia"
    assert not (tmp_path / ".bili-download-studio-tmp" / "task123").exists()
    assert any(update["status"] == "finished" for update in updates)
    assert any("Chrome 页面标题 [BV1abc].mp4" in message for message in logs)


def test_download_direct_media_supports_audio_only_mode(tmp_path):
    service = FakeDirectService()

    final_path = service.download_direct_media(
        payload={
            "mode": "audio",
            "metadata": {"title": "Song", "id": "BV1abc", "uploader": "UP"},
            "selected": {
                "audio": {"baseUrl": "https://example.com/audio.m4s"},
            },
        },
        download_root=tmp_path,
        template="%(title)s %(uploader)s [%(id)s].%(ext)s",
        merge_format="mp4",
        task_id="audio-task",
        progress_hook=None,
        log=lambda _message: None,
    )

    assert final_path == tmp_path / "Song UP [BV1abc].m4a"
    assert final_path.read_bytes() == b"media"
    assert service.downloaded_targets == ["audio.m4s"]
    assert service.merge_calls == []
    assert not (tmp_path / ".bili-download-studio-tmp" / "audio-task").exists()


def test_download_direct_media_supports_video_only_mode(tmp_path):
    service = FakeDirectService()

    final_path = service.download_direct_media(
        payload={
            "mode": "video",
            "metadata": {"title": "Clip", "id": "BV1abc", "uploader": "UP"},
            "selected": {
                "video": {"baseUrl": "https://example.com/video.m4s"},
            },
        },
        download_root=tmp_path,
        template="%(title)s %(uploader)s [%(id)s].%(ext)s",
        merge_format="mp4",
        task_id="video-task",
        progress_hook=None,
        log=lambda _message: None,
    )

    assert final_path == tmp_path / "Clip UP [BV1abc].mp4"
    assert final_path.read_bytes() == b"media"
    assert service.downloaded_targets == ["video.m4s"]
    assert service.merge_calls == []
