"""core/logging_setup.py — Cloud Logging용 한 줄 JSON 로그."""

import json
import logging

from core.logging_setup import JsonFormatter, configure_logging


def make_record(level=logging.WARNING, msg="model output malformed: expected=%d got=%d", args=(3, 2), exc_info=None):
    return logging.LogRecord("services.translate", level, __file__, 1, msg, args, exc_info)


def test_json_formatter_writes_one_line_with_severity():
    line = JsonFormatter().format(make_record())

    assert "\n" not in line
    entry = json.loads(line)
    assert entry["severity"] == "WARNING"
    assert entry["message"] == "model output malformed: expected=3 got=2"
    assert entry["logger"] == "services.translate"


def test_json_formatter_keeps_non_ascii_readable():
    line = JsonFormatter().format(make_record(msg="용어집 추출 실패", args=()))

    assert "용어집 추출 실패" in line


def test_json_formatter_puts_traceback_in_message():
    # Cloud Error Reporting은 message 안의 스택 트레이스를 읽어 에러를 묶습니다.
    try:
        raise ValueError("boom")
    except ValueError:
        import sys

        record = make_record(level=logging.ERROR, msg="unhandled", args=(), exc_info=sys.exc_info())

    entry = json.loads(JsonFormatter().format(record))
    assert entry["severity"] == "ERROR"
    assert entry["message"].startswith("unhandled\nTraceback")
    assert "ValueError: boom" in entry["message"]


def test_configure_logging_json_routes_uvicorn_logs_through_root():
    # uvicorn은 앱 import 전에 자기 로거에 텍스트 핸들러를 붙이고 propagate=False로 둡니다.
    root = logging.getLogger()
    uvicorn_error = logging.getLogger("uvicorn.error")
    saved = root.handlers[:], root.level, uvicorn_error.handlers[:], uvicorn_error.propagate
    try:
        uvicorn_error.handlers = [logging.StreamHandler()]
        uvicorn_error.propagate = False

        configure_logging("json")

        assert any(isinstance(h.formatter, JsonFormatter) for h in root.handlers)
        assert uvicorn_error.handlers == []
        assert uvicorn_error.propagate is True
    finally:
        root.handlers[:] = saved[0]
        root.setLevel(saved[1])
        uvicorn_error.handlers = saved[2]
        uvicorn_error.propagate = saved[3]


def test_configure_logging_text_keeps_plain_format():
    root = logging.getLogger()
    saved = root.handlers[:], root.level
    try:
        configure_logging("text")

        assert root.handlers
        assert not any(isinstance(h.formatter, JsonFormatter) for h in root.handlers)
    finally:
        root.handlers[:], _ = saved
        root.setLevel(saved[1])


def test_configure_logging_json_keeps_access_log_off_when_uvicorn_disabled_it():
    # uvicorn --no-access-log는 uvicorn.access의 핸들러를 떼고 propagate=False로 끕니다.
    # 루트로 올려버리면 끈 액세스 로그가 다시 출력됩니다.
    root = logging.getLogger()
    access = logging.getLogger("uvicorn.access")
    saved = root.handlers[:], root.level, access.handlers[:], access.propagate
    try:
        access.handlers = []
        access.propagate = False

        configure_logging("json")

        assert access.handlers == []
        assert access.propagate is False
    finally:
        root.handlers[:] = saved[0]
        root.setLevel(saved[1])
        access.handlers = saved[2]
        access.propagate = saved[3]
