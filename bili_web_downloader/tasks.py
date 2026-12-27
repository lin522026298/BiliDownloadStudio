from __future__ import annotations

import json
from pathlib import Path
import threading
import time
import uuid
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from typing import Any, Callable


ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def clean_console_text(value: str | None) -> str:
    return ANSI_RE.sub("", value or "").strip()


@dataclass
class TaskState:
    id: str
    status: str = "queued"
    progress: float = 0.0
    filename: str = ""
    speed: str = ""
    eta: str = ""
    error: str = ""
    logs: list[str] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)


class TaskManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._states: dict[str, TaskState] = {}
        self._pool = ThreadPoolExecutor(max_workers=2)

    _history: Path | None = None

    def use_history(self, path: Path) -> None:
        with self._lock:
            if self._history == path:
                return
            try:
                rows = json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else []
                for row in rows:
                    task = TaskState(**row)
                    if task.status in ("done", "error"):
                        self._states.setdefault(task.id, task)
            except (OSError, TypeError, ValueError):
                return
            self._history = path

    def _save_history(self) -> None:
        with self._lock:
            if not self._history:
                return
            finished = sorted((t for t in self._states.values() if t.status in ("done", "error")),
                              key=lambda t: t.created_at, reverse=True)
            rows = [dict(asdict(t), logs=[], error="") for t in finished[:50]]
            temp = self._history.with_suffix(".tmp")
            try:
                temp.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
                temp.replace(self._history)
            except OSError:
                pass

    def start(self, worker: Callable[[str], None]) -> TaskState:
        task_id = uuid.uuid4().hex[:12]
        state = TaskState(id=task_id)
        with self._lock:
            self._states[task_id] = state
        self._pool.submit(self._run, task_id, worker)
        return state

    def get(self, task_id: str) -> dict[str, Any] | None:
        with self._lock:
            state = self._states.get(task_id)
            if not state:
                return None
            return asdict(state)

    def list(self) -> list[dict[str, Any]]:
        with self._lock:
            states = sorted(self._states.values(), key=lambda item: item.created_at, reverse=True)
            return [asdict(state) for state in states[:50]]

    def update(self, task_id: str, **changes: Any) -> None:
        with self._lock:
            state = self._states[task_id]
            for key, value in changes.items():
                setattr(state, key, value)
            state.updated_at = time.time()

    def append_log(self, task_id: str, message: str) -> None:
        message = clean_console_text(message)
        if not message:
            return
        with self._lock:
            state = self._states[task_id]
            state.logs.append(message)
            state.logs = state.logs[-80:]
            state.updated_at = time.time()

    def progress_hook(self, task_id: str) -> Callable[[dict[str, Any]], None]:
        def hook(data: dict[str, Any]) -> None:
            status = data.get("status")
            if status == "downloading":
                total = data.get("total_bytes") or data.get("total_bytes_estimate") or 0
                downloaded = data.get("downloaded_bytes") or 0
                progress = (downloaded / total * 100) if total else 0.0
                self.update(
                    task_id,
                    status="downloading",
                    progress=round(progress, 1),
                    filename=data.get("filename") or "",
                    speed=clean_console_text(data.get("_speed_str")),
                    eta=clean_console_text(data.get("_eta_str")),
                )
            elif status == "finished":
                self.update(
                    task_id,
                    status="processing",
                    progress=100.0,
                    filename=data.get("filename") or "",
                    eta="",
                )

        return hook

    def _run(self, task_id: str, worker: Callable[[str], None]) -> None:
        self.update(task_id, status="running")
        try:
            worker(task_id)
        except Exception as exc:
            self.update(task_id, status="error", error=str(exc))
            self.append_log(task_id, f"ERROR: {exc}")
        else:
            self.update(task_id, status="done", progress=100.0)
        finally:
            self._save_history()
