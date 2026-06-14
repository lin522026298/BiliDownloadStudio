import json
import threading
import time
from pathlib import Path
from urllib.request import Request, urlopen

from bili_web_downloader import server as server_module
from bili_web_downloader.server import create_server
from bili_web_downloader.settings import save_settings


class FakeDirectService:
    def __init__(self):
        self.calls = []

    def download_direct_media(self, **kwargs):
        self.calls.append(kwargs)
        final_path = kwargs["download_root"] / "Chrome 页面标题 [BV1abc].mp4"
        final_path.parent.mkdir(parents=True, exist_ok=True)
        final_path.write_text("ok", encoding="utf-8")
        return final_path


def post_json(url: str, payload: dict) -> dict:
    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=5) as response:
        return json.loads(response.read().decode("utf-8"))


def get_json(url: str) -> dict:
    with urlopen(url, timeout=5) as response:
        return json.loads(response.read().decode("utf-8"))


def test_page_download_endpoint_starts_direct_media_task(tmp_path, monkeypatch):
    monkeypatch.setenv("BILI_DOWNLOAD_STUDIO_HOME", str(tmp_path))
    save_settings({"downloadRoot": "downloads", "filenameTemplate": "%(title)s [%(id)s].%(ext)s"})
    fake_service = FakeDirectService()
    monkeypatch.setattr(server_module, "SERVICE", fake_service)

    httpd, base_url = create_server(port=0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        response = post_json(
            f"{base_url}/api/page-download",
            {
                "metadata": {"title": "Chrome 页面标题", "id": "BV1abc"},
                "referer": "https://www.bilibili.com/video/BV1abc/",
                "selected": {
                    "video": {"baseUrl": "https://example.com/video.m4s"},
                    "audio": {"baseUrl": "https://example.com/audio.m4s"},
                },
            },
        )

        task_id = response["taskId"]
        state = {}
        for _ in range(20):
            state = get_json(f"{base_url}/api/tasks/{task_id}")
            if state["status"] == "done":
                break
            time.sleep(0.05)

        assert state["status"] == "done"
        assert state["filename"].endswith("Chrome 页面标题 [BV1abc].mp4")
        assert fake_service.calls[0]["template"] == "%(title)s [%(id)s].%(ext)s"
        assert fake_service.calls[0]["download_root"] == tmp_path / "downloads"
    finally:
        httpd.shutdown()
        thread.join(timeout=5)


def test_page_download_endpoint_accepts_audio_only_mode(tmp_path, monkeypatch):
    monkeypatch.setenv("BILI_DOWNLOAD_STUDIO_HOME", str(tmp_path))
    save_settings({"downloadRoot": "downloads", "filenameTemplate": "%(title)s [%(id)s].%(ext)s"})
    fake_service = FakeDirectService()
    monkeypatch.setattr(server_module, "SERVICE", fake_service)

    httpd, base_url = create_server(port=0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        response = post_json(
            f"{base_url}/api/page-download",
            {
                "mode": "audio",
                "metadata": {"title": "Audio title", "id": "BV1abc"},
                "selected": {
                    "audio": {"baseUrl": "https://example.com/audio.m4s"},
                },
            },
        )

        task_id = response["taskId"]
        state = {}
        for _ in range(20):
            state = get_json(f"{base_url}/api/tasks/{task_id}")
            if state["status"] == "done":
                break
            time.sleep(0.05)

        assert state["status"] == "done"
        assert fake_service.calls[0]["payload"]["mode"] == "audio"
    finally:
        httpd.shutdown()
        thread.join(timeout=5)
