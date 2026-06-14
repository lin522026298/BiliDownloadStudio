from bili_web_downloader.tasks import clean_console_text


def test_clean_console_text_removes_ansi_escape_sequences():
    assert clean_console_text("\x1b[0;32m  16.22MiB/s\x1b[0m") == "16.22MiB/s"
