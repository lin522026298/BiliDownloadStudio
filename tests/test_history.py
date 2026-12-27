from bili_web_downloader.tasks import TaskManager


def test_restore_completed_without_logs(tmp_path):
    path = tmp_path / "recent-tasks.json"
    tasks = TaskManager()
    tasks.use_history(path)
    task = tasks.start(lambda key: tasks.append_log(key, "private"))
    tasks._pool.shutdown()
    restored = TaskManager()
    restored.use_history(path)
    assert restored.get(task.id)["status"] == "done"
    assert "private" not in path.read_text()
